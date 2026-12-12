import numpy as np
import pytest

from qpc.circuit import Circuit
from qpc.simulation.statevector import (
    simulate,
    state_probabilities,
    statevector_bytes,
)


def test_hadamard_probabilities():
    np.testing.assert_allclose(
        state_probabilities(simulate(Circuit(1).h(0))), [0.5, 0.5], atol=1e-12
    )


def test_bell_state():
    expected = [1 / np.sqrt(2), 0, 0, 1 / np.sqrt(2)]
    np.testing.assert_allclose(
        simulate(Circuit(2).h(0).cx(0, 1)), expected, atol=1e-12
    )


def test_x_gate():
    np.testing.assert_allclose(simulate(Circuit(1).x(0)), [0, 1], atol=1e-12)


def test_invalid_qubit():
    with pytest.raises(ValueError):
        Circuit(2).h(2)


def test_memory_estimate():
    assert statevector_bytes(10) == 16 * 2**10


def test_simulation_rejects_budget_before_allocation():
    with pytest.raises(MemoryError, match="exceeds"):
        simulate(Circuit(10), max_memory_bytes=1024)


def test_statevector_size_rejects_extreme_input():
    with pytest.raises(ValueError):
        statevector_bytes(10_000)


@pytest.mark.parametrize("factor", [float("nan"), float("inf"), 0.5, True])
def test_simulation_rejects_invalid_overhead(factor):
    with pytest.raises(ValueError):
        simulate(Circuit(1), overhead_factor=factor)


def test_state_probabilities_rejects_nonfinite_amplitudes():
    with pytest.raises(ValueError, match="finite"):
        state_probabilities(np.array([1.0, np.nan], dtype=np.complex128))


def test_state_probabilities_rejects_non_power_of_two_length():
    with pytest.raises(ValueError, match="power of two"):
        state_probabilities(np.ones(3, dtype=np.complex128))
