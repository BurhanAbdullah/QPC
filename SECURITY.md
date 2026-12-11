# Security Policy

Report suspected vulnerabilities privately through GitHub Security Advisories once enabled. Do not publish exploit details or secrets in public issues.

Controls: TLS for network traffic; AES-256-GCM for authenticated local artifact encryption; OS key stores for keys; pinned dependencies; SBOM and vulnerability scans; signed releases and hashes; no secrets in source, logs or CI artifacts.

No software can be guaranteed reverse-engineering-proof on a machine controlled by its recipient. QPC targets tamper evidence, secure defaults and reproducible builds, not impossible inspection.
