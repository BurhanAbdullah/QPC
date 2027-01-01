from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

from qpc.security import crypto
from qpc.security.crypto import (
    KdfParams,
    decrypt_file,
    decrypt_file_with_passphrase,
    encrypt_file,
    encrypt_file_with_passphrase,
)

FAST = KdfParams(time_cost=1, memory_kib=64, lanes=1)


def test_authenticated_roundtrip(tmp_path: Path) -> None:
    plain, enc, recovered = tmp_path / "plain", tmp_path / "enc", tmp_path / "recovered"
    plain.write_bytes(b"QPC private test data")
    key = b"K" * 32
    encrypt_file(plain, enc, key)
    decrypt_file(enc, recovered, key)
    assert recovered.read_bytes() == plain.read_bytes()


def test_tamper_detected(tmp_path: Path) -> None:
    plain, enc, recovered = tmp_path / "plain", tmp_path / "enc", tmp_path / "recovered"
    plain.write_bytes(b"payload")
    encrypt_file(plain, enc, b"A" * 32)
    blob = bytearray(enc.read_bytes())
    blob[-1] ^= 1
    enc.write_bytes(blob)
    with pytest.raises(InvalidTag):
        decrypt_file(enc, recovered, b"A" * 32)
    assert not recovered.exists()


def test_wrong_key_and_bad_key_length(tmp_path: Path) -> None:
    plain, enc = tmp_path / "p", tmp_path / "e"
    plain.write_bytes(b"x")
    encrypt_file(plain, enc, b"A" * 32)
    with pytest.raises(InvalidTag):
        decrypt_file(enc, tmp_path / "o", b"B" * 32)
    with pytest.raises(ValueError):
        encrypt_file(plain, tmp_path / "z", b"short")


def test_nonce_is_fresh_each_time(tmp_path: Path) -> None:
    plain = tmp_path / "p"
    plain.write_bytes(b"same")
    encrypt_file(plain, tmp_path / "a", b"K" * 32)
    encrypt_file(plain, tmp_path / "b", b"K" * 32)
    assert (tmp_path / "a").read_bytes() != (tmp_path / "b").read_bytes()


def test_truncated_and_foreign_files(tmp_path: Path) -> None:
    for name, content in {"short": b"QPC1", "foreign": b"X" * 100, "empty": b""}.items():
        (tmp_path / name).write_bytes(content)
        with pytest.raises(ValueError):
            decrypt_file(tmp_path / name, tmp_path / "out", b"K" * 32)
        with pytest.raises(ValueError):
            decrypt_file_with_passphrase(tmp_path / name, tmp_path / "out", "passphrase")


def test_refuses_to_overwrite_without_flag(tmp_path: Path) -> None:
    plain, enc = tmp_path / "p", tmp_path / "e"
    plain.write_bytes(b"data")
    enc.write_bytes(b"keep me")
    with pytest.raises(FileExistsError):
        encrypt_file(plain, enc, b"K" * 32)
    assert enc.read_bytes() == b"keep me"
    encrypt_file(plain, enc, b"K" * 32, overwrite=True)
    assert enc.read_bytes().startswith(b"QPC1")


def test_refuses_same_source_and_destination(tmp_path: Path) -> None:
    p = tmp_path / "p"
    p.write_bytes(b"data")
    with pytest.raises(ValueError, match="different"):
        encrypt_file(p, p, b"K" * 32, overwrite=True)
    assert p.read_bytes() == b"data"


@pytest.mark.skipif(sys.platform == "win32", reason="symlinks need privileges on Windows")
def test_refuses_symlink_to_source(tmp_path: Path) -> None:
    p, link = tmp_path / "p", tmp_path / "link"
    p.write_bytes(b"data")
    link.symlink_to(p)
    with pytest.raises(ValueError, match="different"):
        encrypt_file(p, link, b"K" * 32, overwrite=True)
    assert p.read_bytes() == b"data"


def test_missing_input(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        encrypt_file(tmp_path / "nope", tmp_path / "out", b"K" * 32)


def test_input_size_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(crypto, "MAX_FILE_BYTES", 10)
    big = tmp_path / "big"
    big.write_bytes(b"x" * 11)
    with pytest.raises(ValueError, match="larger"):
        encrypt_file(big, tmp_path / "out", b"K" * 32)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permissions")
def test_no_temp_files_left_behind(tmp_path: Path) -> None:
    p = tmp_path / "p"
    p.write_bytes(b"data")
    encrypt_file(p, tmp_path / "e", b"K" * 32)
    assert sorted(f.name for f in tmp_path.iterdir()) == ["e", "p"]
    mode = stat.S_IMODE(os.stat(tmp_path / "e").st_mode)
    assert mode & 0o077 == 0


def test_passphrase_roundtrip(tmp_path: Path) -> None:
    plain, enc, out = tmp_path / "p", tmp_path / "e", tmp_path / "o"
    plain.write_bytes(b"secret circuit")
    encrypt_file_with_passphrase(plain, enc, "correct horse battery", params=FAST)
    assert enc.read_bytes().startswith(b"QPC2")
    decrypt_file_with_passphrase(enc, out, "correct horse battery")
    assert out.read_bytes() == b"secret circuit"


def test_passphrase_unicode_normalisation(tmp_path: Path) -> None:
    plain, enc, out = tmp_path / "p", tmp_path / "e", tmp_path / "o"
    plain.write_bytes(b"data")
    encrypt_file_with_passphrase(plain, enc, "caf\u00e9-pass", params=FAST)
    decrypt_file_with_passphrase(enc, out, "cafe\u0301-pass")
    assert out.read_bytes() == b"data"


def test_wrong_passphrase_and_empty_passphrase(tmp_path: Path) -> None:
    plain, enc = tmp_path / "p", tmp_path / "e"
    plain.write_bytes(b"data")
    encrypt_file_with_passphrase(plain, enc, "right-pass", params=FAST)
    with pytest.raises(InvalidTag):
        decrypt_file_with_passphrase(enc, tmp_path / "o", "wrong-pass")
    with pytest.raises(ValueError):
        encrypt_file_with_passphrase(plain, tmp_path / "z", "", params=FAST)


def test_header_tampering_is_detected(tmp_path: Path) -> None:
    plain, enc = tmp_path / "p", tmp_path / "e"
    plain.write_bytes(b"data")
    encrypt_file_with_passphrase(plain, enc, "right-pass", params=KdfParams(2, 64, 1))
    blob = bytearray(enc.read_bytes())
    blob[5] = 1  # time cost 2 -> 1, still a valid setting, so only authentication can catch it
    enc.write_bytes(blob)
    with pytest.raises(InvalidTag):
        decrypt_file_with_passphrase(enc, tmp_path / "o", "right-pass")


@pytest.mark.parametrize(
    ("time_cost", "lanes", "memory_kib"),
    [(0, 1, 64), (99, 1, 64), (1, 0, 64), (1, 200, 64), (1, 1, 2**31 - 1), (1, 4, 8)],
)
def test_hostile_kdf_parameters_rejected(
    tmp_path: Path, time_cost: int, lanes: int, memory_kib: int
) -> None:
    plain, enc = tmp_path / "p", tmp_path / "e"
    plain.write_bytes(b"data")
    encrypt_file_with_passphrase(plain, enc, "right-pass", params=FAST)
    blob = bytearray(enc.read_bytes())
    blob[5], blob[6] = time_cost, lanes
    blob[7:11] = memory_kib.to_bytes(4, "big")
    enc.write_bytes(blob)
    with pytest.raises(ValueError, match="Unsafe"):
        decrypt_file_with_passphrase(enc, tmp_path / "o", "right-pass")


def test_unknown_kdf_id_rejected(tmp_path: Path) -> None:
    plain, enc = tmp_path / "p", tmp_path / "e"
    plain.write_bytes(b"data")
    encrypt_file_with_passphrase(plain, enc, "right-pass", params=FAST)
    blob = bytearray(enc.read_bytes())
    blob[4] = 9
    enc.write_bytes(blob)
    with pytest.raises(ValueError, match="Unsupported"):
        decrypt_file_with_passphrase(enc, tmp_path / "o", "right-pass")


def test_format_mixups_give_clear_errors(tmp_path: Path) -> None:
    plain, v1, v2 = tmp_path / "p", tmp_path / "v1", tmp_path / "v2"
    plain.write_bytes(b"data")
    encrypt_file(plain, v1, b"K" * 32)
    encrypt_file_with_passphrase(plain, v2, "right-pass", params=FAST)
    with pytest.raises(ValueError, match="raw key"):
        decrypt_file_with_passphrase(v1, tmp_path / "o", "right-pass")
    with pytest.raises(ValueError, match="passphrase"):
        decrypt_file(v2, tmp_path / "o", b"K" * 32)
