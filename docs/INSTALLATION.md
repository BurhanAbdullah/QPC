# Installing QPC

QPC requires Python 3.11 or newer. It currently provides a classical CPU state-vector simulator; a GPU or physical quantum processor is not required for the implemented features.

## Download a release

1. Open the [QPC Releases page](https://github.com/BurhanAbdullah/QPC/releases).
2. Download the wheel file (`.whl`) matching the published release.
3. Optionally download `SHA256SUMS.txt` and verify the wheel before installing.
4. Install it in a virtual environment.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install .\qpc-0.1.0-py3-none-any.whl
qpc --version
qpc doctor
```

### Linux / macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install ./qpc-0.1.0-py3-none-any.whl
qpc --version
qpc doctor
```

The exact wheel filename includes the published version. Use the downloaded filename rather than assuming it is always `0.1.0`.

## Install the current source tree

```bash
git clone https://github.com/BurhanAbdullah/QPC.git
cd QPC
python -m pip install .
```

For development and tests:

```bash
python -m pip install -e ".[dev,security,hardware]"
python -m pytest -q
ruff check .
```

## First simulation

```bash
qpc example bell --output bell.json
qpc validate bell.json
qpc run bell.json --shots 10000 --seed 2026 --output bell-results.json
```

The included example prepares a two-qubit Bell state. The output JSON records sampled counts, probabilities, circuit fingerprint, backend and seed. This is a classical simulation, not execution on a physical quantum processor.

## Command reference

- `qpc --version`: print the installed version.
- `qpc doctor`: inspect the host operating system and CPU.
- `qpc estimate --qubits N`: estimate state-vector memory for N qubits.
- `qpc example bell --output FILE.json`: create a Bell-state circuit file.
- `qpc validate FILE.json`: validate a schema-version-1 circuit file.
- `qpc run FILE.json --shots N --seed S`: simulate and sample a circuit.
- `qpc run FILE.json --output result.json`: write a machine-readable result file.

## Release availability

A release is downloadable only after a version tag has passed the release workflow. The workflow checks that the tag matches the version in `pyproject.toml`, builds a wheel and source archive, validates package metadata, generates SHA-256 checksums and attaches the files to a GitHub Release. Until a first release exists, install from the repository source as shown above.
