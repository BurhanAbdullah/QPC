"""Authenticated file encryption (AES-256-GCM).

Two file formats exist:

* ``QPC1``: the caller supplies a 32-byte key.
* ``QPC2``: the key comes from a passphrase through Argon2id. The KDF settings
  and salt sit in the header, and the header is authenticated as associated data.

Whole files are read into memory, so inputs are capped at ``MAX_FILE_BYTES``.
This module does not manage keys for you. Store keys and passphrases in an OS
credential store or password manager, never in source code.
"""

from __future__ import annotations

import os
import struct
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path

MAGIC_V1 = b"QPC1"
MAGIC_V2 = b"QPC2"
KEY_BYTES = 32
NONCE_BYTES = 12
SALT_BYTES = 16
TAG_BYTES = 16
KDF_ARGON2ID = 1
MAX_FILE_BYTES = 512 * 1024 * 1024

_AAD_V1 = b"QPC-FILE-v1"
_AAD_V2 = b"QPC-FILE-v2"
# magic | kdf id | time cost | lanes | memory KiB | salt
_HEADER_V2 = struct.Struct(">4sBBBI16s")
_V2_MIN_LENGTH = _HEADER_V2.size + NONCE_BYTES + TAG_BYTES

# Bounds applied to KDF settings read from a file, so a crafted header cannot
# force a huge allocation or a very long computation.
_MAX_TIME_COST = 10
_MAX_LANES = 16
_MAX_MEMORY_KIB = 1024 * 1024  # 1 GiB


@dataclass(frozen=True)
class KdfParams:
    time_cost: int = 3
    memory_kib: int = 64 * 1024
    lanes: int = 4

    def validate(self) -> None:
        if not 1 <= self.time_cost <= _MAX_TIME_COST:
            raise ValueError("Unsafe KDF time cost")
        if not 1 <= self.lanes <= _MAX_LANES:
            raise ValueError("Unsafe KDF parallelism")
        if not 8 * self.lanes <= self.memory_kib <= _MAX_MEMORY_KIB:
            raise ValueError("Unsafe KDF memory cost")


def _aesgcm(key: bytes):  # type: ignore[no-untyped-def]
    if len(key) != KEY_BYTES:
        raise ValueError("AES-256-GCM requires a 32-byte key")
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise RuntimeError("The 'cryptography' package is required") from exc
    return AESGCM(key)


def _derive_key(passphrase: str, salt: bytes, params: KdfParams) -> bytes:
    params.validate()
    if not passphrase:
        raise ValueError("Passphrase must not be empty")
    try:
        from argon2.low_level import Type, hash_secret_raw
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise RuntimeError("The 'argon2-cffi' package is required") from exc
    secret = unicodedata.normalize("NFKC", passphrase).encode("utf-8")
    return hash_secret_raw(
        secret=secret,
        salt=salt,
        time_cost=params.time_cost,
        memory_cost=params.memory_kib,
        parallelism=params.lanes,
        hash_len=KEY_BYTES,
        type=Type.ID,
    )


def _read_limited(source: Path) -> bytes:
    if not source.is_file():
        raise FileNotFoundError(f"Input file not found: {source}")
    if source.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"Input is larger than {MAX_FILE_BYTES} bytes")
    with source.open("rb") as handle:
        data = handle.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"Input is larger than {MAX_FILE_BYTES} bytes")
    return data


def _refuse_same_file(source: Path, destination: Path) -> None:
    if source.resolve() == destination.resolve():
        raise ValueError("Source and destination must be different files")
    if destination.exists() and source.exists() and os.path.samefile(source, destination):
        raise ValueError("Source and destination must be different files")


def _write_private(destination: Path, data: bytes, overwrite: bool) -> None:
    """Write through a private temp file, then move it into place.

    The destination never holds a partial file. The temp file is created with
    owner-only permissions on POSIX systems.
    """
    if not overwrite and destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    parent = destination.resolve().parent
    fd, tmp_name = tempfile.mkstemp(dir=parent, prefix=".qpc-", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if overwrite:
            os.replace(tmp, destination)
        else:
            try:
                os.link(tmp, destination)
            except FileExistsError:
                raise FileExistsError(f"Destination already exists: {destination}") from None
            except (OSError, NotImplementedError):
                # Filesystem without hard links: fall back to check-then-replace.
                if destination.exists():
                    raise FileExistsError(f"Destination already exists: {destination}") from None
                os.replace(tmp, destination)
    finally:
        tmp.unlink(missing_ok=True)


def encrypt_file(source: Path, destination: Path, key: bytes, *, overwrite: bool = False) -> None:
    """Encrypt ``source`` with a raw 32-byte key into the QPC1 format."""
    cipher = _aesgcm(key)
    source, destination = Path(source), Path(destination)
    _refuse_same_file(source, destination)
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = cipher.encrypt(nonce, _read_limited(source), _AAD_V1)
    _write_private(destination, MAGIC_V1 + nonce + ciphertext, overwrite)


def decrypt_file(source: Path, destination: Path, key: bytes, *, overwrite: bool = False) -> None:
    """Decrypt a QPC1 file. Raises ``cryptography.exceptions.InvalidTag`` on failure."""
    cipher = _aesgcm(key)
    source, destination = Path(source), Path(destination)
    _refuse_same_file(source, destination)
    blob = _read_limited(source)
    if blob[:4] == MAGIC_V2:
        raise ValueError("This file is passphrase-protected (QPC2). Use a passphrase to open it")
    if len(blob) < 4 + NONCE_BYTES + TAG_BYTES or blob[:4] != MAGIC_V1:
        raise ValueError("Invalid or truncated QPC encrypted file")
    plaintext = cipher.decrypt(blob[4 : 4 + NONCE_BYTES], blob[4 + NONCE_BYTES :], _AAD_V1)
    _write_private(destination, plaintext, overwrite)


def encrypt_file_with_passphrase(
    source: Path,
    destination: Path,
    passphrase: str,
    *,
    overwrite: bool = False,
    params: KdfParams | None = None,
) -> None:
    """Encrypt ``source`` with a passphrase into the QPC2 format (Argon2id + AES-256-GCM)."""
    params = params or KdfParams()
    source, destination = Path(source), Path(destination)
    _refuse_same_file(source, destination)
    salt = os.urandom(SALT_BYTES)
    key = _derive_key(passphrase, salt, params)
    header = _HEADER_V2.pack(
        MAGIC_V2, KDF_ARGON2ID, params.time_cost, params.lanes, params.memory_kib, salt
    )
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = _aesgcm(key).encrypt(nonce, _read_limited(source), _AAD_V2 + header)
    _write_private(destination, header + nonce + ciphertext, overwrite)


def decrypt_file_with_passphrase(
    source: Path, destination: Path, passphrase: str, *, overwrite: bool = False
) -> None:
    """Decrypt a QPC2 file. Raises ``cryptography.exceptions.InvalidTag`` on a wrong
    passphrase or a modified file."""
    source, destination = Path(source), Path(destination)
    _refuse_same_file(source, destination)
    blob = _read_limited(source)
    if blob[:4] == MAGIC_V1:
        raise ValueError("This file uses a raw key (QPC1), not a passphrase")
    if len(blob) < _V2_MIN_LENGTH or blob[:4] != MAGIC_V2:
        raise ValueError("Invalid or truncated QPC encrypted file")
    _magic, kdf_id, time_cost, lanes, memory_kib, salt = _HEADER_V2.unpack_from(blob)
    if kdf_id != KDF_ARGON2ID:
        raise ValueError("Unsupported key derivation function")
    params = KdfParams(time_cost=time_cost, memory_kib=memory_kib, lanes=lanes)
    header = blob[: _HEADER_V2.size]
    nonce = blob[_HEADER_V2.size : _HEADER_V2.size + NONCE_BYTES]
    ciphertext = blob[_HEADER_V2.size + NONCE_BYTES :]
    key = _derive_key(passphrase, salt, params)
    plaintext = _aesgcm(key).decrypt(nonce, ciphertext, _AAD_V2 + header)
    _write_private(destination, plaintext, overwrite)
