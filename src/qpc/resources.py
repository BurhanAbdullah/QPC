from __future__ import annotations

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


def estimate_statevector(n_qubits: int, overhead_factor: float = 2.5) -> dict[str, int | float]:
    if overhead_factor < 1:
        raise ValueError("overhead_factor must be >= 1")
    base = statevector_bytes(n_qubits)
    return {
        "state_bytes": base,
        "estimated_peak_bytes": int(base * overhead_factor),
        "overhead_factor": overhead_factor,
    }


def hardware_dict() -> dict[str, object]:
    return asdict(detect_hardware())
