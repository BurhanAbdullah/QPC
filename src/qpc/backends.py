from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from qpc.circuit import Circuit
from qpc.simulation.measurement import sample_counts
from qpc.simulation.statevector import (
    DEFAULT_MEMORY_BUDGET_BYTES,
    simulate,
)


@dataclass(frozen=True)
class BackendCapabilities:
    """Machine-readable execution capabilities exposed by a backend."""

    supported_gates: tuple[str, ...]
    returns_statevector: bool
    supports_sampling: bool
    is_physical_qpu: bool
    max_qubits: int | None = None


@dataclass(frozen=True)
class BackendResult:
    statevector: NDArray[np.complex128] | None
    counts: dict[str, int] | None
    metadata: dict[str, object]


class ExecutionBackend(Protocol):
    name: str
    capabilities: BackendCapabilities

    def run(
        self,
        circuit: Circuit,
        *,
        shots: int | None = None,
        seed: int | None = None,
        max_memory_bytes: int | None = DEFAULT_MEMORY_BUDGET_BYTES,
    ) -> BackendResult:
        ...


class CPUStatevectorBackend:
    """Exact state-vector reference backend running on the local CPU."""

    name = "cpu-statevector"
    capabilities = BackendCapabilities(
        supported_gates=("x", "h", "cx"),
        returns_statevector=True,
        supports_sampling=True,
        is_physical_qpu=False,
    )

    def run(
        self,
        circuit: Circuit,
        *,
        shots: int | None = None,
        seed: int | None = None,
        max_memory_bytes: int | None = DEFAULT_MEMORY_BUDGET_BYTES,
    ) -> BackendResult:
        if shots is not None and (
            isinstance(shots, bool) or not isinstance(shots, int) or shots < 1
        ):
            raise ValueError("shots must be a positive integer or None")
        if seed is not None and (
            isinstance(seed, bool) or not isinstance(seed, int) or seed < 0
        ):
            raise ValueError("seed must be a non-negative integer or None")
        state = simulate(circuit, max_memory_bytes=max_memory_bytes)
        counts = sample_counts(state, shots, seed=seed) if shots is not None else None
        return BackendResult(
            statevector=state,
            counts=counts,
            metadata={
                "backend": self.name,
                "backend_type": "classical_simulation",
                "is_physical_qpu": False,
                "n_qubits": circuit.n_qubits,
                "gate_count": len(circuit.operations),
                "circuit_sha256": circuit.fingerprint(),
                "shots": shots,
                "seed": seed,
                "precision": "complex128",
                "bit_order": "qubit-0-most-significant-bit",
            },
        )


def get_backend(name: str = "cpu-statevector") -> ExecutionBackend:
    """Resolve a built-in backend by its stable identifier."""
    if name == "cpu-statevector":
        return CPUStatevectorBackend()
    raise ValueError(f"Unknown backend {name!r}; available: cpu-statevector")
