# Changelog

## 0.2.0

Made QPC installable, usable and safer.

- Added the gates Y, Z, S, T, CZ and SWAP, and rewrote the simulator with vectorized operations. A 16-qubit circuit with 16 Hadamard gates dropped from about 190 ms to about 7 ms.
- Added measurement sampling with explicit seeds and a top-states helper.
- Added the `qpc run`, `example`, `encrypt` and `decrypt` commands, a `--version` flag and clean error messages with exit codes 0, 1 and 2.
- Added strict circuit file loading with size, schema and range limits.
- Added passphrase encryption (Argon2id with AES-256-GCM, format `QPC2`), atomic private output files and overwrite protection. Raw-key files (`QPC1`) still work.
- Made cryptography, Argon2 and psutil core dependencies, so every feature works after a plain install. The `security` and `hardware` extras remain as empty aliases.
- Added `install.sh` and `install.ps1`, standalone program builds for Windows, macOS and Linux, and a release workflow with checksums, an SBOM and build attestations.
- Added the project website with a live in-browser simulator.
- Replaced a stub LICENSE file with the full Apache-2.0 text and added a NOTICE file.
- Grew the test suite from a handful of tests to over 250, including checks of every gate against a dense-matrix reference, random circuits, hostile files and the website.

## 0.1.0

First starter milestone with a small circuit model, a CPU simulator for X, H and CX, a memory estimator and a basic encryption helper.
