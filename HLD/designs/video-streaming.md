# HLD: Video Streaming Platform

**Design Target:** Principal Engineer bar — YouTube / Netflix / Disney+  
**Scale:** 100M DAU, 100M hours watched/day, 10 hours uploaded/minute  
**Framework:** RESHADED

---

## Table of Contents

1. [Requirements](#1-requirements)
2. [Estimation](#2-estimation)
3. [Storage Strategy](#3-storage-strategy)
4. [High-Level Design](#4-high-level-design)
5. [API Contracts](#5-api-contracts)
6. [Detail Deep Dives](#6-detail-deep-dives)
7. [Evaluate — Bottlenecks & Failure Modes](#7-evaluate--bottlenecks--failure-modes)
8. [Distinctive Features](#8-distinctive-features)
9. [Follow-Up Interviewer Questions](#9-follow-up-interviewer-questions)
10. [60-Second Summary](#10-60-second-summary)

---

## 1. Requirements

### Functional

| # | Requirement |
|---|-------------|
| F1 | Creators upload video via resumable upload; viewers stream on demand |
| F2 | Adaptive bitrate playback across devices and network conditions |
| F3 | Multiple resolutions, codecs, audio tracks, and subtitles |
| F4 | Thumbnails, previews, and metadata |
| F5 | DRM for premium content; signed URLs for access control |
| F6 | Live streaming with < 10 s glass-to-glass latency |
| F7 | Resume playback across devices; watch history |
| F8 | Recommendations and search (integration points only) |

### Non-Functional

| # | Requirement | Target |
|---|-------------|--------|
| NF1 | Playback start time | p95 < 1 s (premium), < 2 s (UGC) |
| NF2 | Rebuffering ratio | < 0.5% of watch time |
| NF3 | Availability | 99.99% playback; 99.9% upload |
| NF4 | Egress scale | 62 TB/day average, 150 TB/day peak |
| NF5 | Upload-to-playable | < 5 min for a 10-minute video (p95) |
| NF6 | Durability | 11 nines for source masters |
| NF7 | Cost | CDN egress < 60% of total cost |
| NF8 | Global | < 150 ms to the nearest CDN PoP |

### Out of Scope

- Recommendation model internals (covered in the AI section)
- Content moderation policy
- Ad insertion / SSAI
- Billing and subscriptions

### The Key Insight

Video is a **storage and bandwidth business with a latency-sensitive control plane**. The data plane is immutable segments served by CDNs; the control plane is upload, transcode, package, and license. The principal-level decisions are the **encoding ladder**, **CDN strategy**, and **cost per stream-hour** — not the player UI.

---

## 2. Estimation

### Traffic

```
DAU:                  100M
Watch time:           10M hours/day (0.1 h per DAU — short-form + long-form mix)
Average concurrent:   10M / 24 ≈ 417,000 viewers
Peak concurrent:      1.2M (2.9x average, evening peak)
Average bitrate:      4 Mbps (mix of 1080p, 720p, mobile)
Peak egress:          1.2M × 4 Mbps = 4.8 Tbps
Daily egress:         10M hours × 1.8 GB/hour = 18 PB/day
Uploads:              1 hour/minute = 1,440 hours/day
Source size:          2 GB/hour average
Source ingest:        2.9 TB/day
```

At 10× this volume, the architecture is unchanged; only CDN capacity, transcode fleet size, and shard counts scale. The cost model below uses these numbers because they keep every line item checkable by hand.

### Storage

```
Source masters:      1,440 hours/day × 2 GB = 2.9 TB/day ≈ 1 PB/year
Transcoded renditions: ~1.5× source = 4.3 TB/day ≈ 1.6 PB/year
  (6 renditions, but not all videos get 4K; average 1.5× source)
Thumbnails/previews: ~5% of source = 150 GB/day
CDN cache:           hot 20% of catalog, ~200 TB across PoPs
```

### Encoding Ladder

| Rendition | Resolution | Bitrate | Codec | Use |
|---|---|---:|---|---|
| 144p | 256×144 | 100 kbps | H.264 | Low-end mobile |
| 240p | 426×240 | 300 kbps | H.264 | Mobile |
| 360p | 640×360 | 700 kbps | H.264 | Default mobile |
| 480p | 854×480 | 1.2 Mbps | H.264 | SD |
| 720p | 1280×720 | 2.5 Mbps | H.264/VP9 | HD |
| 1080p | 1920×1080 | 4.5 Mbps | H.264/VP9 | Full HD |
| 1440p | 2560×1440 | 9 Mbps | VP9/AV1 | QHD |
| 2160p | 3840×2160 | 16 Mbps | HEVC/AV1 | 4K |

**Per-title encoding:** a fixed ladder wastes bits on simple content (slides, animation) and starves complex content (sports, confetti). Analyze each title's complexity and choose a custom ladder that hits a target VMAF (e.g., 93) at the lowest bitrate. This typically saves 20–30% of storage and egress.

### Cost Model

```
CDN egress: 18 PB/day × $0.02/GB (committed) = $360K/day ≈ $130M/year
Storage:    2.6 PB/year × $0.02/GB-month = $52K/month ≈ $624K/year
Transcode:  1,440 hours/day × 2 vCPU-hours/hour × $0.04 = $115/day ≈ $42K/year
```

Egress is ~95% of the cost. Every architectural decision should be evaluated against it: better codecs, per-title encoding, CDN cache hit ratio, and tiered storage matter more than compute optimization.

---

## 3. Storage Strategy

### Store Selection

| Layer | Technology | Why |
|---|---|---|
| Source masters | S3 (infrequent access) | Durable, cheap, immutable |
| Transcoded segments | S3 + CDN origin | Object storage, HTTP range requests |
| CDN | Multi-CDN (Akamai/CloudFront/Fastly) | Global edge, failover, price leverage |
| Metadata | PostgreSQL | Relational: titles, rights, ownership |
| Playback manifests | S3 + CDN, generated at publish | Immutable per title/version |
| Viewing history | Cassandra / DynamoDB | High write volume, per-user time series |
| Analytics | ClickHouse / BigQuery | QoE and engagement queries |
| DRM licenses | Key service + KMS/HSM | Key isolation, rotation, audit |
| Search index | Elasticsearch | Metadata and caption search |
| Transcode job state | PostgreSQL + SQS/Kafka | Durable workflow, retries |

### Data Model

**PostgreSQL: `videos`**

```sql
CREATE TABLE videos (
    video_id        UUID PRIMARY KEY,
    owner_id        UUID NOT NULL,
    title           TEXT NOT NULL,
    description     TEXT,
    duration_ms     BIGINT,
    status          TEXT NOT NULL,  -- uploading|processing|ready|failed|blocked
    visibility      TEXT NOT NULL,  -- public|unlisted|private
    source_key      TEXT,           -- S3 key of the master
    manifest_key    TEXT,           -- S3 key of the HLS/DASH manifest
    drm_policy      TEXT,           -- none|widevine|fairplay|playready
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at    TIMESTAMPTZ
);
```

**PostgreSQL: `renditions`**

```sql
CREATE TABLE renditions (
    video_id     UUID NOT NULL REFERENCES videos(video_id),
    rendition_id TEXT NOT NULL,   -- '1080p_h264', '720p_vp9', ...
    width        INT NOT NULL,
    height       INT NOT NULL,
    bitrate_kbps INT NOT NULL,
    codec        TEXT NOT NULL,
    segment_key_prefix TEXT NOT NULL,
    status       TEXT NOT NULL,
    PRIMARY KEY (video_id, rendition_id)
);
```

**S3 layout:**

```text
s3://video-masters/{owner_id}/{video_id}/source.mp4
s3://video-segments/{video_id}/{rendition}/{segment:05d}.m4s
s3://video-manifests/{video_id}/master.m3u8
s3://video-manifests/{video_id}/manifest.mpd
s3://video-thumbs/{video_id}/{thumb:03d}.jpg
```

**Cassandra: `view_progress`**

```text
PK: (user_id, bucket)      bucket = YYYY-MM
CK: video_id
Columns: position_ms, updated_at, completed
```

### Why Object Storage + CDN?

Video segments are immutable, large, and read far more than written. Object storage gives 11-nines durability at a low cost; a CDN gives global throughput at the edge. A file system or database would be a bottleneck and a cost disaster. The only mutable state is metadata, which lives in PostgreSQL.

---

## 4. High-Level Design

### Architecture

```mermaid
graph TD
    subgraph Creators
        UP[Uploader]
    end

    subgraph Ingest
        API[Upload API<br/>resumable, signed URLs]
        S3S[(S3<br/>source masters)]
        K1[(Kafka<br/>transcode jobs)]
    end

    subgraph Processing
        ORCH[Transcode Orchestrator<br/>DAG, retries, idempotency]
        CHUNK[Chunker<br/>2–10 s segments]
        WORK[Transcode Workers<br/>spot + reserved]
        PKG[Packager<br/>HLS/DASH/CMAF]
        THUMB[Thumbnail + preview]
        QC[Quality Check<br/>VMAF, loudness]
    end

    subgraph Serving
        META[(PostgreSQL<br/>metadata)]
        S3V[(S3<br/>segments + manifests)]
        CDN[Multi-CDN<br/>edge cache]
        LIC[DRM License Service]
    end

    subgraph Viewers
        PLAY[Player<br/>ABR + buffer]
    end

    UP -->|init + signed PUT| API --> S3S
    S3S --> K1 --> ORCH
    ORCH --> CHUNK --> WORK --> PKG --> S3V
    WORK --> THUMB --> S3V
    WORK --> QC
    PKG --> META
    PLAY -->|manifest| CDN --> S3V
    PLAY -->|license| LIC
    CDN --> META
```

### Upload Flow

```text
1. Creator calls POST /v1/videos with title, size, checksum, and content type.
2. API creates a video row in `uploading` and returns a presigned multipart
   upload URL set (S3), valid for 1 hour.
3. Uploader splits the file into 8–64 MB parts and uploads them in parallel
   (4–8 concurrent), retrying failed parts with exponential backoff.
4. On completion, the client calls POST /v1/videos/{id}/complete with the
   part ETags. The API verifies the checksum, marks `processing`, and
   publishes a TranscodeJob to Kafka.
5. If the upload is interrupted, the client queries the completed parts and
   resumes from the missing ones. Parts are idempotent by part number.
```

### Transcode Flow

```text
1. Orchestrator consumes TranscodeJob and builds a DAG:
   probe → chunk → [render renditions in parallel] → package → QC → publish.
2. Probe (ffprobe): duration, codec, resolution, frame rate, HDR, audio tracks.
3. Chunk: split the source into 2–10 s GOP-aligned chunks (keyframe boundaries)
   so renditions can be encoded in parallel and retried independently.
4. Render: each (chunk, rendition) is a task. Workers pull from a queue,
   encode with ffmpeg/x264/x265/SVT-AV1, and write segments to S3.
   - Spot instances for cost; checkpoint each chunk so a preemption only
     loses one chunk.
   - Idempotent output key: {video_id}/{rendition}/{chunk_index}.
5. Package: generate HLS master playlist and DASH MPD; align segment
   boundaries across renditions; add subtitles and audio tracks.
6. QC: compute VMAF against the source, check loudness (EBU R128),
   detect black frames/corruption. Fail the job if below threshold.
7. Publish: atomically flip the video status to `ready`, write the manifest
   key, and invalidate the metadata cache. The video becomes playable.
```

### Playback Flow

```text
1. Player calls GET /v1/videos/{id}/playback, receives:
   - manifest URL (signed, 5-minute TTL)
   - DRM license URL + token (if protected)
   - available renditions and audio/subtitle tracks
2. Player fetches the master manifest from the CDN.
3. ABR algorithm selects an initial rendition based on:
   - measured throughput (first segment download)
   - device capabilities (codec, resolution, HDR)
   - buffer level and startup target
4. Player requests segments (2–6 s each) from the CDN, buffers 15–30 s,
   and switches renditions up/down based on throughput and buffer.
5. QoE telemetry (startup time, rebuffer events, bitrate, CDN PoP) is sent
   in batches to the analytics pipeline.
```

---

## 5. API Contracts

### Create Upload

```http
POST /v1/videos
Authorization: Bearer <creator-token>
Content-Type: application/json

{
  "title": "Principal Engineer Interview Walkthrough",
  "description": "...",
  "visibility": "public",
  "size_bytes": 734003200,
  "content_type": "video/mp4",
  "checksum_sha256": "..."
}
```

```json
201 Created
{
  "video_id": "vid_01J8...",
  "upload_id": "s3-multipart-id",
  "part_size_bytes": 33554432,
  "presigned_urls": [ { "part": 1, "url": "https://..." }, ... ],
  "expires_at": "2026-12-06T11:00:00Z"
}
```

### Complete Upload

```http
POST /v1/videos/{video_id}/complete
{
  "parts": [ { "part": 1, "etag": "\"abc\"" }, ... ]
}
```

```json
202 Accepted
{ "video_id": "vid_01J8...", "status": "processing", "estimated_ready_at": "..." }
```

### Playback

```http
GET /v1/videos/{video_id}/playback
Authorization: Bearer <viewer-token>   (or signed anonymous token)
```

```json
200 OK
{
  "video_id": "vid_01J8...",
  "manifest_url": "https://cdn.example/vid_01J8/master.m3u8?token=...",
  "dash_url": "https://cdn.example/vid_01J8/manifest.mpd?token=...",
  "drm": { "system": "widevine", "license_url": "https://drm.example/license", "token": "..." },
  "renditions": [
    { "id": "1080p_h264", "width": 1920, "height": 1080, "bitrate_kbps": 4500 },
    { "id": "720p_h264", "width": 1280, "height": 720, "bitrate_kbps": 2500 }
  ],
  "duration_ms": 1830000,
  "expires_at": "2026-12-06T10:05:00Z"
}
```

Errors: `403` geo-blocked or not entitled, `404` not found, `410` removed, `451` legal block.

### Progress and History

```http
PUT /v1/users/me/progress/{video_id}   { "position_ms": 420000 }
GET /v1/users/me/history?limit=50
```

### Live

```http
POST /v1/live/streams
{ "title": "...", "latency_mode": "low|standard" }
```

Returns an RTMP/SRT ingest URL and stream key. The player uses the same manifest API with a live manifest.

---

## 6. Detail Deep Dives

### 6.1 The Transcoding Pipeline

**Why chunk?** A 2-hour 4K video encoded as one job takes hours and cannot be retried cheaply. Chunking into GOP-aligned segments enables parallelism and incremental retries. The constraint: chunks must start on keyframes, and the encoder must not reset rate control at boundaries (or quality visibly pulses). Use closed GOPs with a fixed keyframe interval (2 s) and carry encoder state where possible; otherwise overlap 1 GOP and discard the overlap.

**Parallelism math:**

```
1 hour of 1080p source, 6 renditions:
  Single-threaded x264 medium: ~2× realtime per rendition
  Total serial: 6 × 30 min = 3 hours
  With 60 chunks × 6 renditions = 360 tasks on 100 workers: ~4 minutes
```

**Spot instances:** transcoding is interruption-tolerant because each chunk is idempotent. Use 80% spot / 20% on-demand, checkpoint completed chunks to S3, and requeue interrupted tasks. Savings are 60–70% of compute cost.

**Codec choice:**

| Codec | Compression vs H.264 | Encode cost | Decode support | Use |
|---|---:|---:|---|---|
| H.264 | 1× | 1× | Universal | Baseline, all devices |
| VP9 | ~1.3× | 2–3× | Broad (WebM, Android) | Web/Android, save egress |
| HEVC/H.265 | ~1.4× | 3–5× | Apple, modern devices, patent licensing | Apple ecosystem, 4K |
| AV1 | ~1.5–2× | 10–30× (improving) | Newer devices, software decode | Premium catalog, 4K, long-tail |

**Decision:** encode H.264 for the baseline ladder; add VP9 for web/Android and HEVC for Apple at 1080p+; use AV1 only for top-viewed catalog titles where the egress savings repay the encode cost. This is a per-title ROI calculation, not a purity decision.

**Per-title encoding:** run a complexity analysis (motion, texture, grain) and choose bitrate points that hit VMAF 93 at the lowest bitrate. Store the custom ladder in the renditions table. For a 100-hour catalog, the savings are material; for a long tail watched once, the analysis cost may exceed the egress savings, so cap it to titles with > 1,000 predicted views.

### 6.2 CDN and Adaptive Bitrate

**Cache hierarchy:**

```text
Player → nearest CDN PoP (95–99% hit) → regional origin shield (80–95% hit)
       → S3 origin (single-digit requests/s per popular title)
```

**Cache keys:** `/{video_id}/{rendition}/{segment}.m4s`. Segments are immutable, so set `Cache-Control: public, max-age=31536000, immutable`. Manifests are also immutable once published; a new version gets a new key (`master.v2.m3u8`) to avoid purge storms.

**Cache hit ratio:** the long tail is the challenge. 20% of titles get 80% of views, but the remaining 80% still need to be served. Strategies:

1. **Origin shield** per region to collapse misses.
2. **Prefetch** the first 2 segments of the next likely title (recommendations) during idle time.
3. **Tiered cache** at the PoP: SSD for hot, disk for warm.
4. **Request coalescing** at the shield so 1,000 simultaneous misses become one origin fetch.

**ABR algorithm:** throughput-based ABR (estimate bandwidth from segment download speed) is simple but reacts late. Buffer-based ABR (choose the rendition that keeps the buffer above a threshold) is more stable. Production players use a hybrid:

```text
if buffer < 5 s:   drop to the lowest rendition that can sustain playback
if buffer > 20 s:  step up if measured throughput > 1.3× next bitrate
else:              hold; avoid oscillation with a 10 s cooldown
```

**Startup:** begin at 360p/720p (not the highest) to reduce time-to-first-frame, then ramp up within 10 seconds. Premium titles can pre-warm the first segments at the edge based on the user's history.

**Multi-CDN:** route by real-time QoE (rebuffer rate, startup time) per PoP, not by static DNS. A client-side or edge-side load balancer shifts traffic away from a degraded CDN within 30 seconds. Keep 10–20% of traffic on the secondary CDN at all times so failover is warm, not cold.

### 6.3 DRM and Content Protection

| Layer | Mechanism |
|---|---|
| Transport | TLS 1.3, signed URLs with short TTL |
| Encryption | AES-128 or CENC (common encryption) per segment |
| Key management | KMS/HSM; keys never leave the license service |
| License | Widevine (Android/Chrome), FairPlay (Apple), PlayReady (Windows/Xbox) |
| Policy | Rental window, geo-block, output protection (HDCP), concurrent streams |
| Watermarking | Forensic (per-user) for premium pre-release content |
| Token binding | License token bound to user, device, and video |

**Key rotation:** rotate content keys per title or per session for premium content. A leaked key should expose one title, not the catalog. Store key IDs in the manifest (`#EXT-X-KEY`), and never log key material.

**The hard part is not cryptography; it is device diversity.** FairPlay requires Apple certification; Widevine has security levels (L1/L2/L3) that determine whether 4K is allowed; PlayReady has different policies per device. The license service must return a policy that matches the device's robustness, or playback fails with an opaque error. Test matrix: iOS Safari, Android Chrome, Android app, Smart TV, Xbox, desktop browsers.

### 6.4 Live Streaming

Live is a different latency/durability trade-off:

| Mode | Latency | Protocol | Use |
|---|---:|---|---|
| Standard HLS | 15–30 s | HLS/DASH segments | Large events, scale |
| Low-latency HLS | 3–6 s | LL-HLS, partial segments | Sports, auctions |
| WebRTC | < 1 s | SRTP, SFU | Interactive, meetings |

**Ingest:** RTMP or SRT to an ingest PoP; transcode to the ladder; package into 2-second segments (or 200 ms parts for LL-HLS); push to the CDN. The DVR window is stored as VOD segments for replay.

**Failure handling:** if the ingest drops, hold the last frame and show a slate; reconnect automatically within 5 seconds. A live stream that ends unexpectedly must transition to a clear "stream ended" state, not an infinite spinner.

**Scale:** a major event can draw 10M concurrent viewers. Pre-provision CDN capacity, use a single origin shield per region, and test with a canary stream 24 hours before. Autoscaling CDN capacity is not instant; capacity must be reserved.

### 6.5 Storage Tiering and Lifecycle

```
Hot (0–30 days):      S3 Standard, CDN-cached, all renditions
Warm (30–365 days):   S3 Infrequent Access, popular renditions only
Cold (1–5 years):     S3 Glacier Instant Retrieval, source + 720p
Archive (> 5 years):  S3 Glacier Deep Archive, source only
```

**Delete the ladder for unviewed titles:** if a video has < 10 views in 90 days, keep only 720p and the source; regenerate other renditions on demand (a "cold transcode" takes minutes but is rare). This cuts storage by 40–60% for long-tail catalogs.

**Deduplication:** identical source files (same checksum) are stored once; the video row references the master. This is common with re-uploads and test content.

---

## 7. Evaluate — Bottlenecks & Failure Modes

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | CDN egress | 4.8 Tbps peak; cost | Multi-CDN, better codecs, per-title encoding, cache hit ratio |
| 2 | Transcode backlog | 1,440 hours/day uploads | Spot fleet autoscaling, priority queue for premium, chunk parallelism |
| 3 | Origin/storage | 50 PB/day peak reads | Origin shield, immutable cache keys, tiered storage |
| 4 | DRM license service | 1.2M concurrent viewers | Stateless license workers, key cache, HSM throughput |
| 5 | Metadata DB | Playback lookups | Redis cache, read replicas, CDN for manifests |
| 6 | Upload ingest | 2.9 TB/day | Multipart parallel upload, presigned URLs, resumability |

### Failure Modes

| Failure | Impact | Behavior |
|---|---|---|
| CDN PoP outage | Viewers in a region rebuffer | Multi-CDN steering within 30 s; DNS TTL 30 s; player retries other CDN |
| Origin (S3) outage | Cache misses fail | Serve cached segments; origin shield; degrade to lower renditions already cached |
| Transcode backlog | New videos not playable | Priority queue for premium/creators; autoscale spot; show "processing" ETA |
| Transcode worker preemption | Chunk lost | Idempotent retry; only the in-flight chunk is lost |
| DRM license failure | Playback blocked | Fallback license server; clear error; never serve unencrypted premium content |
| Bad upload (corrupt) | Transcode fails | Probe/QC rejects early; creator gets a actionable error and re-upload |
| Manifest bug | Widespread playback failure | Canary 1% of titles; instant rollback; keep previous manifest version |
| Live ingest drop | Stream freezes | Slate + auto-reconnect; notify creator; DVR unaffected |
| Hot title overload | One title saturates a PoP | Pre-warm, request coalescing, dedicated capacity for premieres |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Publish video | Strong (status flip) | A video is either playable or not |
| Manifest update | Immutable version | No partial manifests |
| View progress | Eventual, last-write-wins | Cross-device resume tolerant of lag |
| DRM entitlement | Strong at license time | Rights enforcement |
| Analytics | Eventual | QoE dashboards can lag |

### Degraded Modes

1. **Lower-bitrate mode:** if the CDN is congested, cap the ladder at 720p and reduce egress.
2. **Static manifest mode:** if the metadata service is down, serve the last published manifest from the CDN.
3. **Transcode pause:** under cost pressure, pause non-premium transcodes and process only the first 720p rendition so new videos are playable.
4. **Live-to-VOD fallback:** if low-latency packaging fails, fall back to standard HLS with higher latency.

---

## 8. Distinctive Features

1. **Egress dominates cost, so encoding efficiency is an architectural concern.** Per-title encoding and codec selection are not "media team" details; they are the business case.
2. **Chunked, idempotent transcoding** makes spot instances safe and retries cheap.
3. **Immutable segments and versioned manifests** eliminate cache invalidation as a failure mode.
4. **Multi-CDN with QoE-based steering** rather than static DNS failover.
5. **DRM policy is device-specific.** The license service must understand Widevine security levels and FairPlay certification, not just "encrypt it."
6. **Storage tiering includes deleting renditions,** not just moving them to cold storage.

---

## 9. Follow-Up Interviewer Questions

**Q1: How do you decide the encoding ladder?**  
Start from device capabilities and network distribution, then run per-title complexity analysis to find the bitrate that hits VMAF 93 for each resolution. Cap the ladder at 4K only for titles with enough 4K-capable viewers to justify the storage and egress. Measure the actual rebuffer rate and bitrate distribution, and adjust quarterly.

**Q2: How do you handle a viral video that gets 100M views in a day?**  
Pre-warm the first segments at the edge when the view velocity crosses a threshold, use request coalescing at the origin shield, and dedicate CDN capacity. The manifest is immutable, so there is no purge. If the title is live, reserve capacity in advance; autoscaling CDN is not instantaneous.

**Q3: How do you prevent someone from downloading a DRM-protected video?**  
You cannot prevent a determined attacker with a compromised device; you raise the cost. Use CENC encryption, hardware-backed DRM (Widevine L1, FairPlay), HDCP for output, short-lived license tokens bound to the device, and forensic watermarking for pre-release content. Detect and revoke abnormal concurrent streams.

**Q4: How would you cut CDN cost by 30%?**  
In order: (1) migrate the top 20% of catalog to AV1/HEVC where device support allows; (2) per-title encoding to remove wasted bits; (3) improve cache hit ratio with origin shield and prefetch; (4) negotiate committed-use pricing across multiple CDNs; (5) cap the default mobile rendition at 720p for small screens. Measure each change against rebuffer rate, not just cost.

**Q5: What is the hardest part of this system?**  
The long tail. Popular titles are easy: cache them everywhere. The 80% of titles with few views still need low startup latency and correct DRM, but they cannot justify dedicated cache or premium encoding. The design must degrade gracefully: origin shield, cold transcode, and a minimum viable ladder.

**Q6: How do you test playback quality before a release?**  
A device lab with real hardware across iOS, Android, TV, and browsers; network emulation (3G, loss, latency); automated playback tests that measure startup, rebuffer, and ABR switches; canary releases to 1% of traffic with QoE guardrails; and a synthetic monitor that plays a known title from each region every minute.

---

## 10. 60-Second Summary

> "Video streaming is a CDN business with a control plane. Uploads go to S3 via resumable multipart; a chunked, idempotent transcode pipeline renders a per-title ladder on spot instances; the packager emits immutable HLS/DASH segments and manifests. Playback is CDN-first with origin shielding and multi-CDN QoE steering; ABR is buffer-plus-throughput with a conservative startup rendition. DRM is device-specific and key material never leaves the license service. The dominant cost is egress, so codec choice, per-title encoding, and cache hit ratio are the real architecture decisions. The hard parts are the long tail and live latency, not the player."

---

**Related:** [News feed](news-feed.md) for recommendation candidate generation, [Notification platform](notification-platform.md) for delivery fanout, [RAG system HLD](../../AI/ai-architecture/rag-system-hld.md) for embedding-based recommendations.
