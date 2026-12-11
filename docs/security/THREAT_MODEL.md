# Threat Model

Assets: source, artifacts, circuits, datasets, credentials, keys, results and build provenance.

Boundaries: local machine, QPC process, native/GPU libraries, external quantum providers, package registries, CI and GitHub.

Threats and controls:
- Secret exposure: secret scanning, no credentials in source or logs.
- Malicious dependencies: constraints, lockfile, pip-audit, SBOM.
- Artifact tampering: signed releases, hashes, provenance.
- Data theft at rest: AES-GCM and OS-managed key storage.
- Network interception: TLS certificate validation.
- Resource exhaustion: input limits, preflight estimates, timeouts.
- Backend compromise: optional isolation, least privilege and pinned versions.

Residual risks: privileged local attackers can inspect memory; recipients can reverse engineer binaries or inspect source; encryption cannot protect plaintext while in use; GPU drivers are external trust dependencies. No scanner proves software secure.
