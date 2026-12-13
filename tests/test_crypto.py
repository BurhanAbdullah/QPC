import pytest
from cryptography.exceptions import InvalidTag

from qpc.security.crypto import decrypt_file, encrypt_file


def test_authenticated_roundtrip(tmp_path):
    plain, enc, recovered = tmp_path / "plain", tmp_path / "enc", tmp_path / "recovered"
    plain.write_bytes(b"QPC private test data")
    key = b"K" * 32
    encrypt_file(plain, enc, key)
    decrypt_file(enc, recovered, key)
    assert recovered.read_bytes() == plain.read_bytes()


def test_tamper_detected(tmp_path):
    plain, enc, recovered = tmp_path / "plain", tmp_path / "enc", tmp_path / "recovered"
    plain.write_bytes(b"payload")
    encrypt_file(plain, enc, b"A" * 32)
    blob = bytearray(enc.read_bytes())
    blob[-1] ^= 1
    enc.write_bytes(blob)
    with pytest.raises(InvalidTag):
        decrypt_file(enc, recovered, b"A" * 32)
