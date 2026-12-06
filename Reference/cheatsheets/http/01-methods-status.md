# HTTP — Methods and Status Codes

---

## Methods

| Method | Safe | Idempotent | Cacheable | Request body | Typical use |
|---|---|---|---|---|---|
| `GET` | Yes | Yes | Yes | No (discouraged) | Read a resource |
| `HEAD` | Yes | Yes | Yes | No | Metadata only |
| `OPTIONS` | Yes | Yes | No | No | Capabilities, CORS preflight |
| `TRACE` | Yes | Yes | No | No | Diagnostic loopback (disable in prod) |
| `POST` | No | **No** | Only with explicit freshness | Yes | Create, action, search |
| `PUT` | No | Yes | No | Yes | Replace a resource |
| `PATCH` | No | **Not guaranteed** | No | Yes | Partial update |
| `DELETE` | No | Yes | No | Optional | Remove a resource |
| `CONNECT` | No | No | No | No | Tunnel (proxies) |

**Safe** = no intended state change. **Idempotent** = repeating the request has the same effect as one request. Safety implies idempotency, but not the reverse (`PUT`/`DELETE` are idempotent, not safe).

### PUT vs POST vs PATCH

```http
PUT /v1/users/42
Content-Type: application/json

{"name":"Ada","email":"ada@example.com"}
```

`PUT` replaces the entire resource at the target URI. If the client omits a field, it is removed (or reset to default). `PUT` is idempotent: sending it twice yields the same state.

```http
POST /v1/users
Content-Type: application/json

{"name":"Ada","email":"ada@example.com"}
```

`POST` creates a new resource under a collection. The server assigns the ID and returns `201 Created` with `Location`. Sending it twice creates two users unless an idempotency key is used.

```http
PATCH /v1/users/42
Content-Type: application/merge-patch+json

{"email":"new@example.com"}
```

`PATCH` is a partial update. It is **not idempotent by definition**; JSON Merge Patch is idempotent for simple assignments, JSON Patch (`application/json-patch+json`) may not be.

| Semantics | Method | Repeat behavior |
|---|---|---|
| Full replace | `PUT` | Same result |
| Partial update | `PATCH` | Depends on patch format |
| Create | `POST` | Duplicate unless idempotency key |
| Upsert | `PUT` to known ID | Same result |
| Action | `POST /orders/42/cancel` | May fail second time; design explicitly |

### POST for search

`GET /search?q=...` is cacheable and safe, but URLs have length limits and queries leak into logs. `POST /search` with a JSON body is common for complex queries. It is not idempotent by definition, but a read-only search is effectively safe; document it.

---

## Status Code Classes

| Class | Meaning | Client action |
|---|---|---|
| `1xx` | Informational | Continue; rare in app code |
| `2xx` | Success | Parse body if present |
| `3xx` | Redirection | Follow `Location` per method rules |
| `4xx` | Client error | Fix request; do not retry blindly |
| `5xx` | Server error | Retry with backoff if safe |

**Do not invent codes.** Use the standard code that matches the semantics; clients, proxies, and SDKs already understand them.

---

## 2xx Success

```http
GET /v1/orders/42 → 200 OK
```

```http
POST /v1/orders → 201 Created
Location: /v1/orders/42
```

```http
POST /v1/reports → 202 Accepted
Location: /v1/reports/123
Retry-After: 10
```

```http
DELETE /v1/orders/42 → 204 No Content
```

| Code | Body | When |
|---|---|---|
| `200` | Yes | Normal read/update |
| `201` | Optional | Creation; `Location` required |
| `202` | Optional | Async accepted; status URL recommended |
| `204` | No | Success with nothing to return |
| `206` | Yes | Range response |

**`200` with an error body is an anti-pattern.** It breaks monitoring, retries, and client error handling. Return the correct `4xx`/`5xx`.

---

## 3xx Redirection

| Code | Method preserved | Cacheable | Use |
|---|---|---|---|
| `301` | No (may become `GET`) | Yes | Permanent move |
| `302` | No (may become `GET`) | No | Temporary move (legacy) |
| `303` | No (always `GET`) | No | POST → GET after action |
| `307` | Yes | No | Temporary, preserve method/body |
| `308` | Yes | Yes | Permanent, preserve method/body |

**Use `307`/`308` when the method and body must survive.** A `302` after a `POST` can turn into a `GET` in some clients, silently dropping the body.

```http
POST /v1/orders → 303 See Other
Location: /v1/orders/42
```

`303` is the correct "look at the result" redirect after a write.

---

## 4xx Client Errors

### 400 vs 422

| Code | Meaning | Example |
|---|---|---|
| `400 Bad Request` | Malformed syntax, unparseable JSON | `{"name":` |
| `422 Unprocessable Content` | Valid syntax, invalid semantics | `{"start_date":"2026-13-01"}` |

Some APIs use `400` for both. Pick one convention and document it; do not mix.

### 401 vs 403

| Code | Meaning | Response header |
|---|---|---|
| `401 Unauthorized` | Not authenticated, or credentials invalid | `WWW-Authenticate` |
| `403 Forbidden` | Authenticated, not permitted | None |

`401` is about identity; `403` is about authorization. Returning `403` for missing credentials prevents clients from knowing they need to authenticate.

### 404 vs 403 for hidden resources

Returning `404` for a resource the caller cannot see avoids leaking its existence. This is a deliberate security trade-off; document it. For admin APIs, `403` is more useful.

### 409 Conflict

Use `409` when the request conflicts with current state:

- Duplicate unique key.
- Optimistic concurrency version mismatch.
- Invalid state transition (`cancel` on an already-shipped order).

```json
{
  "type": "https://api.example.com/problems/order-state",
  "title": "Order cannot be cancelled",
  "status": 409,
  "detail": "Order 42 is already shipped.",
  "instance": "/v1/orders/42/cancel"
}
```

### 412 Precondition Failed

`If-Match` did not match the current `ETag`. This is optimistic concurrency:

```http
PUT /v1/orders/42
If-Match: "order-42-v3"
```

If the current ETag is `v4`, return `412`; the client must re-read and retry.

### 415 Unsupported Media Type

The `Content-Type` is not supported. Do not return `400`; the request may be well-formed but in the wrong format.

### 429 Too Many Requests

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 30
RateLimit-Limit: 100
RateLimit-Remaining: 0
RateLimit-Reset: 30
```

Include `Retry-After` (seconds or HTTP date). Clients must respect it; otherwise retries amplify the overload.

---

## 5xx Server Errors

| Code | Meaning | Retry? |
|---|---|---|
| `500` | Unhandled exception | Maybe, with backoff; often a bug |
| `502` | Bad gateway / invalid upstream response | Yes, transient |
| `503` | Overloaded or maintenance | Yes, respect `Retry-After` |
| `504` | Upstream timeout | Yes, if the operation is idempotent |

**`503` with `Retry-After` is the correct overload response.** A `500` says "bug"; a `503` says "try later." Load balancers and clients treat them differently.

**Do not retry `500` aggressively.** If the error is deterministic (null pointer, schema mismatch), retries multiply load and delay the fix. Retry only idempotent operations with a bounded budget.

---

## Retry Semantics by Method

| Method | Retry safe? | Condition |
|---|---|---|
| `GET` / `HEAD` | Yes | Transient network/5xx |
| `PUT` / `DELETE` | Yes | Idempotent by definition |
| `PATCH` | Depends | Only if the patch is idempotent |
| `POST` | No | Needs `Idempotency-Key` |
| `POST` (search) | Effectively yes | Read-only; document |

```http
POST /v1/payments
Idempotency-Key: 7d9f8c6b-4a2e-4f1c-9b3a-2f6e8d1c0a9b
```

The server stores the key and the response. A retry with the same key returns the original response instead of charging twice.

---

## Async Operations

```http
POST /v1/exports → 202 Accepted
Location: /v1/exports/123
Retry-After: 5
```

```http
GET /v1/exports/123 → 200 OK
{"status":"running","progress":42}
```

```http
GET /v1/exports/123 → 303 See Other
Location: /v1/exports/123/result
```

| Pattern | Use |
|---|---|
| `202` + status URL | Long-running jobs |
| `303` to result | Completed job |
| Webhook callback | Server-to-server completion |
| SSE/WebSocket | Live progress |

**`202` is not "done."** It means "accepted for processing." The client must poll or subscribe; the server must expose a terminal state and clean up.

---

## Common Mistakes

| Mistake | Problem | Fix |
|---|---|---|
| `200` with `{"error":...}` | Breaks monitoring/retries | Correct `4xx`/`5xx` |
| `401` without `WWW-Authenticate` | Clients cannot recover | Add the header |
| `403` for unauthenticated | Wrong recovery path | Use `401` |
| `404` for validation errors | Misleading | `400`/`422` |
| `500` for bad input | Pages on-call | `4xx` |
| `302` after `POST` | Method may change to `GET` | `303`/`307` |
| Retrying `POST` blindly | Duplicate side effects | Idempotency key |
| `204` with a body | Protocol violation | No body |
| `201` without `Location` | Client cannot find resource | Add `Location` |
| Custom `499`/`599` | Proxies/clients do not understand | Standard codes |

---

## Related

- [Headers and caching](02-headers-caching.md)
- [Auth and security](03-auth-security.md)
- [API design](05-api-design.md)
