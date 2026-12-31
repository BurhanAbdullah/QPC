from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from qpc import __version__
from qpc.cli import main
from qpc.security.crypto import KdfParams


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = main(argv)
    out = capsys.readouterr()
    return code, out.out, out.err


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_command_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


def test_doctor(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(["doctor"], capsys)
    info = json.loads(out)
    assert code == 0
    assert info["logical_cpus"] >= 1
    assert info["max_qubits_default_budget"] >= 20
    assert info["qpc_version"] == __version__


def test_estimate(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(["estimate", "--qubits", "20"], capsys)
    assert code == 0
    assert json.loads(out)["state_bytes"] == 16 * 2**20


@pytest.mark.parametrize("qubits", ["0", "-3", "63", "9999"])
def test_estimate_rejects_bad_qubits(qubits: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(["estimate", "--qubits", qubits], capsys)
    assert code == 2
    assert "qpc:" in err
    assert "Traceback" not in err


def test_example_then_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(["example", "ghz", "--qubits", "4"], capsys)
    assert code == 0
    circuit = tmp_path / "ghz.json"
    circuit.write_text(out)
    code, out, _ = run(["run", str(circuit), "--shots", "200", "--seed", "5"], capsys)
    result = json.loads(out)
    assert code == 0
    assert result["probabilities"] == {"0000": pytest.approx(0.5), "1111": pytest.approx(0.5)}
    assert sum(result["counts"].values()) == 200
    assert result["seed"] == 5
    assert result["backend"] == "cpu-statevector"
    # The same seed gives the same counts.
    _, out2, _ = run(["run", str(circuit), "--shots", "200", "--seed", "5"], capsys)
    assert json.loads(out2)["counts"] == result["counts"]


def test_run_without_shots(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    circuit = tmp_path / "c.json"
    run(["example", "bell"], capsys)
    circuit.write_text(json.dumps({"n_qubits": 1, "operations": [{"gate": "h", "qubits": [0]}]}))
    code, out, _ = run(["run", str(circuit), "--shots", "0"], capsys)
    assert code == 0
    assert "counts" not in json.loads(out)


def test_run_memory_guard(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    circuit = tmp_path / "big.json"
    circuit.write_text(json.dumps({"n_qubits": 40, "operations": []}))
    code, _, err = run(["run", str(circuit)], capsys)
    assert code == 1
    assert "exceeds" in err


@pytest.mark.parametrize(
    "extra",
    [
        ["--shots", "-1"],
        ["--shots", "999999999999"],
        ["--seed", "-2"],
        ["--top", "0"],
        ["--max-memory-mb", "0"],
    ],
)
def test_run_rejects_bad_options(
    extra: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    circuit = tmp_path / "c.json"
    circuit.write_text(json.dumps({"n_qubits": 1, "operations": []}))
    code, _, err = run(["run", str(circuit), *extra], capsys)
    assert code == 2
    assert "Traceback" not in err


def test_run_rejects_bad_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(["run", str(tmp_path / "missing.json")], capsys)
    assert code == 2 and "not found" in err
    bad = tmp_path / "bad.json"
    bad.write_text('{"n_qubits": 2, "operations": [{"gate": "h", "qubits": [7]}]}')
    code, _, err = run(["run", str(bad)], capsys)
    assert code == 2 and "out of range" in err


def test_example_ghz_needs_two_qubits(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(["example", "ghz", "--qubits", "1"], capsys)
    assert code == 2 and "at least 2" in err


def test_encrypt_decrypt_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import qpc.security.crypto as crypto

    original = crypto.encrypt_file_with_passphrase

    def fast(source, destination, passphrase, *, overwrite=False, params=None):  # type: ignore[no-untyped-def]
        return original(
            source, destination, passphrase, overwrite=overwrite, params=KdfParams(1, 64, 1)
        )

    monkeypatch.setattr(crypto, "encrypt_file_with_passphrase", fast)
    plain, enc, out = tmp_path / "p.txt", tmp_path / "p.qpc", tmp_path / "back.txt"
    plain.write_text("hello quantum")
    pw = tmp_path / "pw.txt"
    pw.write_text("a long enough passphrase\n")
    code, _, _ = run(["encrypt", str(plain), str(enc), "--passphrase-file", str(pw)], capsys)
    assert code == 0 and enc.read_bytes().startswith(b"QPC2")
    # Refuses to overwrite without --force.
    code, _, err = run(["encrypt", str(plain), str(enc), "--passphrase-file", str(pw)], capsys)
    assert code == 1 and "--force" in err
    code, _, _ = run(["decrypt", str(enc), str(out), "--passphrase-file", str(pw)], capsys)
    assert code == 0 and out.read_text() == "hello quantum"
    # Wrong passphrase.
    bad = tmp_path / "bad.txt"
    bad.write_text("wrong passphrase here")
    code, _, err = run(
        ["decrypt", str(enc), str(tmp_path / "x"), "--passphrase-file", str(bad)], capsys
    )
    assert code == 1 and "Wrong passphrase" in err
    assert not (tmp_path / "x").exists()


def test_encrypt_short_passphrase_and_env(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = tmp_path / "p"
    plain.write_text("x")
    monkeypatch.setenv("QPC_PASSPHRASE", "short")
    code, _, err = run(["encrypt", str(plain), str(tmp_path / "e")], capsys)
    assert code == 2 and "at least" in err
    monkeypatch.delenv("QPC_PASSPHRASE")
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    code, _, err = run(["encrypt", str(plain), str(tmp_path / "e")], capsys)
    assert code == 2 and "No passphrase" in err
    code, _, err = run(
        ["encrypt", str(plain), str(tmp_path / "e"), "--passphrase-file", str(tmp_path / "none")],
        capsys,
    )
    assert code == 2 and "passphrase file" in err


def test_module_entry_point_runs_as_subprocess() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "qpc", "estimate", "--qubits", "10"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["state_bytes"] == 16 * 2**10
