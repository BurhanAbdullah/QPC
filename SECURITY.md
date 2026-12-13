# Security Policy

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub Security Advisories if private vulnerability reporting is enabled for this repository. Do not publish exploit details, personal data, credentials or keys in public issues. If private reporting is not enabled, contact the repository maintainer through the contact route listed on the GitHub profile and request a private disclosure channel.

## Implemented controls in this development version

- Optional local artifact encryption using AES-256-GCM through the `cryptography` package.
- Authenticated decryption: modified ciphertext is rejected.
- No telemetry or automatic upload of circuits and datasets.
- CI dependency audit and CodeQL workflow definitions.
- Circuit/resource validation and a default state-vector memory ceiling.

## Planned controls — not yet active or independently audited

- OS credential-store integration, key rotation and managed key recovery.
- Signed release attestations and provenance.
- SBOM publication and continuous secret scanning.
- Formal security review and external penetration testing.
- Hardened provider/network integrations and transport policy.

Do not treat this project as security-certified. The current encryption helper requires the caller to provide and securely manage a 32-byte key; it is not a key vault.

No software distributed to a machine controlled by its recipient can be guaranteed reverse-engineering-proof. QPC aims to protect sensitive data, reduce attack surface and make tampering detectable—not to promise impossible secrecy.
