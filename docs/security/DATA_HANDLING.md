# Data Handling

Telemetry is off by default. Do not upload circuits, datasets or traces without explicit consent. Credentials belong in OS credential stores or secret managers, never source files.

The optional crypto helper uses AES-256-GCM with a fresh 96-bit nonce. The caller must provide and protect a 32-byte key. This helper is not a complete key-management system. Production key storage, rotation, backup and recovery require platform-specific integration and review.

Logs must redact tokens, keys, personal data and circuit payloads. Authentication failure must stop decryption.
