# Cryptography

> The primitives and public-key infrastructure behind every secure protocol in this repository. Read the primitive file first so the TLS and certificate file has something to build on.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [01-symmetric-asymmetric-encryption.md](01-symmetric-asymmetric-encryption.md) | Stream versus block ciphers, AES internals and modes (ECB, CBC, CTR, GCM), ChaCha20, RSA/ECDSA, hashing, and MACs. | Explains why a chosen mode is safe or broken, which is the level of detail security interviews probe. |
| [02-pki-tls-certificates.md](02-pki-tls-certificates.md) | X.509 certificate anatomy, PKI hierarchy, the TLS 1.3 handshake, forward secrecy, revocation, and mutual TLS. | TLS and certificates are the default transport security layer and a frequent source of production outages. |

## Reading Order

1. [01-symmetric-asymmetric-encryption.md](01-symmetric-asymmetric-encryption.md) — learn the primitives and the failure modes of each mode.
2. [02-pki-tls-certificates.md](02-pki-tls-certificates.md) — see how those primitives compose into certificates and a handshake.

## How to Use This Section

- For every primitive, be able to name the security property it provides (confidentiality, integrity, authenticity) and what it does not provide.
- Memorize the broken choices: ECB, static IVs, nonce reuse in GCM, RSA PKCS#1 v1.5 padding, and SHA-1 signatures.
- Walk the TLS 1.3 handshake on a whiteboard, then explain what changes with mutual TLS and certificate pinning.
- Trace one production certificate from issuance through deployment, rotation, revocation, and expiry alerting.
- Produce a short cryptographic design review: data at rest, data in transit, key custody, rotation, and algorithm agility.

## Gap List

- No key-management operations file covering HSM/KMS custody, envelope encryption, rotation ceremonies, and key destruction.
- No post-quantum cryptography note, despite algorithm migration being an active long-horizon decision.
- No treatment of password-based key derivation and secret sharing beyond their mention in the authentication section.
- No worked incident analysis of a certificate expiry or a TLS misconfiguration outage.
