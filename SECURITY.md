# Security Policy

## Reporting a problem

Report suspected vulnerabilities privately through GitHub Security Advisories. Open the repository's Security tab and choose "Report a vulnerability". Please do not post exploit details or secrets in public issues.

## Supported versions

Only the latest release gets security fixes.

## What QPC does

- Runs locally. The program makes no network calls and sends no telemetry.
- Checks every circuit file for exact structure, type, range and size before it simulates anything.
- Checks memory before it allocates, so a large circuit stops with a clear message.
- Encrypts files with AES-256-GCM. Passphrase files use Argon2id, and the file header is authenticated. Limits on the header settings stop a crafted file from forcing a huge computation.
- Writes output through a private temporary file, so a failed run never leaves a partial file. It refuses to overwrite files unless you ask.
- Checks a SHA-256 checksum in its installers and refuses plain HTTP download sources.
- Ships releases with checksums, an SBOM and GitHub build attestations. CI audits dependencies and runs CodeQL.

## What QPC does not do

- It does not manage keys. Store passphrases and keys in a password manager or an OS credential store, never in source code.
- It does not hide plaintext while the program uses it. A person with full control of your machine can read memory.
- It has not had an outside security audit.
- Checksums in the installers protect against corrupt or swapped downloads. They do not protect against a compromised release. For that, verify the build attestation with `gh attestation verify`.

No software can stay hidden on a machine its user controls. QPC aims for tamper evidence, safe defaults and reproducible builds.

See [the threat model](docs/security/THREAT_MODEL.md) and [the data handling policy](docs/security/DATA_HANDLING.md).
