# QPC MVP Architecture

The current execution path is:

```text
Python SDK / CLI
       |
       v
Circuit IR + gate validation
       |
       v
Resource preflight (state-vector memory)
       |
       v
ExecutionBackend protocol
       |
       v
CPUStatevectorBackend
       |
       +--> Exact complex128 state vector
       |
       +--> Optional seeded computational-basis sampling
       |
       v
BackendResult + execution metadata
```

## Circuit interchange and identity

Circuit schema version 1 is represented as JSON-compatible data containing the qubit count and ordered gate operations. Deserialization passes every operation through the same validation path as programmatic circuit construction. The canonical JSON representation is hashed with SHA-256; this fingerprint identifies the ordered circuit definition, not its semantic equivalence class. Backend run metadata records the fingerprint for traceability.

## Backend contract

`ExecutionBackend` defines a stable `run` interface and exposes `BackendCapabilities`. The initial `CPUStatevectorBackend` is the numerical reference implementation. It reports `backend_type=classical_simulation` and `is_physical_qpu=false`; this distinction must remain explicit in logs, benchmarks and user interfaces.

Future backends (stabilizer, MPS/tensor networks, CUDA, ROCm, Metal, distributed and external QPU providers) must declare supported gates, sampling and state-vector capabilities, limits, and whether execution occurs on a physical QPU. A backend must not be selected unless it satisfies the circuit's requirements. Silent fallback is prohibited.

## State-vector and measurement conventions

For an `n`-qubit pure state, the state vector contains `2**n` complex amplitudes. The CPU reference uses complex128 (16 bytes per amplitude). The memory preflight estimates peak working memory using a configurable overhead factor before allocation.

Computational-basis bitstrings use qubit 0 as the most-significant (leftmost) bit. This agrees with the bit masks used by the gate kernels. Sampling uses NumPy's `default_rng(seed)`; a fixed seed is reproducible for a fixed NumPy RNG implementation/version, but the project does not promise identical random streams across all future NumPy versions.

## Validation boundaries

- Exact state-vector results are the correctness reference for small circuits.
- Measurement distributions are checked against analytic basis and Bell-state expectations.
- Every result records backend identity, simulation-vs-QPU status, qubit count, gate count, shots, seed, precision and bit ordering.
- Performance claims require raw benchmark data and host/runtime metadata.
- Optional encryption protects local artifacts at rest; it is not DRM and does not hide algorithms from users.
