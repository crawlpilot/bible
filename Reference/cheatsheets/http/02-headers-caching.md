# HTTP — Headers, Caching, and Content Negotiation

---

## Header Categories

| Category | Examples | Notes |
|---|---|---|
| Representation | `Content-Type`, `Content-Length`, `Content-Encoding`, `Content-Language` | Describe the body |
| Negotiation | `Accept`, `Accept-Encoding`, `Accept-Language` | Client preferences |
| Conditional | `If-None-Match`, `If-Match`, `If-Modified-Since` | Optimistic concurrency and cache validation |
| Caching | `Cache-Control`, `Expires`, `Age`, `Vary`, `ETag` | Freshness and reuse |
| Authentication | `Authorization`, `WWW-Authenticate`, `Proxy-Authenticate` | Credentials |
| Cookies | `Cookie`, `Set-Cookie` | State |
| CORS | `Origin`, `Access-Control-Allow-*` | Browser cross-origin policy |
| Security | `Strict-Transport-Security`, `Content-Security-Policy` | Browser hardening |
| Routing | `Host`, `Forwarded`, `X-Forwarded-*` | Proxies and load balancers |
| Tracing | `traceparent`, `tracestate`, `X-Request-ID` | Observability |

Header names are case-insensitive; values are not. `Content-Type: application/json; charset=utf-8` — the media type is case-insensitive, the parameter value may not be.

---

## Content Negotiation

```http
GET /v1/orders/42
Accept: application/json
Accept-Encoding: gzip, br, zstd
Accept-Language: en-US,en;q=0.9,fr;q=0.8
```

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Content-Encoding: br
Content-Language: en
Vary: Accept, Accept-Encoding, Accept-Language
```

| Header | Meaning |
|---|---|
| `Accept` | Media types the client accepts; `q` values weight preferences |
| `Accept-Encoding` | Compression algorithms |
| `Accept-Language` | Language preferences |
| `Content-Type` | Actual media type of the body |
| `Content-Encoding` | Encoding applied to the body (`gzip`, `br`, `zstd`) |
| `Content-Length` | Body length in bytes (not characters) |
| `Transfer-Encoding: chunked` | Streaming body; no `Content-Length` |
| `Vary` | Request headers that affect the response |

**`Vary` is not optional when the response depends on a header.** A cache that ignores `Vary: Accept-Encoding` can serve a gzip body to a client that asked for identity, or an English body to a French client.

**`q=0` means "not acceptable."** `Accept: application/json;q=0` should yield `406 Not Acceptable` if no other representation is available.

---

## Caching

### Cache-Control directives

| Directive | Meaning | Use |
|---|---|---|
| `max-age=300` | Fresh for 300s (shared and private) | Static assets, public data |
| `s-maxage=600` | Fresh for shared caches 600s | CDN override |
| `no-cache` | Must revalidate before reuse | Dynamic but cacheable |
| `no-store` | Do not store at all | Secrets, personal data |
| `private` | Only browser cache, not CDN | User-specific responses |
| `public` | Shared caches may store | Explicitly public |
| `must-revalidate` | Do not serve stale after expiry | Correctness-sensitive |
| `proxy-revalidate` | Same for shared caches | CDN |
| `immutable` | Never revalidate while fresh | Hashed static assets |
| `stale-while-revalidate=60` | Serve stale while refreshing | Availability/latency |
| `stale-if-error=86400` | Serve stale on origin error | Resilience |

```http
# Hashed static asset: cache forever
Cache-Control: public, max-age=31536000, immutable

# User profile: private, short freshness
Cache-Control: private, max-age=60, must-revalidate

# Payment response: never store
Cache-Control: no-store
```

**`no-cache` does not mean "do not cache."** It means "revalidate before use." `no-store` means "do not store." Mixing them up leaks data or destroys performance.

### Validators

```http
HTTP/1.1 200 OK
ETag: "order-42-v3"
Last-Modified: Tue, 01 Dec 2026 10:00:00 GMT
Cache-Control: private, max-age=0, must-revalidate
```

```http
GET /v1/orders/42
If-None-Match: "order-42-v3"
```

```http
HTTP/1.1 304 Not Modified
ETag: "order-42-v3"
```

| Validator | Strength | Notes |
|---|---|---|
| `ETag` | Strong or weak (`W/"..."`) | Exact representation; best for APIs |
| `Last-Modified` | 1-second granularity | Weaker; clock skew |
| `If-None-Match` | Cache validation | `304` on match |
| `If-Match` | Optimistic concurrency | `412` on mismatch |
| `If-Modified-Since` | Date-based validation | Fallback |
| `If-Unmodified-Since` | Date-based precondition | Rare |
| `If-Range` | Range + validator | Resume downloads safely |

**Strong ETag** means byte-for-byte identical. **Weak ETag** (`W/"..."`) means semantically equivalent. Use strong ETags for `If-Match` writes; weak ETags are not suitable for byte-range requests.

### Cache key and Vary

```text
cache key = scheme + host + path + query + Vary headers
```

```http
Vary: Accept-Encoding, Accept-Language
```

**Never `Vary: *`** unless the response is uncacheable; it makes the response effectively uncacheable and wastes cache space.

**Query strings matter.** `GET /products?page=1` and `?page=2` are different cache entries. Normalize parameter order and strip tracking parameters at the CDN.

### CDN behavior

| Situation | Behavior |
|---|---|
| `Cache-Control: public, s-maxage=600` | CDN caches 10 min |
| `Cache-Control: private` | CDN does not cache |
| `Set-Cookie` in response | Many CDNs refuse to cache |
| `Authorization` request | Shared caches generally do not cache unless explicitly allowed |
| `Vary: Accept-Encoding` | Separate variants per encoding |
| Purge | Invalidate by URL, tag, or surrogate key |

**Do not cache authenticated responses at the CDN** unless the cache key includes the user and the data is safe to share. A misconfigured CDN is a cross-user data leak.

---

## Conditional Requests and Ranges

```http
GET /videos/movie.mp4
Range: bytes=0-1048575
```

```http
HTTP/1.1 206 Partial Content
Content-Range: bytes 0-1048575/104857600
Content-Length: 1048576
Accept-Ranges: bytes
```

```http
GET /videos/movie.mp4
Range: bytes=999999999-
```

```http
HTTP/1.1 416 Range Not Satisfiable
Content-Range: bytes */104857600
```

| Header | Meaning |
|---|---|
| `Range` | Request a byte range |
| `Content-Range` | Range returned or total size on `416` |
| `Accept-Ranges: bytes` | Server supports ranges |
| `If-Range` | Only send range if validator matches |

**Range requests enable resumable downloads and video seeking.** They also create a DoS vector: many small ranges can amplify load. Rate-limit and cap concurrent ranges per client.

---

## Compression

```http
Accept-Encoding: gzip, br, zstd
Content-Encoding: br
```

| Algorithm | Ratio | CPU | Use |
|---|---|---|---|
| `gzip` | Good | Medium | Universal fallback |
| `br` (Brotli) | Better | Higher | Static assets, text |
| `zstd` | Good–better | Low–medium | APIs, large payloads |
| `identity` | None | None | Already compressed data |

**Do not compress:**

- Images (JPEG, PNG, WebP), video, audio, zip archives.
- Tiny responses (< 1 KB); overhead exceeds savings.
- Responses containing secrets alongside attacker-controlled input (BREACH).

**Compression + TLS:** compression is applied before encryption, so the ciphertext length leaks information about the plaintext. BREACH exploits this with reflected secrets. Disable compression on responses that mix secrets and user input, or use per-request masking.

---

## CORS

CORS is a **browser-enforced** policy, not a server security boundary. It prevents a page from reading cross-origin responses unless the server allows it. It does not stop direct HTTP clients.

```http
Origin: https://app.example.com
```

```http
Access-Control-Allow-Origin: https://app.example.com
Access-Control-Allow-Methods: GET, POST, PUT, DELETE
Access-Control-Allow-Headers: Authorization, Content-Type, Idempotency-Key
Access-Control-Allow-Credentials: true
Access-Control-Max-Age: 600
Vary: Origin
```

| Header | Meaning |
|---|---|
| `Access-Control-Allow-Origin` | Exact origin or `*` |
| `Access-Control-Allow-Methods` | Allowed methods for preflight |
| `Access-Control-Allow-Headers` | Allowed request headers |
| `Access-Control-Allow-Credentials` | Cookies/authorization allowed |
| `Access-Control-Expose-Headers` | Headers readable by JS |
| `Access-Control-Max-Age` | Preflight cache seconds |

**`Access-Control-Allow-Origin: *` cannot be combined with credentials.** Browsers reject it. Reflect the exact origin after validating an allowlist.

**`Vary: Origin` is required** when the response depends on `Origin`; otherwise a cache can serve one origin's CORS headers to another.

**Preflight** is sent for non-simple requests (custom headers, `PUT`/`DELETE`, JSON `Content-Type`). It is an `OPTIONS` request; cache it with `Access-Control-Max-Age` to reduce round trips.

---

## Cookies

```http
Set-Cookie: session=abc123; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=3600
```

| Attribute | Meaning |
|---|---|
| `Secure` | Sent only over HTTPS |
| `HttpOnly` | Not readable by JavaScript |
| `SameSite=Strict` | Not sent on cross-site requests |
| `SameSite=Lax` | Sent on top-level GET navigations |
| `SameSite=None` | Sent cross-site; requires `Secure` |
| `Domain` | Scope to domain and subdomains |
| `Path` | Scope to path |
| `Max-Age` | Lifetime in seconds |
| `Expires` | Absolute expiry |
| `Partitioned` | CHIPS; partitioned by top-level site |

**Session cookies:** `Secure; HttpOnly; SameSite=Lax` is the baseline. Use `SameSite=Strict` for high-risk actions; `None` only when cross-site embedding is required.

**Cookie size limit:** ~4 KB per cookie, ~50 cookies per domain. Do not store JWTs or large objects in cookies; store an opaque session ID.

---

## Security Headers

```http
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-...'; object-src 'none'; base-uri 'self'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Resource-Policy: same-origin
```

| Header | Protects against |
|---|---|
| `Strict-Transport-Security` | SSL stripping, downgrade |
| `Content-Security-Policy` | XSS, injection, data exfiltration |
| `X-Content-Type-Options: nosniff` | MIME confusion |
| `Referrer-Policy` | Leaking URLs/tokens in `Referer` |
| `Permissions-Policy` | Feature abuse |
| `COOP` / `COEP` / `CORP` | Cross-origin isolation, Spectre |

**HSTS preload is a one-way door.** Once submitted, browsers refuse HTTP for your domain. Verify all subdomains support HTTPS first.

---

## Proxy and Tracing Headers

```http
X-Forwarded-For: 203.0.113.7, 10.0.0.5
X-Forwarded-Proto: https
X-Forwarded-Host: api.example.com
Forwarded: for=203.0.113.7;proto=https;host=api.example.com
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

| Header | Use | Trust rule |
|---|---|---|
| `X-Forwarded-For` | Client IP chain | Trust only from known proxies; take the rightmost untrusted hop |
| `X-Forwarded-Proto` | Original scheme | Trust only from your edge |
| `Forwarded` | Standardized equivalent | Same |
| `traceparent` | W3C Trace Context | Propagate; do not trust for auth |
| `X-Request-ID` | Correlation | Generate if absent; log it |

**Never trust `X-Forwarded-For` from the public internet.** An attacker can spoof it to bypass IP allowlists or poison rate limiting. Parse from the trusted edge and overwrite downstream.

---

## Header Injection

Headers are line-based. A value containing `\r\n` can inject a new header or split the response.

```text
Location: /redirect?url=%0d%0aSet-Cookie:%20admin=true
```

**Defenses:**

- Reject or encode CR/LF in header values.
- Validate redirect targets against an allowlist.
- Use framework APIs that encode headers, not string concatenation.
- Do not reflect raw user input into `Location`, `Set-Cookie`, or `Content-Disposition`.

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| `no-cache` used for secrets | Data still stored | `no-store` |
| Missing `Vary` | Wrong variant served | List all varying headers |
| `Vary: *` | Cache useless | Specific headers only |
| `Access-Control-Allow-Origin: *` with credentials | Browser rejects | Exact origin |
| `Set-Cookie` without `Secure`/`HttpOnly` | XSS/session theft | Add attributes |
| HSTS before HTTPS ready | Site unreachable | Verify first |
| Trusting `X-Forwarded-For` | IP spoofing | Trusted proxy chain |
| Compressing secrets + input | BREACH | Disable/mask |
| Cache authenticated response publicly | Data leak | `private`/`no-store` |
| No `Content-Type` charset | Mojibake | `charset=utf-8` |

---

## Related

- [Methods and status](01-methods-status.md)
- [Auth and security](03-auth-security.md)
- [Performance and reliability](04-performance-reliability.md)
- [API design](05-api-design.md)
