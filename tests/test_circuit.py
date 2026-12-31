from __future__ import annotations

import json
from pathlib import Path

import pytest

from qpc.circuit import (
    MAX_OPERATIONS,
    MAX_QUBITS,
    Circuit,
    bell_circuit,
    ghz_circuit,
    load_circuit,
)


def test_roundtrip_through_dict() -> None:
    c = Circuit(3).h(0).cx(0, 1).swap(1, 2).t(2)
    assert Circuit.from_dict(json.loads(c.dumps())) == c


@pytest.mark.parametrize("bad", [0, -1, MAX_QUBITS + 1, True, 2.0, "2", None])
def test_bad_qubit_count(bad: object) -> None:
    with pytest.raises(ValueError):
        Circuit(bad)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.h(-1),
        lambda c: c.h(2),
        lambda c: c.cx(0, 0),
        lambda c: c.add("cx", 0),  # type: ignore[arg-type]
        lambda c: c.add("h", 0, 1),  # type: ignore[arg-type]
        lambda c: c.add("rz", 0),  # type: ignore[arg-type]
        lambda c: c.add("h", True),  # type: ignore[arg-type]
        lambda c: c.add("h", 0.5),  # type: ignore[arg-type]
    ],
)
def test_invalid_operations_rejected(call) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ValueError):
        call(Circuit(2))


def test_operation_limit() -> None:
    c = Circuit(1)
    c.operations.extend([c.h(0).operations[0]] * (MAX_OPERATIONS - 1))
    with pytest.raises(ValueError, match="at most"):
        c.h(0)


@pytest.mark.parametrize(
    "data",
    [
        [],
        "x",
        {"n_qubits": 2},
        {"operations": []},
        {"n_qubits": 2, "operations": "no"},
        {"n_qubits": 2, "operations": [], "extra": 1},
        {"n_qubits": 2, "operations": [{"gate": "h"}]},
        {"n_qubits": 2, "operations": [{"gate": "h", "qubits": [0], "x": 1}]},
        {"n_qubits": 2, "operations": [{"gate": "nope", "qubits": [0]}]},
        {"n_qubits": 2, "operations": [{"gate": 5, "qubits": [0]}]},
        {"n_qubits": 2, "operations": [{"gate": "h", "qubits": 0}]},
        {"n_qubits": 2, "operations": [{"gate": "h", "qubits": [9]}]},
        {"n_qubits": 2, "operations": [{"gate": "h", "qubits": ["0"]}]},
        {"n_qubits": 2, "operations": ["h"]},
    ],
)
def test_from_dict_rejects_bad_input(data: object) -> None:
    with pytest.raises(ValueError):
        Circuit.from_dict(data)


def test_load_circuit_ok(tmp_path: Path) -> None:
    p = tmp_path / "c.json"
    p.write_text(bell_circuit().dumps())
    assert load_circuit(p) == bell_circuit()


def test_load_circuit_errors(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        load_circuit(tmp_path / "missing.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(ValueError, match="valid JSON"):
        load_circuit(bad)
    binary = tmp_path / "bin.json"
    binary.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ValueError):
        load_circuit(binary)
    big = tmp_path / "big.json"
    big.write_text(" " * 2000)
    with pytest.raises(ValueError, match="larger"):
        load_circuit(big, max_bytes=1000)
    deep = tmp_path / "deep.json"
    deep.write_text("[" * 100_000 + "]" * 100_000)
    with pytest.raises(ValueError):
        load_circuit(deep)
    with pytest.raises(ValueError, match="not found"):
        load_circuit(tmp_path)


def test_ghz_helper() -> None:
    assert len(ghz_circuit(4).operations) == 4
    with pytest.raises(ValueError):
        ghz_circuit(1)
