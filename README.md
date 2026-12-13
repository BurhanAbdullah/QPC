# QPC — Quantum-Classical Computing Platform

**A hardware-adaptive research and engineering platform for quantum-circuit simulation and quantum-inspired computing on ordinary computers.**

QPC is being developed as a universal *software platform* across CPU-based PCs first, with a capability-driven path toward GPU, distributed and external quantum-processing backends. The first milestone is a trustworthy, resource-aware CPU simulator with reproducible numerical behaviour and security-conscious engineering.

> **Scientific boundary:** QPC does not convert classical transistors into physical qubits. A circuit simulated on a CPU or GPU is a classical numerical simulation of a quantum state. Execution on a physical quantum processor will be identified separately and will require an explicitly integrated provider or device.

## Project status

<details>
<summary><strong>Implemented in the current starter milestone</strong></summary>

- Python package layout and a small circuit representation.
- CPU state-vector simulation for the **X**, **Hadamard (H)** and **controlled-X (CX/CNOT)** gates.
- State probability calculation with finite-state and normalization checks.
- Computational-basis sampling with explicit shot counts, seeded reproducibility and documented bit ordering.
- A typed execution-backend contract and CPU reference backend with run metadata.
- State-vector memory estimation and a pre-allocation memory guard.
- Basic host inspection (operating system, machine architecture and logical CPU count; available RAM when the optional `psutil` dependency is installed).
- Optional AES-256-GCM file encryption/decryption helper.
- Unit tests for gate behaviour, Bell-state sampling, seeded measurement, circuit serialization/fingerprints, invalid inputs, memory estimates and authenticated-encryption tamper detection.
- GitHub Actions test matrix and CodeQL workflow definitions.

</details>

<details>
<summary><strong>Planned — not yet implemented or validated</strong></summary>

- Capability-driven backend registry and adaptive execution planner.
- GPU backends (CUDA, ROCm and Metal), distributed execution, stabilizer and tensor-network methods.
- Density-matrix simulation, noise channels and hardware calibration interfaces.
- External QPU provider adapters.
- Reproducible benchmark suite, published performance baselines and power/energy measurements.
- OS credential-store integration, managed key rotation, signed release pipeline and full security review.
- GUI and long-running workflow orchestration.

These are roadmap items, not current capabilities. No quantum advantage, cross-device performance, security certification or hardware compatibility is claimed without measured evidence.

## Architecture

```text
User / Python SDK / CLI
          |
          v
     Circuit model
          |
          v
  Validation + preflight
   |                |
   v                v
Resource estimate  Capability checks (planned)
   |                |
   +-------+--------+
           |
           v
     Execution planner (planned)
           |
           v
     Backend interface (implemented)
           |
           +---- CPU state-vector backend (implemented)
           +---- GPU backends (planned)
           +---- tensor/stabilizer backends (planned)
           +---- external QPU adapters (planned)
           |
           v
   Results + run metadata (expanding)
           |
           v
  Validation / benchmarks / reports
```

The CPU state-vector backend is the initial correctness reference. Optimized backends must preserve documented circuit semantics and be checked against reference results on circuits small enough for exact comparison.

## Execution and measurement API

Circuit objects can be serialized with `Circuit.to_dict()` using schema version 1, reconstructed through validated `Circuit.from_dict()` input, and assigned a stable SHA-256 fingerprint through `Circuit.fingerprint()`. The backend includes that fingerprint in every run result so benchmark records can identify the exact circuit definition. The `CPUStatevectorBackend` implements the initial backend contract. `get_backend("cpu-statevector")` returns this classical simulator; unknown backend identifiers fail explicitly rather than silently falling back. A run returns the exact state vector, optional sampled counts, and metadata that labels the execution as a classical simulation (not a physical QPU run).

```python
from qpc.backends import get_backend
from qpc.circuit import Circuit

backend = get_backend("cpu-statevector")
result = backend.run(Circuit(2).h(0).cx(0, 1), shots=10_000, seed=2026)
print(result.counts)  # reproducible for the same NumPy RNG implementation
print(result.metadata)
```

Measurement bitstrings use qubit 0 as the most-significant/leftmost bit, consistent with the circuit simulator's gate indexing. Counts include observed outcomes only; their values sum to the requested number of shots.

## Mathematical and resource model

For an \(n\)-qubit pure state, the state vector contains \(2^n\) complex amplitudes:

\[
|\psi\rangle = \sum_{i=0}^{2^n-1} \alpha_i |i\rangle,
\qquad
\sum_i |\alpha_i|^2 = 1.
\]

With complex128 amplitudes (16 bytes each), the state-vector storage requirement is

\[
M_{\mathrm{state}} = 16 \times 2^n \quad \text{bytes}.
\]

The current preflight estimator uses a configurable overhead factor (default 2.5) to approximate temporary working memory:

[
M_{\mathrm{estimated}} = \lceil 2.5 \times M_{\mathrm{state}} \rceil.
]

The simulator defaults to a 1 GiB estimated-peak-memory ceiling and rejects a circuit before allocation if the estimate exceeds the configured budget. This is a conservative guard, **not** a guarantee of available physical memory; actual memory use depends on the runtime, operating system and NumPy implementation. Users may explicitly set another budget through the Python API.

## Requirements

- Python 3.11 or newer.
- NumPy (installed as a core dependency).
- Optional extras:
  - `dev`: pytest, coverage, Ruff, mypy and Hypothesis.
  - `security`: cryptography and Argon2 package dependencies. The current file-encryption helper uses the cryptography package; Argon2 integration is not yet implemented.
  - `hardware`: psutil for available-memory reporting.

## Installation

### Download a ready-to-install package

When a version is published, download the `.whl` file from the [QPC GitHub Releases page](https://github.com/BurhanAbdullah/QPC/releases), then install it in a virtual environment:

```bash
python -m pip install ./qpc-0.1.0-py3-none-any.whl
qpc --version
qpc doctor
```

The release workflow builds the wheel and source archive and attaches SHA-256 checksums. Until the first tagged release is published, use the source-install instructions below. The project is not yet published on PyPI, so `pip install qpc` is not currently the supported installation method.

### Install from source (current development version)

```bash
git clone https://github.com/BurhanAbdullah/QPC.git
cd QPC
python -m pip install .
```

For contributors, install development dependencies with `python -m pip install -e ".[dev,security,hardware]"`.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,security,hardware]"
```

### Linux / macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,security,hardware]"
```

If PowerShell blocks activation, use the platform's approved virtual-environment activation policy or invoke the environment's Python executable directly.

## Quick start

Validate and execute the included Bell-state example:

```bash
qpc example bell --output bell.json
qpc validate bell.json
qpc run bell.json --shots 10000 --seed 2026 --output bell-results.json
```

The built-in example command writes a portable Bell-state circuit file, so the workflow works from a wheel installation without cloning the source repository. The JSON result contains the circuit fingerprint, backend identity, simulation-vs-QPU flag, shot/seed metadata, sampled counts and non-zero basis probabilities. The command uses classical CPU simulation.

Inspect the host:

```bash
qpc doctor
```

Estimate state-vector memory for a circuit size:

```bash
qpc estimate --qubits 20
```

Run a circuit from Python:

```python
from qpc.circuit import Circuit
from qpc.simulation.statevector import simulate, state_probabilities

# Prepare a two-qubit Bell state: (|00> + |11>) / sqrt(2)
bell = Circuit(2).h(0).cx(0, 1)
state = simulate(bell)
probabilities = state_probabilities(state)

print(state)
print(probabilities)  # approximately [0.5, 0.0, 0.0, 0.5]
```

Run tests:

```bash
python -m pytest -q
ruff check .
```

## Security and privacy

Security is a design requirement, but this project is not yet security-certified.

- **Local artifact encryption:** the optional helper uses AES-256-GCM with a fresh 96-bit nonce and authenticated associated data. The caller must supply and securely store a 32-byte key.
- **Key management:** the helper does not yet provide a production key vault, password-based key derivation, key rotation, backup or recovery. Do not hard-code keys or commit them to the repository.
- **Transport:** any future network/provider integration must use correctly validated TLS and must not disable certificate verification.
- **Supply chain:** dependency auditing, SBOM generation, secret scanning, signed releases and build provenance are planned controls; do not assume they are already active.
- **Reverse engineering:** no software distributed to a machine controlled by its recipient can be guaranteed impossible to inspect or reverse engineer. QPC's goal is to protect sensitive data and release integrity, reduce attack surface and make tampering detectable—not to promise impossible secrecy.
- **Data minimization:** telemetry is off by default. Do not upload private circuits, datasets, keys or logs without explicit authorization.

See [SECURITY.md](SECURITY.md), [the threat model](docs/security/THREAT_MODEL.md) and [data handling policy](docs/security/DATA_HANDLING.md).

## Testing and research integrity

Every correctness or performance claim must be reproducible. Record the circuit, seed, backend, precision, hardware, operating system, dependency versions, run configuration and measurement method. Compare optimized backends with the CPU reference where feasible. Report failed and inconclusive experiments, not only favourable results.

The current CI workflow defines a Windows/Linux/macOS and Python-version matrix. A workflow definition is not proof that every matrix job has passed; check the repository's [Actions runs](https://github.com/BurhanAbdullah/QPC/actions) for live status.

## 30-day execution plan

| Period | Main deliverable |
|---|---|
| Days 1–3 | Repository baseline, architecture, threat model, circuit representation and CPU simulator |
| Days 4–7 | Gate expansion, measurement semantics, numerical/property tests and reference comparisons |
| Days 8–11 | Hardware inspection, memory feasibility and safe resource preflight |
| Days 12–15 | Backend contract, capability registry and adaptive execution planning |
| Days 16–19 | Encryption hardening, secret/dependency checks, SBOM and security review |
| Days 20–23 | Reproducible benchmark suite, raw results and hardware metadata |
| Days 24–27 | Windows/Linux/macOS packaging and installation verification |
| Days 28–30 | Release-candidate validation, documentation and v0.1.0 acceptance review |

The detailed schedule is in [docs/30_DAY_PLAN.md](docs/30_DAY_PLAN.md). Work is tracked in [GitHub Issues](https://github.com/BurhanAbdullah/QPC/issues).

## Repository layout

```text
QPC/
├── .github/workflows/       # CI, build, release and CodeQL workflows
├── docs/
│   ├── INSTALLATION.md      # End-user install guide
│   ├── security/            # Threat model and data handling
│   ├── ARCHITECTURE.md
│   ├── 30_DAY_PLAN.md
│   └── RESEARCH_INTEGRITY.md
├── src/qpc/
│   ├── backends.py          # Backend contract and CPU reference backend
│   ├── circuit.py           # Circuit representation and validation
│   ├── cli.py               # qpc command-line interface
│   ├── resources.py         # Host inspection and memory estimates
│   ├── security/            # Local artifact encryption helper
│   └── simulation/          # CPU simulator and measurement sampler
├── examples/                # Portable example circuit JSON files
├── tests/
└── pyproject.toml
```

## Contributing

1. Open or review an issue before starting a substantial change.
2. Keep changes focused and include tests.
3. Preserve the distinction between classical simulation and physical QPU execution.
4. Include reproducibility metadata for numerical and performance results.
5. Never commit credentials, private datasets, generated secrets or unlicensed third-party code.
6. Do not weaken CI checks to make a change appear green.

## License

Apache-2.0. See [LICENSE](LICENSE).
