import numpy as np
import pytest

from qpc.circuit import Circuit
from qpc.simulation.measurement import counts_total, sample_counts
from qpc.simulation.statevector import simulate


def test_seeded_measurement_is_repeatable():
    state = simulate(Circuit(2).h(0).cx(0, 1))
    first = sample_counts(state, 2048, seed=1729)
    second = sample_counts(state, 2048, seed=1729)
    assert first == second
    assert counts_total(first) == 2048


def test_bell_measurement_only_returns_correlated_outcomes():
    state = simulate(Circuit(2).h(0).cx(0, 1))
    counts = sample_counts(state, 5000, seed=7)
    assert set(counts) <= {"00", "11"}
    assert counts_total(counts) == 5000
    assert abs(counts.get("00", 0) - counts.get("11", 0)) < 400


def test_basis_state_measurement():
    state = simulate(Circuit(3).x(0).x(2))
    assert sample_counts(state, 100, seed=1) == {"101": 100}


@pytest.mark.parametrize("shots", [0, -1, True, 1.5])
def test_invalid_shots_are_rejected(shots):
    with pytest.raises(ValueError):
        sample_counts(np.array([1, 0], dtype=np.complex128), shots)


@pytest.mark.parametrize("seed", [-1, True, 1.5])
def test_invalid_seed_is_rejected(seed):
    with pytest.raises(ValueError):
        sample_counts(np.array([1, 0], dtype=np.complex128), 10, seed=seed)


def test_shot_count_above_int64_range_is_rejected():
    with pytest.raises(ValueError, match="int64"):
        sample_counts(
            np.array([1, 0], dtype=np.complex128),
            np.iinfo(np.int64).max + 1,
        )
