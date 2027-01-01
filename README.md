# QPC: Quantum-Classical Computing Platform

**A hardware-adaptive research and engineering platform for quantum-circuit simulation and quantum-inspired computing on ordinary computers.**

QPC is being developed as a universal *software platform* across CPU-based PCs first, with a capability-driven path toward GPU, distributed and external quantum-processing backends. The first milestone is a trustworthy, resource-aware CPU simulator with reproducible numerical behaviour and security-conscious engineering.

> **Scientific boundary:** QPC does not convert classical transistors into physical qubits. A circuit simulated on a CPU or GPU is a classical numerical simulation of a quantum state. Execution on a physical quantum processor will be identified separately and will require an explicitly integrated provider or device.

## What works today

QPC 0.2.0 is a CPU state-vector simulator you can install and use on Windows, macOS and Linux.

- Nine gates: X, Y, Z, H, S, T, CX, CZ and SWAP. Tests check each gate against an independent dense-matrix reference.
- A fast vectorized simulator. A 16-qubit circuit with 16 Hadamard gates runs in about 7 ms.
- Measurement sampling with an explicit seed, so results repeat exactly.
- A command-line program: `qpc run`, `example`, `estimate`, `doctor`, `encrypt` and `decrypt`.
- A memory check before allocation. A circuit that needs too much memory stops with a clear message.
- Strict circuit file loading with size limits and exact field checks.
- File encryption with AES-256-GCM and a passphrase key from Argon2id.
- Installers for each system, standalone programs, a project website with a live browser demo, and a release pipeline with checksums, an SBOM and build attestations.

Planned and not yet built: a backend interface and execution planner, GPU backends, stabilizer and tensor-network methods, density matrices and noise, adapters for real quantum processors, a benchmark suite and OS key-store integration. These are roadmap items. QPC makes no claim about quantum advantage, cross-device speed or security certification without measured evidence.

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
     Backend interface (planned)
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

## Install

The easiest route is the installer for your system. Each one needs Python 3.11 or newer, asks for no administrator rights, checks a SHA-256 checksum before it installs and keeps your old version if an update fails.

Windows (PowerShell):

```powershell
irm https://burhanabdullah.github.io/QPC/install.ps1 | iex
```

macOS and Linux:

```bash
curl -fsSL https://burhanabdullah.github.io/QPC/install.sh | sh
```

Check the result with `qpc doctor`. To remove QPC, run the installer again with `--uninstall` (Windows: `-Uninstall`). You can read both scripts in [scripts/](scripts/) before you run them.

No Python on the machine? Each release also ships single-file programs named `qpc-windows-x64.exe`, `qpc-macos-arm64`, `qpc-macos-x64` and `qpc-linux-x64`. Download one from the [releases page](https://github.com/BurhanAbdullah/QPC/releases), run `chmod +x` on it for macOS and Linux, and start it from a terminal. Releases list a `SHA256SUMS` file and carry a GitHub build attestation. Verify a download with `gh attestation verify FILE --repo BurhanAbdullah/QPC`.

To work on QPC itself:

```bash
git clone https://github.com/BurhanAbdullah/QPC
cd QPC
python3 -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
```

## Use it

```bash
qpc doctor                              # host details and the largest circuit that fits
qpc estimate --qubits 26                # memory needed for a qubit count
qpc example ghz --qubits 4 > ghz.json   # write an example circuit
qpc run ghz.json --shots 1000 --seed 7  # simulate and sample
```

`qpc run` prints JSON with the most likely states, the measurement counts, the seed and the run settings. Exit code 0 means success, 1 means a runtime failure and 2 means invalid input.

A circuit file looks like this. Qubit 0 is the leftmost bit of every printed bitstring.

```json
{
  "n_qubits": 2,
  "operations": [
    {"gate": "h", "qubits": [0]},
    {"gate": "cx", "qubits": [0, 1]}
  ]
}
```

From Python:

```python
from qpc.circuit import Circuit
from qpc.simulation.statevector import simulate, state_probabilities, sample_counts

bell = Circuit(2).h(0).cx(0, 1)  # (|00> + |11>) / sqrt(2)
state = simulate(bell)
print(state_probabilities(state))  # [0.5 0.  0.  0.5]
print(sample_counts(state, shots=1000, seed=7))
```

Encrypt a file with a passphrase. QPC reads the passphrase from a terminal prompt, from `--passphrase-file` or from the `QPC_PASSPHRASE` variable.

```bash
qpc encrypt circuit.json circuit.json.qpc
qpc decrypt circuit.json.qpc restored.json
```

## Website

The project site lives in [site/](site/). It is one static page with no third-party requests, a strict Content-Security-Policy and a live simulator that runs in the browser. The Website workflow publishes it to GitHub Pages on every change to `main`. To publish it, set the repository's Pages source to "GitHub Actions" once under Settings. To preview it on your machine, run `python -m http.server --directory site` and open the address it prints.

## Security and privacy

Security is a design requirement, but this project is not security-certified and has had no outside audit.

- **Local only.** QPC makes no network calls and sends no telemetry. The installers are the only code that downloads anything, and only when you run them.
- **Input limits.** Circuit files must match a fixed shape and stay under 16 MiB, 62 qubits and one million operations. Anything else gets rejected with a message that names the problem.
- **Encryption.** Passphrase files use Argon2id (3 passes, 64 MiB, 4 lanes) and AES-256-GCM with a fresh random nonce. The header is authenticated, and limits on the header's settings stop a crafted file from forcing a huge computation. A wrong passphrase or any change to the file makes decryption fail. QPC writes output through a private temporary file and moves it into place, so a failed run never leaves a partial file. It refuses to overwrite files unless you pass `--force`.
- **Key management.** QPC does not store keys or passphrases. Keep them in a password manager. The raw-key API (`QPC1` format) exists for programs that manage their own keys.
- **Supply chain.** CI audits dependencies, CodeQL scans the code, Dependabot proposes updates, and releases ship an SBOM, checksums and build attestations. Pin the GitHub Actions to commit SHAs before you rely on the release pipeline for high-stakes work.
- **Reverse engineering.** No software can stay hidden on a machine its user controls. QPC aims to protect data, make tampering visible and reduce the attack surface.

See [SECURITY.md](SECURITY.md), [the threat model](docs/security/THREAT_MODEL.md) and the [data handling policy](docs/security/DATA_HANDLING.md).

## Testing and research integrity

Every correctness or performance claim must be reproducible. Record the circuit, seed, backend, precision, hardware, operating system, dependency versions, run configuration and measurement method. Compare optimized backends with the CPU reference where feasible. Report failed and inconclusive experiments, not only favourable results.

CI runs the tests on Windows, Linux and macOS with Python 3.11, 3.12 and 3.13, then builds the packages, runs both installers and tests the standalone program on each system. A workflow file is not proof that every job passed, so check the [Actions runs](https://github.com/BurhanAbdullah/QPC/actions) for live status.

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
├── .github/workflows/       # CI, release, website and CodeQL
├── docs/
│   ├── security/            # Threat model and data handling
│   ├── ARCHITECTURE.md
│   ├── 30_DAY_PLAN.md
│   └── RESEARCH_INTEGRITY.md
├── packaging/               # Builds the standalone program (PyInstaller)
├── scripts/                 # install.sh (Linux, macOS) and install.ps1 (Windows)
├── site/                    # Project website and browser demo
├── src/qpc/
│   ├── circuit.py           # Circuit model, validation and safe loading
│   ├── cli.py               # qpc command-line program
│   ├── resources.py         # Host inspection and memory estimates
│   ├── security/            # Passphrase and key file encryption
│   └── simulation/          # CPU state-vector simulator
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
