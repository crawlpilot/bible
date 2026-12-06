# HTTP — Quick Reference

**Coverage:** HTTP/1.1 (RFC 9110–9112), HTTP/2 (RFC 9113), HTTP/3 (RFC 9114). Examples use standard headers; framework-specific behavior is called out.

HTTP is a **stateless request/response protocol** with semantics layered on top of a message format. Most production incidents come from violating those semantics: retrying a non-idempotent request, caching a private response, or returning `200` with an error body.

---

## Message Anatomy

```http
POST /v1/orders HTTP/1.1
Host: api.example.com
Authorization: Bearer eyJ...
Content-Type: application/json
Idempotency-Key: 7d9f8c6b-...
Accept: application/json

{"sku":"ABC","qty":1}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /v1/orders/42
ETag: "order-42-v1"
Cache-Control: no-store

{"id":"42","status":"created"}
```

| Part | Meaning |
|---|---|
| Request line | Method, target, version |
| Status line | Version, code, reason |
| Headers | Metadata, case-insensitive names |
| Body | Optional payload; framing differs by version |

---

## File Index

| File | Contents |
|---|---|
| [01-methods-status.md](01-methods-status.md) | Methods, safety/idempotency, status codes, error mapping |
| [02-headers-caching.md](02-headers-caching.md) | Request/response headers, cache control, ETags, conditional requests, compression, CORS |
| [03-auth-security.md](03-auth-security.md) | Basic, Bearer/JWT, OAuth 2.1/OIDC, cookies, CSRF, TLS, HSTS, injection, SSRF |
| [04-performance-reliability.md](04-performance-reliability.md) | Keep-alive, HTTP/2/3, timeouts, retries, circuit breaking, streaming, observability |
| [05-api-design.md](05-api-design.md) | Resources, pagination, versioning, errors, idempotency keys, webhooks, OpenAPI |

---

## Version Comparison

| Property | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Transport | TCP | TCP | QUIC (UDP) |
| Multiplexing | No (pipelining broken) | Yes, streams | Yes, streams |
| Head-of-line blocking | Yes | TCP-level | Per-stream |
| Header compression | No | HPACK | QPACK |
| Server push | No | Yes (deprecated in practice) | Yes (limited) |
| Typical TLS | Optional | Required in browsers | Required |
| Best for | Legacy, simple clients | Most APIs today | Mobile, lossy networks |

**HTTP/2 multiplexing does not remove all head-of-line blocking.** A lost TCP packet stalls every stream on the connection. HTTP/3 moves reliability per stream over QUIC.

---

## Key Rules

1. **`GET`, `HEAD`, `OPTIONS`, `TRACE` are safe.** They must not change server state.
2. **`PUT` and `DELETE` are idempotent; `POST` is not.** Retrying a `POST` needs an idempotency key.
3. **`201 Created` includes `Location`.** `204 No Content` has no body.
4. **`4xx` is the client's fault; `5xx` is the server's.** Do not return `200` with `{"error": ...}`.
5. **`Cache-Control` beats `Expires`.** Use `no-store` for secrets, `private` for user data.
6. **`Vary` must list every header that changes the response.** Missing `Vary: Accept-Encoding` corrupts caches.
7. **`Authorization` is not cached and must not be logged.** Redact it in traces.
8. **Timeouts are mandatory on every hop.** A missing read timeout is an outage waiting for a slow dependency.
9. **Retries need jitter, a budget, and idempotency.** Retrying a `POST` without a key duplicates side effects.
10. **TLS everywhere; HSTS after verification.** Plaintext HTTP leaks credentials and enables injection.

---

## Status Code Cheat Sheet

| Code | Name | Use |
|---|---|---|
| `200` | OK | Successful `GET`/`PUT`/`PATCH` with body |
| `201` | Created | Resource created; include `Location` |
| `202` | Accepted | Async work queued |
| `204` | No Content | Success, no body (`DELETE`, `PUT`) |
| `206` | Partial Content | Range request |
| `301` | Moved Permanently | Permanent redirect; cacheable |
| `302` | Found | Temporary redirect; method may change |
| `304` | Not Modified | Conditional `GET` hit |
| `307` | Temporary Redirect | Preserve method and body |
| `308` | Permanent Redirect | Preserve method and body |
| `400` | Bad Request | Malformed syntax |
| `401` | Unauthorized | Missing/invalid authentication |
| `403` | Forbidden | Authenticated but not allowed |
| `404` | Not Found | Resource absent (or hidden) |
| `409` | Conflict | State conflict, duplicate, version mismatch |
| `412` | Precondition Failed | `If-Match` mismatch |
| `415` | Unsupported Media Type | Wrong `Content-Type` |
| `422` | Unprocessable Content | Semantically invalid |
| `429` | Too Many Requests | Rate limited; include `Retry-After` |
| `500` | Internal Server Error | Unhandled server error |
| `502` | Bad Gateway | Upstream invalid response |
| `503` | Service Unavailable | Overload/maintenance; `Retry-After` |
| `504` | Gateway Timeout | Upstream timeout |

---

## Related

- [API design](05-api-design.md) — REST semantics, versioning, errors
- [Rate limiter HLD](../../../HLD/designs/rate-limiter.md) — `429` and quota design
- [Notification platform HLD](../../../HLD/designs/notification-platform.md) — webhooks and retries
- [Development best practices](../../../Development/best-practices/README.md) — API and reliability standards
