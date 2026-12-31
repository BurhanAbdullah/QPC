"""CPU state-vector simulator.

This is a classical numerical simulation of a quantum state. It does not run on
quantum hardware. Qubit 0 is the most significant bit of the basis-state index,
so ``"01"`` means qubit 0 is 0 and qubit 1 is 1.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from qpc.circuit import GATE_ARITY, Circuit

ComplexArray = NDArray[np.complex128]
DEFAULT_MEMORY_BUDGET_BYTES = 1 << 30
DEFAULT_OVERHEAD_FACTOR = 2.5
MAX_SHOTS = 10_000_000

_R = 1.0 / np.sqrt(2.0)
_SINGLE_QUBIT: dict[str, tuple[complex, complex, complex, complex]] = {
    "x": (0j, 1 + 0j, 1 + 0j, 0j),
    "y": (0j, -1j, 1j, 0j),
    "z": (1 + 0j, 0j, 0j, -1 + 0j),
    "h": (_R + 0j, _R + 0j, _R + 0j, -_R + 0j),
    "s": (1 + 0j, 0j, 0j, 1j),
    "t": (1 + 0j, 0j, 0j, complex(np.exp(1j * np.pi / 4))),
}


def _check(state: ComplexArray, qubits: tuple[int, ...], n: int) -> None:
    if state.dtype != np.complex128 or state.ndim != 1 or state.size != 1 << n:
        raise ValueError("State must be a 1-D complex128 array of length 2**n")
    if not state.flags.c_contiguous or not state.flags.writeable:
        raise ValueError("State must be a writable, C-contiguous array")
    if len(set(qubits)) != len(qubits) or any(q < 0 or q >= n for q in qubits):
        raise ValueError("Qubit index out of range or repeated")


def _apply_single(state: ComplexArray, gate: str, qubit: int, n: int) -> None:
    _check(state, (qubit,), n)
    m00, m01, m10, m11 = _SINGLE_QUBIT[gate]
    view = state.reshape(1 << qubit, 2, 1 << (n - 1 - qubit))
    a, b = view[:, 0, :], view[:, 1, :]
    if m01 == 0 and m10 == 0:
        if m00 != 1:
            a *= m00
        if m11 != 1:
            b *= m11
        return
    a_old = a.copy()
    a *= m00
    a += m01 * b
    b *= m11
    b += m10 * a_old


def _pair_view(state: ComplexArray, first: int, second: int, n: int) -> tuple[ComplexArray, int]:
    """Reshape so axes 1 and 3 hold the lower and higher of the two qubits."""
    low, high = (first, second) if first < second else (second, first)
    shape = (1 << low, 2, 1 << (high - low - 1), 2, 1 << (n - 1 - high))
    return state.reshape(shape), low


def _component(view: ComplexArray, low_bit: int, high_bit: int) -> ComplexArray:
    return view[:, low_bit, :, high_bit, :]


def _swap_parts(x: ComplexArray, y: ComplexArray) -> None:
    saved = x.copy()
    x[...] = y
    y[...] = saved


def apply_x(state: ComplexArray, qubit: int, n: int) -> None:
    _apply_single(state, "x", qubit, n)


def apply_y(state: ComplexArray, qubit: int, n: int) -> None:
    _apply_single(state, "y", qubit, n)


def apply_z(state: ComplexArray, qubit: int, n: int) -> None:
    _apply_single(state, "z", qubit, n)


def apply_h(state: ComplexArray, qubit: int, n: int) -> None:
    _apply_single(state, "h", qubit, n)


def apply_s(state: ComplexArray, qubit: int, n: int) -> None:
    _apply_single(state, "s", qubit, n)


def apply_t(state: ComplexArray, qubit: int, n: int) -> None:
    _apply_single(state, "t", qubit, n)


def apply_cx(state: ComplexArray, control: int, target: int, n: int) -> None:
    _check(state, (control, target), n)
    view, low = _pair_view(state, control, target, n)
    if control == low:
        # Control is axis 1, target is axis 3.
        _swap_parts(_component(view, 1, 0), _component(view, 1, 1))
    else:
        # Control is axis 3, target is axis 1.
        _swap_parts(_component(view, 0, 1), _component(view, 1, 1))


def apply_cz(state: ComplexArray, control: int, target: int, n: int) -> None:
    _check(state, (control, target), n)
    view, _ = _pair_view(state, control, target, n)
    both_one = _component(view, 1, 1)
    both_one *= -1.0


def apply_swap(state: ComplexArray, a: int, b: int, n: int) -> None:
    _check(state, (a, b), n)
    view, _ = _pair_view(state, a, b, n)
    _swap_parts(_component(view, 0, 1), _component(view, 1, 0))


def apply_gate(state: ComplexArray, gate: str, qubits: tuple[int, ...], n: int) -> None:
    """Apply one named gate in place."""
    if gate not in GATE_ARITY:
        raise ValueError(f"Unsupported gate: {gate}")
    if len(qubits) != GATE_ARITY[gate]:
        raise ValueError(f"Gate {gate} needs {GATE_ARITY[gate]} qubit(s)")
    if gate in _SINGLE_QUBIT:
        _apply_single(state, gate, qubits[0], n)
    elif gate == "cx":
        apply_cx(state, qubits[0], qubits[1], n)
    elif gate == "cz":
        apply_cz(state, qubits[0], qubits[1], n)
    else:
        apply_swap(state, qubits[0], qubits[1], n)


def statevector_bytes(n_qubits: int, bytes_per_complex: int = 16) -> int:
    # Cap the exponent before shifting so hostile inputs cannot create huge integers.
    if n_qubits < 1 or n_qubits > 62 or bytes_per_complex not in (8, 16):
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
    if overhead_factor < 1 or not np.isfinite(overhead_factor):
        raise ValueError("overhead_factor must be finite and >= 1")
    required_bytes = int(statevector_bytes(n) * overhead_factor)
    if max_memory_bytes is not None:
        if max_memory_bytes < 1:
            raise ValueError("max_memory_bytes must be positive or None")
        if required_bytes > max_memory_bytes:
            raise MemoryError(
                f"Estimated peak memory {required_bytes} bytes exceeds "
                f"the configured budget of {max_memory_bytes} bytes"
            )

    state = np.zeros(1 << n, dtype=np.complex128)
    state[0] = 1.0 + 0.0j
    for op in circuit.operations:
        apply_gate(state, op.gate, op.qubits, n)
    return state


def state_probabilities(state: ComplexArray) -> NDArray[np.float64]:
    p = np.abs(state) ** 2
    total = float(p.sum())
    if not np.isfinite(total) or total <= 0:
        raise ValueError("Invalid state norm")
    return p / total


def _n_qubits_of(state: ComplexArray) -> int:
    size = int(state.size)
    if size < 2 or size & (size - 1):
        raise ValueError("State length must be a power of two, at least 2")
    return size.bit_length() - 1


def sample_counts(state: ComplexArray, shots: int, seed: int | None = None) -> dict[str, int]:
    """Draw measurement outcomes in the computational basis.

    Pass an integer ``seed`` for a reproducible result. The returned keys are
    bitstrings with qubit 0 on the left.
    """
    if isinstance(shots, bool) or not isinstance(shots, int) or not 1 <= shots <= MAX_SHOTS:
        raise ValueError(f"shots must be an integer from 1 to {MAX_SHOTS}")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int) or seed < 0):
        raise ValueError("seed must be a non-negative integer or None")
    n = _n_qubits_of(state)
    probabilities = state_probabilities(state)
    rng = np.random.default_rng(seed)
    draws = rng.choice(probabilities.size, size=shots, p=probabilities)
    indices, counts = np.unique(draws, return_counts=True)
    return {format(int(i), f"0{n}b"): int(c) for i, c in zip(indices, counts, strict=True)}


def top_probabilities(
    state: ComplexArray, k: int = 32, threshold: float = 1e-12
) -> list[tuple[str, float]]:
    """Return up to ``k`` most likely basis states as (bitstring, probability)."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")
    n = _n_qubits_of(state)
    probabilities = state_probabilities(state)
    candidates = np.flatnonzero(probabilities > threshold)
    if candidates.size > k:
        best = np.argpartition(probabilities[candidates], -k)[-k:]
        candidates = candidates[best]
    order = candidates[np.argsort(-probabilities[candidates], kind="stable")]
    return [(format(int(i), f"0{n}b"), float(probabilities[i])) for i in order]
