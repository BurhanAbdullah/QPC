import pytest

from qpc.resources import estimate_statevector


def test_estimator():
    r = estimate_statevector(10, 2.0)
    assert r["state_bytes"] == 16 * 2**10
    assert r["estimated_peak_bytes"] == 2 * 16 * 2**10


@pytest.mark.parametrize("factor", [0.5, float("nan"), float("inf"), True])
def test_invalid_overhead(factor):
    with pytest.raises(ValueError):
        estimate_statevector(10, factor)
