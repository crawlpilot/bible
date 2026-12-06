# HTTP — API Design

A good API is a **contract**: predictable resources, explicit errors, stable versioning, and safe retries. Most "API design" failures are actually contract failures — ambiguous status codes, unbounded responses, or breaking changes shipped silently.

---

## Resource Modeling

```text
/v1/orders
/v1/orders/{order_id}
/v1/orders/{order_id}/items
/v1/orders/{order_id}/items/{item_id}
/v1/customers/{customer_id}/orders
```

| Rule | Why |
|---|---|
| Nouns, not verbs | Resources are stable; actions change |
| Plural collections | `/orders`, not `/order` |
| Hierarchy for ownership | `/orders/{id}/items` |
| Stable IDs | Never expose auto-increment if enumeration is a risk |
| Lowercase, hyphenated paths | `/payment-methods` |
| No file extensions | Use `Accept` |
| Trailing slash consistent | Pick one; redirect the other |

**Actions that do not fit CRUD** can be sub-resources or explicit verbs:

```http
POST /v1/orders/{id}/cancel
POST /v1/payments/{id}/refund
POST /v1/users/{id}/verify-email
```

A verb endpoint is honest. Pretending `cancel` is a `PATCH` with `{"status":"cancelled"}` hides the state machine and the side effects.

---

## Method Mapping

| Operation | Method | Path | Success |
|---|---|---|---|
| List | `GET` | `/orders` | `200` |
| Read | `GET` | `/orders/{id}` | `200` / `404` |
| Create | `POST` | `/orders` | `201` + `Location` |
| Replace | `PUT` | `/orders/{id}` | `200` / `204` |
| Partial update | `PATCH` | `/orders/{id}` | `200` |
| Delete | `DELETE` | `/orders/{id}` | `204` / `404` |
| Action | `POST` | `/orders/{id}/cancel` | `200` / `202` / `409` |

**`PUT` is a full replace.** If the client omits a field, the server must decide: remove it, reset to default, or reject. Document the semantics. For partial updates, use `PATCH`.

---

## Pagination

### Offset pagination

```http
GET /v1/orders?limit=20&offset=100
```

```json
{
  "data": [...],
  "pagination": {
    "limit": 20,
    "offset": 100,
    "total": 5231
  }
}
```

| Pros | Cons |
|---|---|
| Simple | Slow at large offsets |
| Jump to page | Unstable under inserts/deletes |
| Total count | Count is expensive on large tables |

### Cursor / keyset pagination

```http
GET /v1/orders?limit=20&cursor=eyJjcmVhdGVkX2F0IjoiMjAyNi0xMi0wMSIsImlkIjo0Mn0
```

```json
{
  "data": [...],
  "pagination": {
    "next_cursor": "eyJjcmVhdGVkX2F0IjoiMjAyNi0xMS0zMCIsImlkIjo0MX0",
    "has_more": true
  }
}
```

| Pros | Cons |
|---|---|
| Stable and fast | No random page access |
| Works on large tables | Cursor must encode sort key |
| No total count | UI needs "load more" |

**Cursor rules:**

- Encode the sort key + tiebreaker (e.g., `created_at, id`).
- Sign or encrypt the cursor to prevent tampering.
- Reject cursors from a different sort order.
- Expire cursors if the underlying data model changes.

**Always cap `limit`.** A client asking for 1,000,000 rows should get `400` or a clamped page, not an OOM.

```http
Link: <https://api.example.com/v1/orders?cursor=abc>; rel="next",
      <https://api.example.com/v1/orders?cursor=xyz>; rel="prev"
```

`Link` headers are a clean, cache-friendly alternative to embedding pagination in the body.

---

## Filtering, Sorting, and Field Selection

```http
GET /v1/orders?status=paid&created_after=2026-12-01&sort=-created_at&fields=id,status,total
```

| Feature | Convention |
|---|---|
| Filter | `?field=value`, `?field[gte]=...` |
| Sort | `?sort=-created_at` (minus = descending) |
| Fields | `?fields=id,status,total` |
| Search | `?q=...` |
| Expand | `?expand=customer` |

**Whitelist filterable and sortable fields.** Passing user input directly to `ORDER BY` is SQL injection and an index-miss generator.

**Field selection reduces payloads** but complicates caching and authorization. If a field is sensitive, omit it server-side regardless of `fields`.

---

## Versioning

| Strategy | Example | Pros | Cons |
|---|---|---|---|
| **URL path** | `/v1/orders` | Explicit, easy routing | URL changes |
| **Header** | `Accept: application/vnd.api+json;version=1` | Clean URLs | Harder to test/debug |
| **Query param** | `?version=1` | Simple | Easy to omit |
| **Media type** | `Accept: application/vnd.acme.v1+json` | RESTful | Tooling |

**URL path versioning is the pragmatic default** for public APIs. It is visible in logs, curl commands, and dashboards.

### Breaking vs non-breaking

| Change | Breaking? |
|---|---|
| Add optional response field | No |
| Add optional request field | No |
| Add new endpoint | No |
| Add enum value | **Yes** for strict clients |
| Remove/rename field | Yes |
| Change type | Yes |
| Change status code | Yes |
| Tighten validation | Yes |
| Change default | Yes |

**Additive changes are not always safe.** A new enum value can crash a client that switches exhaustively. Document enum evolution and tell clients to tolerate unknown values.

### Deprecation

```http
Deprecation: true
Sunset: Sat, 01 Aug 2026 00:00:00 GMT
Link: <https://api.example.com/v2/orders>; rel="successor-version"
```

- Announce a deprecation date.
- Return `Sunset` and `Link` headers.
- Monitor usage by client/version.
- Keep the old version running until usage is negligible.
- Never remove a version without a migration path.

---

## Errors

Use **RFC 9457 Problem Details** (`application/problem+json`):

```http
HTTP/1.1 409 Conflict
Content-Type: application/problem+json
```

```json
{
  "type": "https://api.example.com/problems/order-state",
  "title": "Order cannot be cancelled",
  "status": 409,
  "detail": "Order 42 is already shipped.",
  "instance": "/v1/orders/42/cancel",
  "code": "ORDER_ALREADY_SHIPPED",
  "request_id": "req_7d9f8c6b",
  "errors": [
    {
      "field": "reason",
      "code": "REQUIRED",
      "message": "A cancellation reason is required."
    }
  ]
}
```

| Field | Purpose |
|---|---|
| `type` | Stable URI identifying the error class |
| `title` | Human-readable summary |
| `status` | HTTP status code |
| `detail` | Specific explanation |
| `instance` | Request path/ID |
| `code` | Machine-readable code |
| `request_id` | Correlation for support |
| `errors[]` | Field-level validation errors |

**Do not leak stack traces, SQL, or internal hostnames.** Log them server-side with the `request_id`; return a safe message.

**Error codes are a contract.** Clients branch on `code`, not on the English `detail`. Keep codes stable and documented.

---

## Idempotency Keys

```http
POST /v1/payments
Idempotency-Key: 7d9f8c6b-4a2e-4f1c-9b3a-2f6e8d1c0a9b
Content-Type: application/json

{"amount_cents":1999,"currency":"USD"}
```

```text
1. Client generates a unique key (UUID).
2. Server checks the key store.
3. If absent: process, store key + response, return response.
4. If present with the same request fingerprint: return the stored response.
5. If present with a different fingerprint: return 409/422.
6. Key expires after 24h–7d, depending on the operation.
```

| Rule | Why |
|---|---|
| Key is scoped to the authenticated client | Prevent cross-tenant collisions |
| Store the response, not just "seen" | Retries need the original result |
| Compare request fingerprint | Same key + different body is a bug |
| TTL covers the retry window | Keys cannot grow forever |
| Return the same status/body | Client sees a consistent result |

**Idempotency keys are not a substitute for idempotent business logic.** They handle transport retries; the underlying operation should still be safe (unique constraint, state check).

---

## Optimistic Concurrency

```http
GET /v1/orders/42
ETag: "order-42-v3"
```

```http
PUT /v1/orders/42
If-Match: "order-42-v3"
```

```http
HTTP/1.1 412 Precondition Failed
```

| Approach | Mechanism |
|---|---|
| ETag + `If-Match` | HTTP-native; best for REST |
| Version field | `{"version":3}` in body |
| `updated_at` timestamp | Weaker; clock granularity |
| Row lock | Database-level; not exposed to clients |

**Return `409` for state conflicts and `412` for version mismatches.** Both tell the client to re-read, but the causes differ.

---

## Async Operations

```http
POST /v1/exports
→ 202 Accepted
Location: /v1/exports/123
Retry-After: 5
```

```http
GET /v1/exports/123
→ 200 OK
{"status":"running","progress":42}
```

```http
GET /v1/exports/123
→ 303 See Other
Location: /v1/exports/123/result
```

| Pattern | Use |
|---|---|
| `202` + status URL | Long-running jobs |
| Webhook | Server-to-server completion |
| SSE | Live progress |
| Polling | Simple clients |

**Define terminal states and retention.** A status endpoint that returns `running` forever is a bug. Clean up completed jobs after a documented window.

---

## Webhooks

```http
POST https://customer.example.com/webhooks/orders
Content-Type: application/json
X-Webhook-Id: evt_7d9f8c6b
X-Webhook-Timestamp: 1796540000
X-Webhook-Signature: v1=base64(hmac_sha256(secret, timestamp + "." + body))
```

```json
{
  "id": "evt_7d9f8c6b",
  "type": "order.created",
  "created_at": "2026-12-06T10:00:00Z",
  "data": {"order_id": "42"}
}
```

| Requirement | Design |
|---|---|
| Authenticity | HMAC signature over timestamp + body |
| Replay protection | Timestamp window (5 min) + event ID dedup |
| Retries | Exponential backoff, 24–72h, `Retry-After` |
| Ordering | Do not assume; include sequence/version |
| Idempotency | Consumer dedups on event ID |
| Secret rotation | Support two active secrets during rotation |
| Observability | Delivery logs, response codes, replay tool |
| Failure isolation | One customer's endpoint cannot block others |

**Webhooks are at-least-once.** The consumer must be idempotent. A `2xx` means "received"; anything else is retried.

---

## Rate Limiting Headers

```http
HTTP/1.1 200 OK
RateLimit-Limit: 1000
RateLimit-Remaining: 999
RateLimit-Reset: 30
```

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 30
```

| Header | Meaning |
|---|---|
| `RateLimit-Limit` | Quota in the window |
| `RateLimit-Remaining` | Remaining requests |
| `RateLimit-Reset` | Seconds until reset |
| `Retry-After` | When to retry after `429`/`503` |

**Document the dimensions:** per API key, per user, per tenant, per IP. Clients need to know what is being limited.

---

## Bulk and Batch Operations

```http
POST /v1/orders/batch
Content-Type: application/json

{"operations":[
  {"op":"create","body":{...}},
  {"op":"update","id":"42","body":{...}}
]}
```

```http
HTTP/1.1 207 Multi-Status
Content-Type: application/json

{"results":[
  {"status":201,"body":{"id":"43"}},
  {"status":409,"error":{"code":"VERSION_CONFLICT"}}
]}
```

| Pattern | Use |
|---|---|
| Batch endpoint | Few operations, atomicity not required |
| Bulk async job | Large imports/exports |
| `207 Multi-Status` | Per-item results |
| All-or-nothing transaction | Small batches with strict consistency |

**Batch endpoints need per-item limits** (e.g., 100 operations) and partial-failure semantics. A single bad item should not fail the whole batch unless the contract says so.

---

## Security in API Design

| Risk | Defense |
|---|---|
| **BOLA/IDOR** | Authorize every object access, not just the route |
| **Mass assignment** | Allowlist writable fields; never bind raw JSON to models |
| **Tenant leakage** | Enforce `tenant_id` in every query; test cross-tenant |
| **Enumeration** | Opaque IDs or accept `404` for hidden resources |
| **Injection** | Parameterized queries, output encoding |
| **Excessive data** | Field-level authorization, not just field selection |
| **Replay** | Idempotency keys, nonces, timestamps |
| **Scraping** | Rate limits, pagination caps, anomaly detection |

**Authorization is per object, per action.** `GET /orders/{id}` must check that the caller owns order `{id}`. A role check on the route is not enough.

---

## Contract and Tooling

```yaml
openapi: 3.1.0
info:
  title: Orders API
  version: 1.4.0
paths:
  /v1/orders/{order_id}:
    get:
      parameters:
        - name: order_id
          in: path
          required: true
          schema: {type: string, format: uuid}
      responses:
        "200":
          description: Order
          content:
            application/json:
              schema: {$ref: "#/components/schemas/Order"}
        "404":
          description: Not found
```

| Practice | Why |
|---|---|
| OpenAPI as source of truth | Generates docs, clients, tests |
| Lint the spec | Catch inconsistent naming/status |
| Breaking-change detection in CI | Prevent accidental breakage |
| Contract tests | Producer/consumer agree |
| Generated SDKs | Consistent client behavior |
| Examples in the spec | Docs that compile |

**Diff the spec on every PR.** Tools like `oasdiff` or `openapi-diff` flag removed fields, changed types, and new required parameters before they ship.

---

## REST vs GraphQL vs gRPC

| Property | REST | GraphQL | gRPC |
|---|---|---|---|
| Fetching | Fixed endpoints | Client-selected fields | Typed RPC |
| Over/under-fetching | Common | Reduced | N/A |
| Caching | HTTP-native | Hard (POST, persisted queries) | Limited |
| Streaming | SSE/WebSocket | Subscriptions | Native |
| Schema | OpenAPI | SDL | Protobuf |
| Public API | Excellent | Good for varied clients | Poor browser support |
| Internal RPC | Good | Rare | Excellent |

**Do not choose GraphQL to avoid API design.** It moves complexity to schema design, authorization per field, query depth limits, and caching.

---

## API Design Checklist

```text
1. Resources are nouns; actions are explicit.
2. Methods match semantics; PUT is full replace.
3. Status codes are correct and consistent.
4. Errors use problem+json with stable codes.
5. Pagination is cursor-based with a capped limit.
6. Filtering/sorting are allowlisted.
7. Versioning strategy is documented; deprecation has a sunset.
8. Idempotency keys protect unsafe retries.
9. ETag/If-Match handles concurrent updates.
10. Authorization is per object, per action.
11. Rate limits and quotas are documented.
12. OpenAPI is the contract; breaking changes are gated in CI.
```

---

## Common Mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Verbs in paths (`/getOrders`) | Inconsistent API | Nouns + methods |
| `200` for errors | Broken clients | Correct status |
| Unbounded list | OOM/timeouts | Cursor + cap |
| Offset pagination on huge tables | Slow pages | Keyset |
| Exposing auto-increment IDs | Enumeration | UUID/opaque ID |
| No idempotency on `POST` | Duplicate writes | `Idempotency-Key` |
| Breaking change in `v1` | Client outages | New version/deprecation |
| Field selection used for authz | Data leak | Server-side field auth |
| Webhook without signature | Spoofed events | HMAC + timestamp |
| No request ID | Slow support | `request_id` everywhere |

---

## Related

- [Methods and status](01-methods-status.md)
- [Headers and caching](02-headers-caching.md)
- [Auth and security](03-auth-security.md)
- [Performance and reliability](04-performance-reliability.md)
- [Rate limiter HLD](../../../HLD/designs/rate-limiter.md)
