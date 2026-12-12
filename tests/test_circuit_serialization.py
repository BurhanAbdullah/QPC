import pytest

from qpc.circuit import Circuit


def test_circuit_round_trip_preserves_operations_and_fingerprint():
    circuit = Circuit(3).h(0).cx(0, 2).x(1)
    restored = Circuit.from_dict(circuit.to_dict())
    assert restored.to_dict() == circuit.to_dict()
    assert restored.fingerprint() == circuit.fingerprint()


def test_fingerprint_changes_when_circuit_changes():
    first = Circuit(2).h(0).cx(0, 1)
    second = Circuit(2).h(1).cx(1, 0)
    assert first.fingerprint() != second.fingerprint()


def test_unknown_schema_version_is_rejected():
    with pytest.raises(ValueError, match="schema_version"):
        Circuit.from_dict({"schema_version": 2, "n_qubits": 1, "operations": []})


def test_malformed_operation_is_rejected():
    payload = {"schema_version": 1, "n_qubits": 1, "operations": [{"gate": "swap"}]}
    with pytest.raises(ValueError, match="invalid gate or qubits"):
        Circuit.from_dict(payload)


def test_non_integer_schema_version_is_rejected():
    with pytest.raises(ValueError, match="schema_version"):
        Circuit.from_dict({"schema_version": 1.0, "n_qubits": 1, "operations": []})
