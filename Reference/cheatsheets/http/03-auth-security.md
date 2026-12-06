# HTTP — Authentication, Authorization, and Security

**Authentication** answers "who are you?" **Authorization** answers "what may you do?" Confusing them produces `401`/`403` bugs and, worse, access-control holes.

---

## Authentication Schemes

| Scheme | Header | Best for | Main risk |
|---|---|---|---|
| **Basic** | `Authorization: Basic base64(user:pass)` | Internal tools, legacy | Credentials on every request; must use TLS |
| **API key** | `Authorization: ApiKey ...` or `X-API-Key` | Server-to-server | Long-lived; leaks in logs/URLs |
| **Bearer JWT** | `Authorization: Bearer <jwt>` | Stateless APIs, SSO | Revocation, algorithm confusion |
| **Opaque token** | `Authorization: Bearer <random>` | Sessions, revocable APIs | Introspection cost |
| **mTLS** | TLS client certificate | Service mesh, B2B | Certificate lifecycle |
| **Signed requests** | `Authorization: AWS4-HMAC-SHA256 ...` | Cloud APIs | Clock skew, replay |

### Basic auth

```http
Authorization: Basic YWxpY2U6czNjcjN0
```

Base64 is encoding, not encryption. Basic auth is only acceptable over TLS, and ideally only for internal tools or as a stepping stone to OAuth. It sends the password on every request; there is no session.

### API keys

```http
X-API-Key: sk_live_...
```

| Rule | Why |
|---|---|
| Send in a header, not a URL | URLs leak via logs, Referer, caches |
| Scope keys per service/environment | Limits blast radius |
| Store only a hash server-side | Database leak does not expose keys |
| Support rotation with overlap | Zero-downtime rotation |
| Rate-limit per key | Abuse containment |
| Never commit to Git | Secret scanning |

API keys identify a client, not a user. Do not use them as a substitute for user authorization.

---

## JWT (JSON Web Token)

```text
header.payload.signature
eyJhbGciOiJSUzI1NiIsImtpZCI6IjIwMjYtMTIifQ.eyJzdWIiOiJ1c2VyLTQyIiwiYXVkIjoiYXBpIiwiaXNzIjoiaHR0cHM6Ly9hdXRoLmV4YW1wbGUuY29tIiwiZXhwIjoxNzk2NTQwMDAwLCJzY29wZSI6Im9yZGVyczpyZWFkIn0.signature
```

```json
{
  "alg": "RS256",
  "typ": "JWT",
  "kid": "2026-12"
}
```

```json
{
  "sub": "user-42",
  "iss": "https://auth.example.com",
  "aud": "api",
  "exp": 1796540000,
  "iat": 1796536400,
  "nbf": 1796536400,
  "scope": "orders:read orders:write",
  "tenant_id": "acme"
}
```

### Validation checklist

```text
1. Verify the signature with the key selected by kid.
2. Reject alg=none and unexpected algorithms (allowlist RS256/ES256).
3. Check iss equals the expected issuer.
4. Check aud contains this service.
5. Check exp/nbf with small clock skew (30–60s).
6. Check the token type (access vs ID token).
7. Enforce scopes/roles for the specific operation.
8. Do not trust custom claims without signature verification.
```

| Mistake | Consequence |
|---|---|
| Accepting `alg: none` | Forged tokens |
| Using the token's `alg` to choose the verifier | Algorithm confusion |
| Not checking `aud` | Token for another service accepted |
| Not checking `iss` | Token from another issuer accepted |
| Long-lived access tokens | Stolen token valid for hours/days |
| Storing JWT in `localStorage` | XSS exfiltration |
| Putting secrets in claims | Claims are readable (base64, not encrypted) |

**JWT is signed, not encrypted.** Anyone can read the payload. Use JWE if confidentiality is required, or keep sensitive data server-side.

### Access vs refresh tokens

| Token | Lifetime | Storage | Use |
|---|---|---|---|
| Access | 5–15 min | Memory or `HttpOnly` cookie | API calls |
| Refresh | Days–weeks | `HttpOnly`, `Secure`, `SameSite` cookie | Obtain new access token |
| ID | Minutes | Memory | User identity (OIDC) |

**Refresh token rotation:** each refresh returns a new refresh token and invalidates the old one. Reuse detection revokes the family. This limits the damage from a stolen refresh token.

---

## OAuth 2.1 and OIDC

OAuth 2.1 consolidates best practices: **authorization code + PKCE** for user-facing apps, **client credentials** for service-to-service, **device code** for constrained devices. Implicit and password grants are removed.

```text
User → Client: authorize
Client → Auth Server: /authorize?response_type=code&client_id=...&code_challenge=...
Auth Server → User: login + consent
Auth Server → Client: authorization code
Client → Auth Server: /token with code + code_verifier
Auth Server → Client: access token (+ refresh token)
Client → Resource Server: Authorization: Bearer <access token>
```

| Flow | Use | PKCE |
|---|---|---|
| Authorization code | Web apps, mobile, SPA | Required |
| Client credentials | Service-to-service | N/A |
| Device code | TVs, CLI | N/A |
| Implicit | **Do not use** | — |
| Password | **Do not use** | — |

### OIDC

OIDC adds an **ID token** (a JWT) with user identity claims (`sub`, `email`, `name`) and a UserInfo endpoint. Use the ID token to identify the user; use the access token to call APIs.

### Scopes and audience

| Concept | Meaning |
|---|---|
| **Scope** | Permission string (`orders:read`) |
| **Audience** | Intended resource server (`api`) |
| **Resource indicator** | RFC 8707; binds token to a specific resource |
| **DPoP** | Proof-of-possession; stolen token is not enough |
| **mTLS** | Client certificate binding |

**Scopes are not a complete authorization model.** A token with `orders:read` can read every order unless the resource server enforces tenant/row-level authorization.

---

## Sessions and Cookies

```http
Set-Cookie: sid=opaque-random; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=3600
```

| Property | Recommendation |
|---|---|
| Session ID | 128+ bits of CSPRNG randomness |
| Storage | Server-side (Redis/DB), not in the cookie |
| Cookie flags | `Secure; HttpOnly; SameSite=Lax` |
| Rotation | On login, privilege change, and periodically |
| Fixation | Issue a new session ID on login |
| Logout | Delete server-side session, expire cookie |
| Idle timeout | 15–30 min for sensitive apps |
| Absolute timeout | 8–12 hours |

**Opaque sessions are easier to revoke than JWTs.** A server-side session store lets you invalidate immediately; a JWT remains valid until expiry unless you maintain a revocation list.

---

## CSRF

CSRF tricks a logged-in user's browser into sending an authenticated request to another site.

| Defense | How | Limitation |
|---|---|---|
| `SameSite=Lax/Strict` | Browser withholds cookie on cross-site requests | Older browsers; `None` needed for cross-site |
| CSRF token | Unpredictable token in body/header, validated server-side | Must be tied to session |
| Double-submit cookie | Token in cookie + header/body | Subdomain attackers can set cookies |
| `Origin`/`Referer` check | Validate against allowlist | Privacy tools strip `Referer` |
| Custom header requirement | `X-Requested-With` | CORS preflight blocks simple cross-origin |

**`SameSite=Lax` is the baseline, not a complete defense.** State-changing `GET` requests are still vulnerable; never mutate state on `GET`.

**CORS does not prevent CSRF.** CORS blocks reading the response, not sending the request. A cross-origin `POST` can still execute even if the attacker cannot read the result.

---

## TLS and Transport Security

```text
TLS 1.3 preferred; TLS 1.2 minimum.
Disable TLS 1.0/1.1, SSLv3, RC4, 3DES, renegotiation.
Use ECDSA or RSA-2048+ certificates.
Automate renewal (ACME/cert-manager).
```

```http
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
```

| Control | Purpose |
|---|---|
| HSTS | Force HTTPS after first visit |
| Certificate pinning | Resist compromised CAs (mobile) |
| mTLS | Mutual authentication |
| OCSP stapling | Revocation without client fetch |
| CT logs | Detect mis-issuance |

**Redirect HTTP to HTTPS at the edge, but do not rely on the redirect for security.** A user who types `http://` before HSTS is active is vulnerable to SSL stripping on the first request.

---

## Injection and Request Attacks

### SQL injection

```python
# Vulnerable
cursor.execute(f"SELECT * FROM users WHERE email = '{email}'")

# Safe: parameterized query
cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
```

**Parameterization is the fix, not escaping.** ORMs can still be vulnerable if you interpolate raw SQL.

### XSS

| Type | Where | Defense |
|---|---|---|
| Stored | Database → page | Output encoding, CSP |
| Reflected | URL → page | Output encoding, CSP |
| DOM | Client-side JS | Avoid `innerHTML`; use `textContent` |

**Context-aware encoding:** HTML body, attribute, JavaScript, CSS, and URL contexts need different encoders. CSP is defense-in-depth, not a substitute for encoding.

### SSRF

Server-side request forgery: the server fetches a URL controlled by the attacker.

```text
POST /fetch {"url":"http://169.254.169.254/latest/meta-data/iam/security-credentials/"}
```

**Defenses:**

- Allowlist schemes and domains.
- Resolve DNS and block private/link-local/metadata IPs.
- Disable redirects or re-validate each hop.
- Use a dedicated egress proxy with no cloud credentials.
- Require IMDSv2 on AWS; block `169.254.169.254`.

### Open redirect

```http
GET /login?next=https://evil.example.com
```

Validate `next` against an allowlist of paths/hosts, or use an opaque server-side mapping. Do not reflect arbitrary URLs into `Location`.

### Request smuggling

Conflicting `Content-Length` and `Transfer-Encoding` between front-end and back-end can desynchronize the connection.

- Reject requests with both headers.
- Normalize at the edge.
- Keep proxy and origin server versions patched.
- Prefer HTTP/2 end-to-end where possible.

### Deserialization

Never deserialize untrusted data with native object serializers (Java `ObjectInputStream`, Python `pickle`, PHP `unserialize`). Use JSON with schema validation and explicit types.

---

## Rate Limiting and Brute Force

| Target | Limit | Response |
|---|---|---|
| Login | 5–10 attempts per account/IP per 15 min | `429`, exponential delay, CAPTCHA |
| Password reset | 3 per hour per account | Generic response (no account enumeration) |
| OTP | 5 attempts per code | Invalidate code |
| API key | Per-key quota | `429` with `Retry-After` |
| Signup | Per IP/device | `429`, bot detection |

**Rate limit by multiple dimensions:** IP, account, API key, and tenant. IP-only limits fail behind NAT and are bypassed by botnets; account-only limits allow credential stuffing across many accounts.

**Do not reveal whether an account exists.** Login and reset responses should be identical for valid and invalid accounts.

---

## Logging and Redaction

| Never log | Why |
|---|---|
| `Authorization` header | Bearer token theft |
| Cookies / session IDs | Session hijack |
| Passwords, API keys | Credential leak |
| Full PII | Privacy/compliance |
| Query strings with tokens | URLs leak everywhere |

```text
Authorization: Bearer [REDACTED]
Cookie: sid=[REDACTED]
```

**Log the decision, not the secret:** `auth_result=denied reason=expired_token subject=user-42`. That is enough to debug without exposing credentials.

---

## Zero Trust Checklist

```text
1. Authenticate every request; do not trust the network location.
2. Authorize at the resource level (tenant, row, object).
3. Use short-lived credentials and rotate.
4. Encrypt in transit (TLS) and at rest.
5. Least privilege for services and humans.
6. Validate all input; encode all output.
7. Rate-limit and monitor abuse.
8. Log security events without secrets.
9. Segment networks; default-deny.
10. Assume breach: contain blast radius.
```

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| JWT in `localStorage` | XSS steals token | `HttpOnly` cookie or memory |
| `alg: none` accepted | Forged tokens | Algorithm allowlist |
| No `aud`/`iss` check | Cross-service token reuse | Validate both |
| Long-lived access token | Extended compromise | 5–15 min + refresh |
| API key in URL | Logs/Referer leak | Header |
| Session ID not rotated on login | Fixation | New ID |
| `SameSite=None` without need | CSRF exposure | `Lax`/`Strict` |
| Reflecting `next` URL | Open redirect | Allowlist |
| Trusting `X-Forwarded-For` | IP spoofing | Trusted proxy chain |
| Logging `Authorization` | Token leak | Redact |
| No rate limit on login | Credential stuffing | Multi-dimensional limits |
| CORS treated as auth | False security | Server-side authorization |

---

## Related

- [Headers and caching](02-headers-caching.md)
- [Methods and status](01-methods-status.md)
- [API design](05-api-design.md)
- [Guardrails and AI security](../../../AI/ai-engineering/04-guardrails-and-ai-security.md)
