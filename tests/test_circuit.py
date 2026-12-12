import pytest

from qpc.circuit import Circuit


def test_circuit_requires_positive_integer_qubit_count():
    for invalid in (0, -1, True, 1.5):
        with pytest.raises(ValueError):
            Circuit(invalid)


def test_unknown_gate_is_rejected():
    with pytest.raises(ValueError, match="Unsupported gate"):
        Circuit(1).add("swap", 0)


def test_non_integer_qubit_index_is_rejected():
    with pytest.raises(ValueError, match="Invalid qubit"):
        Circuit(2).h(0.5)
