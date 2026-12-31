from __future__ import annotations

import os
import platform
from dataclasses import asdict, dataclass

from qpc.simulation.statevector import (
    DEFAULT_MEMORY_BUDGET_BYTES,
    DEFAULT_OVERHEAD_FACTOR,
    statevector_bytes,
)


@dataclass(frozen=True)
class HardwareInfo:
    system: str
    machine: str
    logical_cpus: int
    available_ram_bytes: int | None


def detect_hardware() -> HardwareInfo:
    ram = None
    try:
        import psutil

        ram = int(psutil.virtual_memory().available)
    except ImportError:
        pass
    return HardwareInfo(platform.system(), platform.machine(), os.cpu_count() or 1, ram)


def estimate_statevector(
    n_qubits: int, overhead_factor: float = DEFAULT_OVERHEAD_FACTOR
) -> dict[str, int | float]:
    if overhead_factor < 1:
        raise ValueError("overhead_factor must be >= 1")
    base = statevector_bytes(n_qubits)
    return {
        "state_bytes": base,
        "estimated_peak_bytes": int(base * overhead_factor),
        "overhead_factor": overhead_factor,
    }


def max_qubits_for_budget(
    budget_bytes: int, overhead_factor: float = DEFAULT_OVERHEAD_FACTOR
) -> int:
    """Largest qubit count whose estimated peak memory fits in ``budget_bytes``.

    Returns 0 when not even one qubit fits.
    """
    if overhead_factor < 1:
        raise ValueError("overhead_factor must be >= 1")
    best = 0
    for n in range(1, 63):
        if int(statevector_bytes(n) * overhead_factor) > budget_bytes:
            break
        best = n
    return best


def hardware_dict() -> dict[str, object]:
    info = asdict(detect_hardware())
    info["max_qubits_default_budget"] = max_qubits_for_budget(DEFAULT_MEMORY_BUDGET_BYTES)
    ram = info["available_ram_bytes"]
    info["max_qubits_available_ram"] = max_qubits_for_budget(ram) if isinstance(ram, int) else None
    return info
