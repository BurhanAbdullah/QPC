import json

import pytest

from qpc.cli import main


def test_version_command(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "qpc 0.1.0" in capsys.readouterr().out


def test_validate_circuit_file(tmp_path, capsys):
    circuit = tmp_path / "bell.json"
    circuit.write_text(
        json.dumps({
            "schema_version": 1,
            "n_qubits": 2,
            "operations": [
                {"gate": "h", "qubits": [0]},
                {"gate": "cx", "qubits": [0, 1]},
            ],
        }),
        encoding="utf-8",
    )
    assert main(["validate", str(circuit)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["valid"] is True
    assert result["gate_count"] == 2


def test_run_writes_reproducible_json_output(tmp_path, capsys):
    circuit = tmp_path / "bell.json"
    output = tmp_path / "result.json"
    circuit.write_text(
        json.dumps({
            "schema_version": 1,
            "n_qubits": 2,
            "operations": [
                {"gate": "h", "qubits": [0]},
                {"gate": "cx", "qubits": [0, 1]},
            ],
        }),
        encoding="utf-8",
    )
    assert main([
        "run", str(circuit), "--shots", "500", "--seed", "23",
        "--output", str(output),
    ]) == 0
    result = json.loads(output.read_text(encoding="utf-8"))
    assert sum(result["counts"].values()) == 500
    assert result["metadata"]["is_physical_qpu"] is False
    assert result["metadata"]["seed"] == 23
    assert capsys.readouterr().out == ""


def test_run_rejects_invalid_memory_budget(tmp_path):
    circuit = tmp_path / "bell.json"
    circuit.write_text(
        '{"schema_version":1,"n_qubits":1,"operations":[]}', encoding="utf-8"
    )
    with pytest.raises(SystemExit) as exc:
        main(["run", str(circuit), "--max-memory-mib", "0"])
    assert exc.value.code == 2


def test_example_command_writes_bell_circuit(tmp_path):
    circuit_path = tmp_path / "bell.json"
    assert main(["example", "bell", "--output", str(circuit_path)]) == 0
    payload = json.loads(circuit_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["n_qubits"] == 2
    assert [op["gate"] for op in payload["operations"]] == ["h", "cx"]
