from __future__ import annotations

from collections.abc import Mapping

import numpy as np
from numpy.typing import NDArray

from qpc.simulation.statevector import state_probabilities


def sample_counts(
    state: NDArray[np.complex128],
    shots: int,
    *,
    seed: int | None = None,
) -> dict[str, int]:
    """Sample computational-basis outcomes from a state vector.

    Qubit zero is the most-significant bit, matching the simulator's gate
    indexing and the displayed bitstring order. Supplying a seed makes the
    result reproducible for a fixed NumPy version and RNG implementation.
    """
    if (
        isinstance(shots, bool)
        or not isinstance(shots, int)
        or shots < 1
        or shots > np.iinfo(np.int64).max
    ):
        raise ValueError("shots must be a positive integer within the supported int64 range")
    if seed is not None and (
        isinstance(seed, bool) or not isinstance(seed, int) or seed < 0
    ):
        raise ValueError("seed must be a non-negative integer or None")

    probabilities = state_probabilities(state)
    n_states = probabilities.size
    if n_states < 2 or n_states & (n_states - 1):
        raise ValueError("state vector length must be a power of two >= 2")

    rng = np.random.default_rng(seed)
    # Multinomial sampling returns aggregate counts directly, avoiding an
    # O(shots) temporary outcomes array for very large shot requests.
    counts = rng.multinomial(shots, probabilities)
    n_qubits = n_states.bit_length() - 1
    return {
        format(index, f"0{n_qubits}b"): int(count)
        for index, count in enumerate(counts)
        if count
    }


def counts_total(counts: Mapping[str, int]) -> int:
    """Return the number of sampled shots represented by a counts mapping."""
    return sum(counts.values())
