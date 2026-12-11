from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal

GateName = Literal["x", "h", "cx"]

@dataclass(frozen=True)
class Operation:
    gate: GateName
    qubits: tuple[int, ...]

@dataclass
class Circuit:
    n_qubits: int
    operations: list[Operation] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.n_qubits < 1:
            raise ValueError("n_qubits must be at least 1")

    def add(self, gate: GateName, *qubits: int) -> "Circuit":
        expected = 2 if gate == "cx" else 1
        if len(qubits) != expected or len(set(qubits)) != len(qubits):
            raise ValueError(f"Invalid qubit arguments for {gate}")
        if any(q < 0 or q >= self.n_qubits for q in qubits):
            raise ValueError("Qubit index out of range")
        self.operations.append(Operation(gate, tuple(qubits)))
        return self

    def x(self, q: int) -> "Circuit":
        return self.add("x", q)

    def h(self, q: int) -> "Circuit":
        return self.add("h", q)

    def cx(self, control: int, target: int) -> "Circuit":
        return self.add("cx", control, target)
