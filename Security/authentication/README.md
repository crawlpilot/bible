# Authentication

> How systems prove who a principal is, from password storage and second factors through OAuth/OIDC, JWTs, SSH, and enterprise identity protocols. Read the credential fundamentals first, then the token protocols.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [01-passwords-mfa-passkeys.md](01-passwords-mfa-passkeys.md) | Password hashing internals (bcrypt, Argon2id), GPU cracking economics, TOTP/HOTP one-time codes, and FIDO2/WebAuthn passkeys. | The credential layer is still the most attacked surface and a common security design prompt. |
| [03-oauth2-oidc.md](03-oauth2-oidc.md) | All OAuth 2.0 grant types, PKCE, the OpenID Connect identity layer, token types, and token storage patterns. | The default authorization framework for third-party access and user login in modern systems. |
| [04-jwt-tokens.md](04-jwt-tokens.md) | JWT structure, signing algorithm selection, `alg=none` and key-confusion vulnerabilities, refresh rotation, and JWK key management. | Most authentication interview answers involve JWTs, and most JWT bugs come from validation shortcuts. |
| [02-ssh-keys-and-protocol.md](02-ssh-keys-and-protocol.md) | SSH protocol layers (RFC 4251-4254), key types, authentication flows, ssh-agent, tunneling, SSH certificate authorities, and server hardening. | The access path for production infrastructure and a frequent "how does this actually work" deep dive. |
| [05-enterprise-auth-saml-ldap-kerberos.md](05-enterprise-auth-saml-ldap-kerberos.md) | SAML 2.0 SP- and IdP-initiated flows, LDAP and Active Directory, Kerberos, protocol attacks, and migration paths. | B2B SaaS and enterprise environments still run on these protocols, and migration is a principal-level decision. |

## Reading Order

1. [01-passwords-mfa-passkeys.md](01-passwords-mfa-passkeys.md) — start with the credential every other flow ultimately protects.
2. [03-oauth2-oidc.md](03-oauth2-oidc.md) — learn delegated authorization and the identity layer on top.
3. [04-jwt-tokens.md](04-jwt-tokens.md) — go deep on the token format OAuth and OIDC rely on.
4. [02-ssh-keys-and-protocol.md](02-ssh-keys-and-protocol.md) — apply the same public-key ideas to infrastructure access.
5. [05-enterprise-auth-saml-ldap-kerberos.md](05-enterprise-auth-saml-ldap-kerberos.md) — finish with the enterprise protocols you will migrate from.

## How to Use This Section

- For each protocol, draw the actors and the exact token or assertion that crosses each trust boundary.
- Memorize the attack per mechanism (credential stuffing, PKCE downgrade, `alg=none`, SSRF on SAML metadata) and the control that stops it.
- Design one login flow end to end: browser, identity provider, callback, session, refresh, logout, and revocation.
- In an interview, state the threat model before choosing a mechanism; "use JWT" without a threat model is a red flag.
- Produce a one-page authentication decision record for a product: user type, identity provider, session model, MFA policy, and recovery path.

## Gap List

- No session-management file covering cookie flags, server-side sessions, revocation lists, and idle versus absolute timeouts.
- No account-recovery and step-up-authentication design, which are common real-world failure points.
- No non-human identity file covering workload identity, service accounts, and agent or API-client authentication at scale.
- No OAuth deployment checklist for redirect URI validation, consent, and token leakage in logs and browsers.
