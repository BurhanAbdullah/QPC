from __future__ import annotations
import numpy as np
from numpy.typing import NDArray
from qpc.circuit import Circuit

ComplexArray = NDArray[np.complex128]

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

def simulate(circuit: Circuit) -> ComplexArray:
    n = circuit.n_qubits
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
    p = np.abs(state) ** 2
    total = float(p.sum())
    if not np.isfinite(total) or total <= 0:
        raise ValueError("Invalid state norm")
    return p / total

def statevector_bytes(n_qubits: int, bytes_per_complex: int = 16) -> int:
    if n_qubits < 1 or bytes_per_complex not in (8, 16):
        raise ValueError("Invalid qubit count or complex precision")
    return (1 << n_qubits) * bytes_per_complex
