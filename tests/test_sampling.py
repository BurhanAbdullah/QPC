from __future__ import annotations

import numpy as np
import pytest

from qpc.circuit import Circuit
from qpc.simulation.statevector import (
    MAX_SHOTS,
    apply_gate,
    sample_counts,
    simulate,
    top_probabilities,
)


def test_sampling_is_reproducible_with_seed() -> None:
    state = simulate(Circuit(3).h(0).h(1).h(2))
    assert sample_counts(state, 500, seed=42) == sample_counts(state, 500, seed=42)


def test_sampling_only_returns_possible_outcomes() -> None:
    counts = sample_counts(simulate(Circuit(2).h(0).cx(0, 1)), 2000, seed=0)
    assert set(counts) <= {"00", "11"}
    assert sum(counts.values()) == 2000
    assert all(abs(v - 1000) < 150 for v in counts.values())


def test_bitstring_order_qubit0_is_left() -> None:
    assert sample_counts(simulate(Circuit(3).x(0)), 10, seed=1) == {"100": 10}
    assert sample_counts(simulate(Circuit(3).x(2)), 10, seed=1) == {"001": 10}


@pytest.mark.parametrize("shots", [0, -1, MAX_SHOTS + 1, True, 1.5, "3"])
def test_bad_shots(shots: object) -> None:
    with pytest.raises(ValueError):
        sample_counts(simulate(Circuit(1)), shots)  # type: ignore[arg-type]


@pytest.mark.parametrize("seed", [-1, True, 1.5])
def test_bad_seed(seed: object) -> None:
    with pytest.raises(ValueError):
        sample_counts(simulate(Circuit(1)), 5, seed)  # type: ignore[arg-type]


def test_top_probabilities_sorted_and_limited() -> None:
    top = top_probabilities(simulate(Circuit(4).h(0).h(1).h(2).h(3)), k=3)
    assert len(top) == 3
    assert [p for _, p in top] == sorted((p for _, p in top), reverse=True)
    assert top_probabilities(simulate(Circuit(2).x(1))) == [("01", pytest.approx(1.0))]
    with pytest.raises(ValueError):
        top_probabilities(simulate(Circuit(1)), k=0)


def test_non_power_of_two_state_rejected() -> None:
    with pytest.raises(ValueError):
        sample_counts(np.ones(3, dtype=np.complex128) / np.sqrt(3), 5)


def test_apply_gate_validates_state_and_qubits() -> None:
    good = np.zeros(4, dtype=np.complex128)
    good[0] = 1
    with pytest.raises(ValueError):
        apply_gate(good, "h", (2,), 2)
    with pytest.raises(ValueError):
        apply_gate(good, "cx", (1, 1), 2)
    with pytest.raises(ValueError):
        apply_gate(good, "cx", (0,), 2)
    with pytest.raises(ValueError):
        apply_gate(good, "bogus", (0,), 2)
    with pytest.raises(ValueError):
        apply_gate(np.zeros(4, dtype=np.complex64), "h", (0,), 2)
    with pytest.raises(ValueError):
        apply_gate(np.zeros(8, dtype=np.complex128), "h", (0,), 2)
    readonly = good.copy()
    readonly.flags.writeable = False
    with pytest.raises(ValueError):
        apply_gate(readonly, "h", (0,), 2)
    strided = np.zeros(8, dtype=np.complex128)[::2]
    with pytest.raises(ValueError):
        apply_gate(strided, "h", (0,), 2)


def test_budget_and_parameter_validation() -> None:
    with pytest.raises(ValueError):
        simulate(Circuit(2), overhead_factor=0.5)
    with pytest.raises(ValueError):
        simulate(Circuit(2), overhead_factor=float("nan"))
    with pytest.raises(ValueError):
        simulate(Circuit(2), max_memory_bytes=0)
    assert simulate(Circuit(2), max_memory_bytes=None).shape == (4,)
