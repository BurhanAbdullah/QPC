from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from qpc.circuit import Circuit

ComplexArray = NDArray[np.complex128]
DEFAULT_MEMORY_BUDGET_BYTES = 1 << 30
DEFAULT_OVERHEAD_FACTOR = 2.5


def apply_x(state: ComplexArray, qubit: int, n: int) -> None:
    bit = 1 << (n - 1 - qubit)
    for i in range(state.size):
        if not (i & bit):
            j = i | bit
            state[i], state[j] = state[j], state[i]


def apply_h(state: ComplexArray, qubit: int, n: int) -> None:
    bit = 1 << (n - 1 - qubit)
    scale = 1.0 / np.sqrt(2.0)
    for i in range(state.size):
        if not (i & bit):
            j = i | bit
            a, b = state[i], state[j]
            state[i], state[j] = (a + b) * scale, (a - b) * scale


def apply_cx(state: ComplexArray, control: int, target: int, n: int) -> None:
    cb, tb = 1 << (n - 1 - control), 1 << (n - 1 - target)
    for i in range(state.size):
        if (i & cb) and not (i & tb):
            j = i | tb
            state[i], state[j] = state[j], state[i]


def statevector_bytes(n_qubits: int, bytes_per_complex: int = 16) -> int:
    # Cap the exponent before shifting so hostile inputs cannot create huge integers.
    if (
        isinstance(n_qubits, bool)
        or not isinstance(n_qubits, int)
        or n_qubits < 1
        or n_qubits > 62
        or isinstance(bytes_per_complex, bool)
        or not isinstance(bytes_per_complex, int)
        or bytes_per_complex not in (8, 16)
    ):
        raise ValueError("Qubit count must be 1..62 and precision must be 8 or 16 bytes")
    return (1 << n_qubits) * bytes_per_complex


def simulate(
    circuit: Circuit,
    *,
    max_memory_bytes: int | None = DEFAULT_MEMORY_BUDGET_BYTES,
    overhead_factor: float = DEFAULT_OVERHEAD_FACTOR,
) -> ComplexArray:
    """Run a state-vector simulation after a conservative memory preflight.

    The default 1 GiB budget is a safety ceiling, not a promise that the host has
    that much free RAM. Set max_memory_bytes=None only when the caller manages
    resource limits independently.
    """
    n = circuit.n_qubits
    if (
        isinstance(overhead_factor, bool)
        or not isinstance(overhead_factor, (int, float))
        or (isinstance(overhead_factor, float) and not math.isfinite(overhead_factor))
        or overhead_factor < 1
    ):
        raise ValueError("overhead_factor must be finite and >= 1")
    if max_memory_bytes is not None and (
        isinstance(max_memory_bytes, bool)
        or not isinstance(max_memory_bytes, int)
        or max_memory_bytes < 1
    ):
        raise ValueError("max_memory_bytes must be a positive integer or None")
    estimated_bytes = statevector_bytes(n) * overhead_factor
    if isinstance(estimated_bytes, float) and not math.isfinite(estimated_bytes):
        raise ValueError("Estimated memory requirement exceeds numeric range")
    required_bytes = math.ceil(estimated_bytes)
    if max_memory_bytes is not None and required_bytes > max_memory_bytes:
        raise MemoryError(
            f"Estimated peak memory {required_bytes} bytes exceeds "
            f"the configured budget of {max_memory_bytes} bytes"
        )

    state = np.zeros(1 << n, dtype=np.complex128)
    state[0] = 1.0 + 0.0j
    for op in circuit.operations:
        if op.gate == "x":
            apply_x(state, op.qubits[0], n)
        elif op.gate == "h":
            apply_h(state, op.qubits[0], n)
        elif op.gate == "cx":
            apply_cx(state, op.qubits[0], op.qubits[1], n)
        else:
            raise ValueError(f"Unsupported gate: {op.gate}")
    return state


def state_probabilities(state: ComplexArray) -> NDArray[np.float64]:
    amplitudes = np.asarray(state, dtype=np.complex128)
    if amplitudes.ndim != 1 or amplitudes.size < 2:
        raise ValueError("State must be a one-dimensional vector of length >= 2")
    if amplitudes.size & (amplitudes.size - 1):
        raise ValueError("State vector length must be a power of two")
    if not np.all(np.isfinite(amplitudes)):
        raise ValueError("State amplitudes must be finite")
    probabilities = np.abs(amplitudes) ** 2
    total = float(probabilities.sum())
    if not math.isfinite(total) or total <= 0:
        raise ValueError("Invalid state norm")
    return probabilities / total
