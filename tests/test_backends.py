import numpy as np
import pytest

from qpc.backends import CPUStatevectorBackend, get_backend
from qpc.circuit import Circuit


def test_cpu_backend_returns_exact_state_and_seeded_counts():
    backend = get_backend()
    assert isinstance(backend, CPUStatevectorBackend)
    result = backend.run(Circuit(2).h(0).cx(0, 1), shots=256, seed=42)
    np.testing.assert_allclose(
        result.statevector,
        [1 / np.sqrt(2), 0, 0, 1 / np.sqrt(2)],
        atol=1e-12,
    )
    assert result.counts is not None
    assert sum(result.counts.values()) == 256
    assert result.metadata["backend_type"] == "classical_simulation"
    assert result.metadata["is_physical_qpu"] is False
    assert result.metadata["seed"] == 42
    assert result.metadata["circuit_sha256"] == Circuit(2).h(0).cx(0, 1).fingerprint()


def test_backend_rejects_invalid_shots():
    with pytest.raises(ValueError, match="shots"):
        get_backend().run(Circuit(1), shots=0)


def test_unknown_backend_is_rejected():
    with pytest.raises(ValueError, match="Unknown backend"):
        get_backend("not-installed")
