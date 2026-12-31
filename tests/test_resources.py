import pytest

from qpc.resources import estimate_statevector, hardware_dict, max_qubits_for_budget


def test_estimator():
    r = estimate_statevector(10, 2.0)
    assert r["state_bytes"] == 16 * 2**10
    assert r["estimated_peak_bytes"] == 2 * 16 * 2**10


def test_invalid_overhead():
    with pytest.raises(ValueError):
        estimate_statevector(10, 0.5)
    with pytest.raises(ValueError):
        max_qubits_for_budget(1 << 30, 0.5)


def test_max_qubits_for_budget():
    assert max_qubits_for_budget(1 << 30) == 24  # 2.5 * 16 * 2**24 = 640 MiB
    assert max_qubits_for_budget(10) == 0
    n = max_qubits_for_budget(1 << 30)
    assert int(16 * 2**n * 2.5) <= 1 << 30 < int(16 * 2 ** (n + 1) * 2.5)


def test_hardware_dict_fields():
    info = hardware_dict()
    assert {"system", "machine", "logical_cpus", "max_qubits_default_budget"} <= set(info)
