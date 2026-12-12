from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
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
        if (
            isinstance(self.n_qubits, bool)
            or not isinstance(self.n_qubits, int)
            or self.n_qubits < 1
        ):
            raise ValueError("n_qubits must be a positive integer")

    def add(self, gate: GateName, *qubits: int) -> Circuit:
        if gate not in ("x", "h", "cx"):
            raise ValueError(f"Unsupported gate: {gate}")
        expected = 2 if gate == "cx" else 1
        if (
            len(qubits) != expected
            or any(isinstance(q, bool) or not isinstance(q, int) for q in qubits)
            or len(set(qubits)) != len(qubits)
        ):
            raise ValueError(f"Invalid qubit arguments for {gate}")
        if any(q < 0 or q >= self.n_qubits for q in qubits):
            raise ValueError("Qubit index out of range")
        self.operations.append(Operation(gate, tuple(qubits)))
        return self

    def x(self, q: int) -> Circuit:
        return self.add("x", q)

    def h(self, q: int) -> Circuit:
        return self.add("h", q)

    def cx(self, control: int, target: int) -> Circuit:
        return self.add("cx", control, target)

    def to_dict(self) -> dict[str, object]:
        """Return the stable, versioned JSON-compatible circuit representation."""
        return {
            "schema_version": 1,
            "n_qubits": self.n_qubits,
            "operations": [
                {"gate": operation.gate, "qubits": list(operation.qubits)}
                for operation in self.operations
            ],
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> Circuit:
        """Build a validated circuit from schema version 1 data."""
        if (
            isinstance(payload.get("schema_version"), bool)
            or not isinstance(payload.get("schema_version"), int)
            or payload.get("schema_version") != 1
        ):
            raise ValueError("Unsupported circuit schema_version")
        n_qubits = payload.get("n_qubits")
        operations = payload.get("operations")
        if isinstance(n_qubits, bool) or not isinstance(n_qubits, int):
            raise ValueError("n_qubits must be an integer")
        if not isinstance(operations, list):
            raise ValueError("operations must be a list")
        circuit = cls(n_qubits)
        for index, operation in enumerate(operations):
            if not isinstance(operation, Mapping):
                raise ValueError(f"operation {index} must be an object")
            gate = operation.get("gate")
            qubits = operation.get("qubits")
            if not isinstance(gate, str) or not isinstance(qubits, list):
                raise ValueError(f"operation {index} has invalid gate or qubits")
            circuit.add(gate, *qubits)
        return circuit

    def fingerprint(self) -> str:
        """Return a SHA-256 identity for the canonical circuit representation."""
        canonical = json.dumps(
            self.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()
