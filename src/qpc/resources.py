from __future__ import annotations

import math
import os
import platform
from dataclasses import asdict, dataclass

from qpc.simulation.statevector import statevector_bytes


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
    n_qubits: int, overhead_factor: float = 2.5
) -> dict[str, int | float]:
    if (
        isinstance(overhead_factor, bool)
        or not isinstance(overhead_factor, (int, float))
        or (isinstance(overhead_factor, float) and not math.isfinite(overhead_factor))
        or overhead_factor < 1
    ):
        raise ValueError("overhead_factor must be finite and >= 1")
    base = statevector_bytes(n_qubits)
    estimated_bytes = base * overhead_factor
    if isinstance(estimated_bytes, float) and not math.isfinite(estimated_bytes):
        raise ValueError("Estimated memory requirement exceeds numeric range")
    return {
        "state_bytes": base,
        "estimated_peak_bytes": math.ceil(estimated_bytes),
        "overhead_factor": overhead_factor,
    }


def hardware_dict() -> dict[str, object]:
    return asdict(detect_hardware())
