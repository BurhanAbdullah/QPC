from __future__ import annotations

import os
from pathlib import Path


def encrypt_file(source: Path, destination: Path, key: bytes) -> None:
    if len(key) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte key")
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:
        raise RuntimeError("Install qpc[security]") from exc
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, source.read_bytes(), b"QPC-FILE-v1")
    destination.write_bytes(b"QPC1" + nonce + ciphertext)


def decrypt_file(source: Path, destination: Path, key: bytes) -> None:
    if len(key) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte key")
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:
        raise RuntimeError("Install qpc[security]") from exc
    blob = source.read_bytes()
    if len(blob) < 32 or blob[:4] != b"QPC1":
        raise ValueError("Invalid or truncated QPC encrypted file")
    plaintext = AESGCM(key).decrypt(blob[4:16], blob[16:], b"QPC-FILE-v1")
    destination.write_bytes(plaintext)
