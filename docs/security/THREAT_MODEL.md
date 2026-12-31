# Threat Model

Assets: source code, release files, circuits, datasets, passphrases and keys, results and build provenance.

Boundaries: the local machine, the QPC process, native libraries (NumPy, cryptography, Argon2), package registries, GitHub and the user's browser when they visit the website.

Threats and controls:

- Hostile circuit file. The loader enforces a size cap (16 MiB), an exact schema, type checks that reject booleans and floats as qubit numbers, and limits on qubits (62) and operations (one million). Deeply nested JSON gets rejected without a crash. Tests cover each case.
- Resource exhaustion. A memory estimate runs before any allocation and refuses circuits over the budget (1 GiB by default). Shot counts have an upper bound. Encrypted-file inputs are capped at 512 MiB.
- Hostile encrypted file. KDF settings read from a file get bounds checks before use. The header is authenticated, so edits to settings fail at decryption. Wrong passphrases and edited files raise one clear error.
- Partial or overwritten output. Output goes to a private temporary file and moves into place afterwards. QPC refuses to overwrite without `--force`, refuses identical source and destination (including through symlinks) and cleans up temporary files.
- Weak passphrases. New passphrases need at least 8 characters. Argon2id with 64 MiB and 3 passes slows guessing. Passphrases get Unicode normalization so the same text works on every system.
- Tampered download. Installers check a SHA-256 checksum, refuse plain HTTP (localhost excepted for testing) and keep the old install if an update fails. Releases carry build attestations for a stronger check.
- Malicious dependency. Version ranges bound each dependency. CI runs pip-audit, and Dependabot proposes updates. Releases include an SBOM.
- Compromised CI action. Workflows use least-privilege permissions and do not persist checkout credentials. Only the publish job can write releases. Actions use major-version tags today. Pinning them to commit SHAs is a recommended next step.
- Malicious page content. The website sets a strict Content-Security-Policy with no inline code, no third-party requests and no network access from scripts. The demo writes text only and never builds markup from input. Tests enforce these rules.
- Secret exposure. No secrets belong in source or logs. Passphrases never appear in command-line arguments (use a prompt, `--passphrase-file` or `QPC_PASSPHRASE`).

Residual risks:

- A person with full control of the machine can read memory and files in use.
- Encryption cannot protect plaintext while a program uses it.
- Python code and standalone programs can be inspected by their recipients.
- Passphrases in the `QPC_PASSPHRASE` variable can leak through process listings on shared systems. Prefer the prompt or a protected file there.
- Native libraries and GPU drivers (when added) are external trust dependencies.
- GitHub Pages cannot set HTTP security headers, so framing protection relies on browsers. No scanner proves software secure, and QPC has had no outside audit.
