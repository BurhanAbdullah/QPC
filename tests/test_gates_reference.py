"""Check every gate against an independent dense-matrix reference."""

from __future__ import annotations

import itertools

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from qpc.circuit import GATE_ARITY, Circuit
from qpc.simulation.statevector import apply_gate, simulate

I2 = np.eye(2, dtype=complex)
R = 1 / np.sqrt(2)
MATS = {
    "x": np.array([[0, 1], [1, 0]], dtype=complex),
    "y": np.array([[0, -1j], [1j, 0]]),
    "z": np.array([[1, 0], [0, -1]], dtype=complex),
    "h": np.array([[R, R], [R, -R]], dtype=complex),
    "s": np.array([[1, 0], [0, 1j]]),
    "t": np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]]),
}


def reference_unitary(gate: str, qubits: tuple[int, ...], n: int) -> np.ndarray:
    """Build the full 2**n matrix by brute force. Qubit 0 is the leftmost bit."""
    dim = 1 << n
    u = np.zeros((dim, dim), dtype=complex)
    for col in range(dim):
        bits = [(col >> (n - 1 - q)) & 1 for q in range(n)]
        if gate in MATS:
            q = qubits[0]
            for out_bit in (0, 1):
                amp = MATS[gate][out_bit, bits[q]]
                if amp != 0:
                    new = bits.copy()
                    new[q] = out_bit
                    row = sum(b << (n - 1 - i) for i, b in enumerate(new))
                    u[row, col] += amp
            continue
        new, amp = bits.copy(), 1.0 + 0j
        a, b = qubits
        if gate == "cx" and bits[a]:
            new[b] ^= 1
        elif gate == "cz" and bits[a] and bits[b]:
            amp = -1.0
        elif gate == "swap":
            new[a], new[b] = bits[b], bits[a]
        row = sum(bit << (n - 1 - i) for i, bit in enumerate(new))
        u[row, col] += amp
    return u


def random_state(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.normal(size=1 << n) + 1j * rng.normal(size=1 << n)
    return (v / np.linalg.norm(v)).astype(np.complex128)


CASES = [
    (gate, qubits, n)
    for n in (1, 2, 3, 4)
    for gate, arity in GATE_ARITY.items()
    for qubits in itertools.permutations(range(n), arity)
]


@pytest.mark.parametrize(("gate", "qubits", "n"), CASES)
def test_gate_matches_dense_reference(gate: str, qubits: tuple[int, ...], n: int) -> None:
    state = random_state(n, seed=hash((gate, qubits, n)) % 2**32)
    expected = reference_unitary(gate, qubits, n) @ state
    actual = state.copy()
    apply_gate(actual, gate, qubits, n)
    np.testing.assert_allclose(actual, expected, atol=1e-12)


@pytest.mark.parametrize("gate", ["x", "y", "z", "h", "cx", "cz", "swap"])
def test_self_inverse_gates(gate: str) -> None:
    n = 3
    qubits = tuple(range(GATE_ARITY[gate]))
    state = random_state(n, 7)
    work = state.copy()
    apply_gate(work, gate, qubits, n)
    apply_gate(work, gate, qubits, n)
    np.testing.assert_allclose(work, state, atol=1e-12)


def test_s_squared_is_z_and_t_squared_is_s() -> None:
    state = random_state(2, 3)
    a, b = state.copy(), state.copy()
    apply_gate(a, "s", (1,), 2)
    apply_gate(a, "s", (1,), 2)
    apply_gate(b, "z", (1,), 2)
    np.testing.assert_allclose(a, b, atol=1e-12)
    c, d = state.copy(), state.copy()
    apply_gate(c, "t", (0,), 2)
    apply_gate(c, "t", (0,), 2)
    apply_gate(d, "s", (0,), 2)
    np.testing.assert_allclose(c, d, atol=1e-12)


def test_ghz_state() -> None:
    n = 5
    c = Circuit(n).h(0)
    for t in range(1, n):
        c.cx(0, t)
    state = simulate(c)
    expected = np.zeros(1 << n, dtype=complex)
    expected[0] = expected[-1] = 1 / np.sqrt(2)
    np.testing.assert_allclose(state, expected, atol=1e-12)


def test_swap_moves_excitation() -> None:
    state = simulate(Circuit(3).x(0).swap(0, 2))
    assert abs(state[0b001]) == pytest.approx(1.0)


@settings(max_examples=60, deadline=None)
@given(
    n=st.integers(min_value=2, max_value=6),
    data=st.data(),
)
def test_random_circuits_stay_normalised_and_match_reference(n: int, data: st.DataObject) -> None:
    circuit = Circuit(n)
    ref = np.zeros(1 << n, dtype=complex)
    ref[0] = 1
    for _ in range(data.draw(st.integers(0, 25))):
        gate = data.draw(st.sampled_from(sorted(GATE_ARITY)))
        qubits = tuple(
            data.draw(
                st.lists(
                    st.integers(0, n - 1),
                    min_size=GATE_ARITY[gate],
                    max_size=GATE_ARITY[gate],
                    unique=True,
                )
            )
        )
        circuit.add(gate, *qubits)  # type: ignore[arg-type]
        ref = reference_unitary(gate, qubits, n) @ ref
    state = simulate(circuit)
    assert np.linalg.norm(state) == pytest.approx(1.0, abs=1e-9)
    np.testing.assert_allclose(state, ref, atol=1e-9)
