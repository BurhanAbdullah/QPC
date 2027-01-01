"""Circuit representation, validation and safe JSON loading.

Qubit 0 is the most significant bit of a basis-state index. In a printed
bitstring such as ``"01"``, the leftmost character is qubit 0.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, get_args

GateName = Literal["x", "y", "z", "h", "s", "t", "cx", "cz", "swap"]

#: Number of qubits each gate acts on.
GATE_ARITY: dict[str, int] = {
    "x": 1,
    "y": 1,
    "z": 1,
    "h": 1,
    "s": 1,
    "t": 1,
    "cx": 2,
    "cz": 2,
    "swap": 2,
}

#: Hard limits. They keep hostile or accidental inputs from exhausting the host.
MAX_QUBITS = 62
MAX_OPERATIONS = 1_000_000
MAX_CIRCUIT_FILE_BYTES = 16 * 1024 * 1024


def _is_int(value: object) -> bool:
    # bool is a subclass of int in Python, so exclude it explicitly.
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class Operation:
    gate: GateName
    qubits: tuple[int, ...]


@dataclass
class Circuit:
    n_qubits: int
    operations: list[Operation] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not _is_int(self.n_qubits):
            raise ValueError("n_qubits must be an integer")
        if self.n_qubits < 1:
            raise ValueError("n_qubits must be at least 1")
        if self.n_qubits > MAX_QUBITS:
            raise ValueError(f"n_qubits must be at most {MAX_QUBITS}")

    def add(self, gate: GateName, *qubits: int) -> Circuit:
        if gate not in GATE_ARITY:
            raise ValueError(f"Unsupported gate: {gate!r}")
        if len(qubits) != GATE_ARITY[gate] or len(set(qubits)) != len(qubits):
            raise ValueError(f"Invalid qubit arguments for {gate}")
        if not all(_is_int(q) for q in qubits):
            raise ValueError("Qubit indices must be integers")
        if any(q < 0 or q >= self.n_qubits for q in qubits):
            raise ValueError("Qubit index out of range")
        if len(self.operations) >= MAX_OPERATIONS:
            raise ValueError(f"A circuit holds at most {MAX_OPERATIONS} operations")
        self.operations.append(Operation(gate, tuple(qubits)))
        return self

    def x(self, q: int) -> Circuit:
        return self.add("x", q)

    def y(self, q: int) -> Circuit:
        return self.add("y", q)

    def z(self, q: int) -> Circuit:
        return self.add("z", q)

    def h(self, q: int) -> Circuit:
        return self.add("h", q)

    def s(self, q: int) -> Circuit:
        return self.add("s", q)

    def t(self, q: int) -> Circuit:
        return self.add("t", q)

    def cx(self, control: int, target: int) -> Circuit:
        return self.add("cx", control, target)

    def cz(self, control: int, target: int) -> Circuit:
        return self.add("cz", control, target)

    def swap(self, a: int, b: int) -> Circuit:
        return self.add("swap", a, b)

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_qubits": self.n_qubits,
            "operations": [{"gate": op.gate, "qubits": list(op.qubits)} for op in self.operations],
        }

    @classmethod
    def from_dict(cls, data: object) -> Circuit:
        """Build a circuit from parsed JSON, rejecting anything unexpected."""
        if not isinstance(data, dict):
            raise ValueError("Circuit must be a JSON object")
        unknown = set(data) - {"n_qubits", "operations"}
        if unknown:
            raise ValueError(f"Unknown circuit fields: {sorted(map(str, unknown))}")
        if "n_qubits" not in data or "operations" not in data:
            raise ValueError("Circuit needs 'n_qubits' and 'operations'")
        operations = data["operations"]
        if not isinstance(operations, list):
            raise ValueError("'operations' must be a list")
        if len(operations) > MAX_OPERATIONS:
            raise ValueError(f"A circuit holds at most {MAX_OPERATIONS} operations")
        circuit = cls(data["n_qubits"])
        valid_gates = set(get_args(GateName))
        for index, op in enumerate(operations):
            if not isinstance(op, dict) or set(op) != {"gate", "qubits"}:
                raise ValueError(f"Operation {index} must have exactly 'gate' and 'qubits'")
            gate, qubits = op["gate"], op["qubits"]
            if not isinstance(gate, str) or gate not in valid_gates:
                raise ValueError(f"Operation {index} has an unsupported gate")
            if not isinstance(qubits, list):
                raise ValueError(f"Operation {index}: 'qubits' must be a list")
            try:
                circuit.add(gate, *qubits)  # type: ignore[arg-type]
            except ValueError as exc:
                raise ValueError(f"Operation {index}: {exc}") from exc
        return circuit

    def dumps(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


def load_circuit(path: Path | str, *, max_bytes: int = MAX_CIRCUIT_FILE_BYTES) -> Circuit:
    """Load a circuit from a JSON file with size and structure checks."""
    file_path = Path(path)
    if not file_path.is_file():
        raise ValueError(f"Circuit file not found: {file_path}")
    if file_path.stat().st_size > max_bytes:
        raise ValueError(f"Circuit file is larger than {max_bytes} bytes")
    with file_path.open("rb") as handle:
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"Circuit file is larger than {max_bytes} bytes")
    try:
        data = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(f"Circuit file is not valid JSON: {exc}") from exc
    return Circuit.from_dict(data)


def bell_circuit() -> Circuit:
    """Two-qubit Bell state, (|00> + |11>) / sqrt(2)."""
    return Circuit(2).h(0).cx(0, 1)


def ghz_circuit(n_qubits: int) -> Circuit:
    """GHZ state on ``n_qubits`` qubits, (|0...0> + |1...1>) / sqrt(2)."""
    if n_qubits < 2:
        raise ValueError("A GHZ circuit needs at least 2 qubits")
    circuit = Circuit(n_qubits).h(0)
    for target in range(1, n_qubits):
        circuit.cx(0, target)
    return circuit
