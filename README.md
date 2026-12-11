# QPC — Quantum-Classical Computing for Every PC

QPC is a hardware-adaptive platform for quantum circuit simulation, quantum-inspired optimization, and verified hybrid workflows.

**Scientific boundary:** QPC does not turn classical transistors into physical qubits. It simulates quantum systems on classical hardware and may connect to external physical quantum processors.

## 30-day MVP
- CPU state-vector simulator and mathematical tests
- Hardware and memory feasibility inspection
- Backend interface and execution metadata
- AES-256-GCM local artifact encryption utility
- CI, threat model, dependency audit and reproducibility rules

CUDA, ROCm, Metal, distributed execution, density-matrix and tensor-network engines are staged behind capability checks and are not claimed complete.

## Install
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS:
source .venv/bin/activate
python -m pip install -e ".[dev,security]"
pytest
qpc doctor
```

Read SECURITY.md and docs/security/. Never commit credentials, keys, private circuits or local data. Encryption protects data at rest; it does not make software impossible to reverse engineer.

No quantum advantage claims without evidence. Every benchmark must record hardware, software, precision, seed and method.
