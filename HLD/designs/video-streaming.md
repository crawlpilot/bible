# HLD: Video Streaming Platform

> **10M hours watched a day. 18 PB of egress. One immutable segment at a time.**
>
> The hard part is not the player. It is the encoding ladder, the CDN economics, and the long tail that cannot justify either.

**Scale:** 100M DAU · 10M watch hours/day · 1 hour uploaded/minute<br>
**Target:** Principal / Staff Engineer — YouTube, Netflix, Disney+<br>
**Framework:** RESHADED · **Scope:** upload, transcode, package, serve, protect<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Kafka](../../technologies/kafka/README.md) · [PostgreSQL](../../technologies/postgresql/README.md) · [ClickHouse](../../technologies/clickhouse/README.md) · [Redis](../../technologies/redis/README.md)

> **Color key:** 🟦 client / edge · 🟩 write path · 🟧 storage · 🟪 read / query · 🟥 failure

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The big picture](#the-big-picture) | Explain the design in one breath |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | Draw the upload and playback paths |
| **🧠 45 minutes** | The full page + [interview simulator](#interview-simulator) | Defend the ladder, the CDN, and the cost model |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Big picture
- [ ] Level 1 — math
- [ ] Level 2 — design
- [ ] Level 3 — deep dives
- [ ] Choose the codec
- [ ] Debug the design
- [ ] Interview simulator
- [ ] Flashcards
- [ ] Teach-back challenge

> [!TIP]
> This page is a cost design disguised as a media design. Every `Choose`, `Predict`, and `Interrupt` block has a hidden answer. Commit before you open it.

---

## The 30-Second Version

**Problem.** Video is a storage and bandwidth business with a latency-sensitive control plane. At 10M watch hours/day, egress is 18 PB/day and dominates cost. The long tail still needs low startup latency and correct DRM, but cannot justify premium cache or encoding.

**Solution.** Upload to S3 with resumable multipart; transcode in chunked, idempotent jobs on spot instances; package immutable HLS/DASH segments and manifests; serve through a multi-CDN with origin shielding and ABR. Encode a per-title ladder and choose codecs by ROI.

**Hardest part.** The long tail. Popular titles are easy: cache them everywhere. The 80% of titles with few views are where cost, latency, and device diversity collide.

**One sentence.** *Encode for egress, cache the head, degrade the tail, and protect the keys.*

> [!IMPORTANT]
> Egress is the business. Codec choice, per-title encoding, and cache hit ratio are architectural decisions, not media-team details.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Watch time | **10M hours/day** | Drives concurrency, egress, and CDN capacity |
| Daily egress | **18 PB/day** | The dominant cost line |
| Peak egress | **4.8 Tbps** | Sizes CDN contracts and PoP capacity |
| Uploads | **1,440 hours/day → 2.9 TB/day** | Sizes transcode and source storage |
| Storage | **2.6 PB/year** | Source plus renditions; drives tiering |

---

## The Big Picture

```mermaid
flowchart LR
    U[Uploader] --> T[Ingest + transcode]
    T --> M[(S3 masters)]
    T --> S[(S3 segments + manifests)]
    P[Player] --> C[CDN edge]
    C --> S
    P --> D[DRM license]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100

    class U,P,C client
    class T,D write
    class M,S storage
```

**The top row is the control plane; the bottom row is the data plane.** Uploads and transcodes are infrequent and expensive. Playback is frequent, immutable, and served from the edge. The two planes meet only at object storage.

### Follow One Playback

| Time | What happens | Where |
|---|---|---|
| **T+0 ms** | Player calls `GET /v1/videos/{id}/playback` | Player |
| **T+50 ms** | API returns a signed manifest URL and renditions | Playback API |
| **T+100 ms** | Player fetches the master manifest | CDN |
| **T+150 ms** | ABR selects an initial 720p rendition | Player |
| **T+200 ms** | First segment request hits the nearest PoP | CDN |
| **T+300 ms** | First frame renders on a cache hit | Player |
| **T+1 s** | ABR ramps up if throughput allows | Player |
| **T+15–30 s** | Buffer reaches steady state | Player |
| **T+5 min** | QoE telemetry is batched to analytics | Analytics |

> [!TIP]
> Startup is a cache problem, not a transcode problem. The first two segments of a popular title should already be at the edge before the viewer presses play.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Egress cost** | "Store one 1080p file and stream it" | Per-title ladder, codec ROI, CDN hit ratio, multi-CDN leverage |
| 2 | **Long-tail catalog** | "Cache everything at every PoP" | Origin shield, cold transcode, minimum ladder, storage tiering |
| 3 | **Device-diverse DRM** | "Encrypt it and ship one license policy" | Per-device robustness policy; Widevine L1, FairPlay, PlayReady matrix |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you treat video as a cost and distribution system. Candidates who spend the hour on the player UI miss the actual design.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is egress the dominant cost?</summary>

At 10M watch hours/day and 1.8 GB per stream-hour, the platform serves 18 PB/day. At a committed $0.02/GB, that is about $360K/day, or roughly $130M/year. Storage and transcode are millions, not hundreds of millions. The architecture follows the egress bill.

</details>

<details>
<summary>Why is the long tail harder than the popular titles?</summary>

Popular titles justify edge caching, per-title encoding, and premium codecs. The 80% of titles with few views still need low startup latency and correct DRM, but cannot repay dedicated cache or a full ladder. The design must degrade gracefully: origin shield, cold transcode, and a minimum viable ladder.

</details>

<details>
<summary>What is the one sentence that captures the design?</summary>

*Encode for egress, cache the head, degrade the tail, and protect the keys.*

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Understand the watch volume, the egress bill, the encoding ladder, and why object storage plus CDN is the only sane shape.

### 1.1 Requirements: Separate Playback, Upload, and Live

**Functional**

| # | Requirement |
|---|---|
| F1 | Creators upload via resumable upload; viewers stream on demand |
| F2 | Adaptive bitrate playback across devices and networks |
| F3 | Multiple resolutions, codecs, audio tracks, and subtitles |
| F4 | Thumbnails, previews, and metadata |
| F5 | DRM for premium content; signed URLs for access control |
| F6 | Live streaming with under 10 s glass-to-glass latency |
| F7 | Resume playback across devices; watch history |
| F8 | Recommendations and search as integration points |

**Non-functional**

| # | Requirement | Target |
|---|---|---|
| NF1 | Playback start time | p95 < 1 s premium, < 2 s UGC |
| NF2 | Rebuffering ratio | < 0.5% of watch time |
| NF3 | Availability | 99.99% playback; 99.9% upload |
| NF4 | Egress scale | **18 PB/day average; 4.8 Tbps peak** |
| NF5 | Upload-to-playable | < 5 min for a 10-minute video, p95 |
| NF6 | Durability | 11 nines for source masters |
| NF7 | Cost | CDN egress is the dominant line item |
| NF8 | Global | < 150 ms to the nearest CDN PoP |

**Out of scope:** recommendation model internals, content moderation policy, ad insertion and SSAI, and billing and subscriptions.

> [!NOTE]
> **Interview lens:** Separate the **playback SLA** (startup and rebuffer), the **upload SLA** (upload-to-playable), and the **live SLA** (glass-to-glass). They stress different parts of the system.

### 1.2 The Arithmetic in 60 Seconds

**Traffic**

| Quantity | Calculation | Result |
|---|---|---:|
| DAU | Stated | **100M** |
| Watch time | 100M × 0.1 h | **10M hours/day** |
| Average concurrent | 10M / 24 | **~417,000 viewers** |
| Peak concurrent | 2.9× average | **1.2M** |
| Average bitrate | Mix of 1080p, 720p, mobile | **4 Mbps** |
| Peak egress | 1.2M × 4 Mbps | **4.8 Tbps** |
| Daily egress | 10M h × 1.8 GB/h | **18 PB/day** |
| Uploads | 1 hour per minute | **1,440 hours/day** |
| Source size | 2 GB per hour | **2.9 TB/day** |

**Storage**

| Quantity | Calculation | Result |
|---|---|---:|
| Source masters | 1,440 h × 2 GB | **2.9 TB/day ≈ 1 PB/year** |
| Transcoded renditions | ~1.5× source | **4.3 TB/day ≈ 1.6 PB/year** |
| Thumbnails and previews | ~5% of source | **~150 GB/day** |
| CDN cache | Hot 20% of catalog | **~200 TB across PoPs** |
| Total origin storage | Source + renditions | **~2.6 PB/year** |

**Encoding ladder**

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

**Cost model**

| Line item | Calculation | Result |
|---|---|---:|
| CDN egress | 18 PB/day × $0.02/GB | **~$360K/day ≈ $130M/year** |
| Storage | 2.6 PB/year × $0.02/GB-month | **~$52K/month ≈ $624K/year** |
| Transcode | 1,440 h/day × 3 vCPU-h per source-hour × $0.04 | **~$173/day ≈ $63K/year** |

<details>
<summary>Show the egress, storage, and concurrency derivations</summary>

**Why 18 PB/day**

```text
10M watch hours/day × 1.8 GB/hour = 18 PB/day
18 PB/day / 86,400 s ≈ 208 GB/s average
208 GB/s × 8 = 1.67 Tbps average
Peak = 1.2M viewers × 4 Mbps = 4.8 Tbps
```

**Why 2.6 PB/year**

```text
Source:    1,440 h/day × 2 GB = 2.88 TB/day ≈ 1.05 PB/year
Renditions: 1.5× source = 4.32 TB/day ≈ 1.58 PB/year
Total:     ≈ 2.6 PB/year before tiering and deduplication
```

**Why the average concurrency is 417K**

```text
10M watch hours/day ÷ 24 hours = 416,667 average concurrent viewers
Peak is 1.2M, about 2.9× the average, driven by evening viewing
```

**Why the cost is dominated by egress**

```text
Egress:   $360K/day × 365 ≈ $131M/year
Storage:  $52K/month × 12 ≈ $624K/year
Transcode: $173/day × 365 ≈ $63K/year
```

Egress is over 99% of the total. That is why codec efficiency and cache hit ratio are architecture, not optimization.

</details>

> [!TIP]
> **Anchor:** 10M watch hours/day is **18 PB/day** of egress at 1.8 GB per stream-hour. If a design decision does not reduce bytes, improve cache hit ratio, or protect revenue, it is not a principal-level video decision.

### 1.3 The Key Choice: Immutable Segments, Per-Title Ladder, CDN First

| Layer | Technology | Why |
|---|---|---|
| Source masters | S3 infrequent access | Durable, cheap, immutable |
| Transcoded segments | S3 + CDN origin | Object storage, HTTP range requests |
| CDN | Multi-CDN: Akamai, CloudFront, Fastly | Global edge, failover, price leverage |
| Metadata | PostgreSQL | Titles, rights, ownership |
| Playback manifests | S3 + CDN, generated at publish | Immutable per title and version |
| Viewing history | Cassandra / DynamoDB | High write volume, per-user time series |
| Analytics | ClickHouse / BigQuery | QoE and engagement queries |
| DRM licenses | Key service + KMS/HSM | Key isolation, rotation, audit |
| Search index | Elasticsearch | Metadata and caption search |
| Transcode job state | PostgreSQL + SQS/Kafka | Durable workflow, retries |

**Why object storage plus CDN?** Video segments are immutable, large, and read far more than written. Object storage gives 11-nines durability at low cost; a CDN gives global throughput at the edge. A file system or database would be a bottleneck and a cost disaster. The only mutable state is metadata, which lives in PostgreSQL.

**Per-title encoding:** a fixed ladder wastes bits on simple content such as slides and animation, and starves complex content such as sports and confetti. Analyze each title's complexity and choose a custom ladder that hits a target VMAF, such as 93, at the lowest bitrate. This typically saves 20–30% of storage and egress.

<details>
<summary>Show the data model</summary>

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

**S3 layout**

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

</details>

> [!IMPORTANT]
> Segments are immutable; manifests are versioned. That single decision removes cache invalidation as a failure mode. A new manifest gets a new key, and old segments never change.

### Predict Before You Scroll

> **Predict:** Why not store video segments in a database or a shared file system?

<details>
<summary>Reveal</summary>

Video is large, immutable, and read far more than written. A database adds transaction and connection overhead to multi-megabyte blobs, and a file system does not give global edge throughput or 11-nines durability at low cost. Object storage plus a CDN matches the access pattern: immutable objects, HTTP range requests, and edge caching.

</details>

### Checkpoint 2 — The Math

<details>
<summary>Why does the platform serve 18 PB/day but store only 2.6 PB/year?</summary>

Storage is the catalog; egress is the audience. A 2.6 PB catalog can be watched many times. The same bytes are served repeatedly from the edge, so daily egress is much larger than the stored corpus.

</details>

<details>
<summary>Why is peak egress 4.8 Tbps when the average is 1.7 Tbps?</summary>

Viewing is concentrated in the evening. Peak concurrency is 1.2M versus 417K average, about 2.9×, and bitrate is higher on larger screens. CDN capacity must be reserved for the peak, not the average.

</details>

<details>
<summary>Why does per-title encoding save 20–30%?</summary>

A fixed ladder spends the same bits on simple and complex content. Per-title analysis finds the lowest bitrate that hits the quality target for that specific title. Simple content drops sharply; complex content gets the bits it needs. The average bitrate falls without lowering perceived quality.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Draw the upload path, the transcode DAG, and the playback path, and know where the cost is.

### 2.1 Detailed Architecture

```mermaid
flowchart TD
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

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class UP,PLAY,CDN client
    class API,ORCH,CHUNK,WORK,PKG,THUMB,QC,LIC write
    class S3S,K1,META,S3V storage
```

**The ingest and processing pipeline is asynchronous; playback is edge-first.** The orchestrator owns the DAG and retries. The player never talks to the transcode system; it reads immutable manifests and segments from the CDN.

### 2.2 Upload and Transcode Path

| Step | What happens | Why |
|---|---|---|
| 1 | Creator `POST /v1/videos` with title, size, checksum, content type | Start a durable upload |
| 2 | API creates a row in `uploading` and returns presigned multipart URLs | Direct-to-S3, no upload through the API |
| 3 | Uploader splits the file into 8–64 MB parts, 4–8 concurrent | Parallel, resumable |
| 4 | On completion, client sends part ETags | API verifies checksum and marks `processing` |
| 5 | API publishes `TranscodeJob` to Kafka | Decouple upload from processing |
| 6 | Orchestrator builds a DAG: probe → chunk → render → package → QC → publish | Retry each stage independently |
| 7 | Chunker splits on GOP boundaries into 2–10 s chunks | Parallel renditions, cheap retries |
| 8 | Workers encode each `(chunk, rendition)` on spot instances | Cost-efficient, interruption-tolerant |
| 9 | Packager emits HLS master playlist and DASH MPD | Device compatibility |
| 10 | QC checks VMAF, loudness, corruption | Catch bad output before publish |
| 11 | Publish flips status to `ready` and writes the manifest key | Atomic playability |

> [!IMPORTANT]
> Upload and transcode are asynchronous. The creator gets a `202` and a processing ETA, not a blocked request. The playback path never waits for the pipeline.

### 2.3 Playback Path

| Step | What happens | Why |
|---|---|---|
| 1 | Player calls `GET /v1/videos/{id}/playback` | Get a signed manifest and renditions |
| 2 | API returns manifest URL, DRM license URL, tracks, expiry | Access control and device policy |
| 3 | Player fetches the master manifest from the CDN | Edge cache |
| 4 | ABR selects an initial rendition from throughput and device | Fast startup |
| 5 | Player requests 2–6 s segments, buffers 15–30 s | Smooth playback |
| 6 | ABR switches up or down with a 10 s cooldown | Avoid oscillation |
| 7 | QoE telemetry is batched to analytics | Startup, rebuffer, bitrate, PoP |

**ABR policy:**

```text
if buffer < 5 s:   drop to the lowest rendition that can sustain playback
if buffer > 20 s:  step up if measured throughput > 1.3× next bitrate
else:              hold; avoid oscillation with a 10 s cooldown
```

**Startup:** begin at 360p or 720p, not the highest rendition, to reduce time-to-first-frame, then ramp up within 10 seconds. Premium titles can pre-warm the first segments at the edge based on viewing history.

> [!TIP]
> The player's job is to hide variability, not to maximize bitrate. A stable 720p stream beats a 1080p stream that rebuffers every 30 seconds.

### 2.4 APIs

#### Create upload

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

#### Complete upload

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

#### Playback

```http
GET /v1/videos/{video_id}/playback
Authorization: Bearer <viewer-token>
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

**Errors:** `403` geo-blocked or not entitled, `404` not found, `410` removed, `451` legal block, `503` with `Retry-After` during a regional capacity shortage.

#### Progress, history, and live

```http
PUT /v1/users/me/progress/{video_id}   { "position_ms": 420000 }
GET /v1/users/me/history?limit=50
POST /v1/live/streams                   { "title": "...", "latency_mode": "low|standard" }
```

The live endpoint returns an RTMP or SRT ingest URL and stream key. The player uses the same manifest API with a live manifest.

<details>
<summary>Show the error and access contract</summary>

| Status | Meaning | Client action |
|---|---|---|
| `403 GEO_BLOCKED` | Region not licensed | Show an unavailable message |
| `403 NOT_ENTITLED` | Subscription or rental missing | Offer an upgrade or rental |
| `410 REMOVED` | Title removed | Remove from history and recommendations |
| `451 LEGAL_BLOCK` | Legal takedown | Show a neutral unavailable message |
| `503 CAPACITY` | Regional CDN or license shortage | Retry with `Retry-After` |

Manifest and license tokens are short-lived, typically five minutes. The license token is bound to user, device, and video. Never log key material.

</details>

### Choose the Codec

> **Question:** You are encoding a 4K premium title with a large, repeat-viewing audience. Which codec strategy gives the best egress ROI?

| Option | Strategy |
|---|---|
| **A** | H.264 only, because every device supports it |
| **B** | AV1 only, because it has the best compression |
| **C** | H.264 baseline plus HEVC or AV1 for capable devices, chosen by ROI |
| **D** | VP9 only, because it is royalty-free |

<details>
<summary>Reveal the answer</summary>

**C.** H.264 is the universal baseline. HEVC and AV1 save 30–50% of egress on capable devices, but encode cost and device support vary. For a 4K title with a large audience, the egress savings repay the extra encode cost. For the long tail, they may not. Codec choice is a per-title ROI calculation, not a purity decision.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Draw the upload-to-playable path from memory. Where does the creator wait?</summary>

Uploader → presigned multipart → S3 master → Kafka job → orchestrator → chunk → render → package → QC → publish → manifest and segments on S3/CDN.

The creator waits only for the upload and the `202`. Transcoding is asynchronous, with a processing ETA. The video becomes playable at the atomic status flip.

</details>

<details>
<summary>Why chunk before transcoding?</summary>

A two-hour 4K video encoded as one job takes hours and cannot be retried cheaply. Chunking on GOP boundaries enables parallel rendition encoding and incremental retries. A spot preemption loses one chunk, not the whole title.

</details>

<details>
<summary>Why are segments immutable but manifests versioned?</summary>

Segments never change once encoded, so they can be cached forever with an immutable header. A manifest may change when renditions or rights change, so it gets a new versioned key. This avoids cache purges and partial-manifest failures.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Survive the follow-up questions. Each subsection is a cost or correctness decision, not a media-format lecture.

### 3.1 The Transcoding Pipeline

**Why chunk?** A two-hour 4K video encoded as one job takes hours and cannot be retried cheaply. Chunking into GOP-aligned segments enables parallelism and incremental retries. The constraint: chunks must start on keyframes, and the encoder must not reset rate control at boundaries, or quality visibly pulses. Use closed GOPs with a fixed keyframe interval of 2 seconds and carry encoder state where possible; otherwise overlap one GOP and discard the overlap.

**Parallelism math:**

```text
1 hour of 1080p source, 6 renditions:
  Single-threaded x264 medium: ~2× realtime per rendition
  Total serial: 6 × 30 min = 3 hours
  With 60 chunks × 6 renditions = 360 tasks on 100 workers: ~4 minutes
```

**Spot instances:** transcoding is interruption-tolerant because each chunk is idempotent. Use 80% spot and 20% on-demand, checkpoint completed chunks to S3, and requeue interrupted tasks. Savings are 60–70% of compute cost.

**Codec choice:**

| Codec | Compression vs H.264 | Encode cost | Decode support | Use |
|---|---:|---:|---|---|
| H.264 | 1× | 1× | Universal | Baseline, all devices |
| VP9 | ~1.3× | 2–3× | Broad: WebM, Android | Web and Android, save egress |
| HEVC/H.265 | ~1.4× | 3–5× | Apple, modern devices, patent licensing | Apple ecosystem, 4K |
| AV1 | ~1.5–2× | 10–30× and improving | Newer devices, software decode | Premium catalog, 4K, long tail |

**Decision:** encode H.264 for the baseline ladder; add VP9 for web and Android and HEVC for Apple at 1080p and above; use AV1 only for top-viewed catalog titles where the egress savings repay the encode cost. This is a per-title ROI calculation.

**Per-title encoding:** run a complexity analysis on motion, texture, and grain, and choose bitrate points that hit VMAF 93 at the lowest bitrate. Store the custom ladder in the renditions table. For a 100-hour catalog, the savings are material; for a long-tail title watched once, the analysis cost may exceed the egress savings, so cap it to titles with more than 1,000 predicted views.

> [!WARNING]
> Encoding AV1 for the entire catalog is a cost mistake, not a quality strategy. The encode cost is 10–30× H.264, and the long tail may never repay it. Apply premium codecs where the audience justifies them.

### 3.2 CDN and Adaptive Bitrate

**Cache hierarchy:**

```text
Player → nearest CDN PoP (95–99% hit) → regional origin shield (80–95% hit)
       → S3 origin (single-digit requests/s per popular title)
```

**Cache keys:** `/{video_id}/{rendition}/{segment}.m4s`. Segments are immutable, so set `Cache-Control: public, max-age=31536000, immutable`. Manifests are also immutable once published; a new version gets a new key, such as `master.v2.m3u8`, to avoid purge storms.

**Cache hit ratio:** the long tail is the challenge. 20% of titles get 80% of views, but the remaining 80% still need to be served. Strategies:

1. **Origin shield** per region to collapse misses.
2. **Prefetch** the first two segments of the next likely title during idle time.
3. **Tiered cache** at the PoP: SSD for hot, disk for warm.
4. **Request coalescing** at the shield so 1,000 simultaneous misses become one origin fetch.

**ABR algorithm:** throughput-based ABR estimates bandwidth from segment download speed but reacts late. Buffer-based ABR chooses the rendition that keeps the buffer above a threshold and is more stable. Production players use a hybrid, as shown in Level 2.

**Multi-CDN:** route by real-time QoE such as rebuffer rate and startup time per PoP, not by static DNS. A client-side or edge-side load balancer shifts traffic away from a degraded CDN within 30 seconds. Keep 10–20% of traffic on the secondary CDN at all times so failover is warm, not cold.

> [!NOTE]
> **Interview lens:** A CDN is not a commodity pipe. The origin shield, cache key design, and QoE-based steering are the difference between a 95% hit ratio and a 70% one, and that difference is the egress bill.

### 3.3 DRM and Content Protection

| Layer | Mechanism |
|---|---|
| Transport | TLS 1.3, signed URLs with short TTL |
| Encryption | AES-128 or CENC common encryption per segment |
| Key management | KMS/HSM; keys never leave the license service |
| License | Widevine for Android and Chrome, FairPlay for Apple, PlayReady for Windows and Xbox |
| Policy | Rental window, geo-block, output protection such as HDCP, concurrent streams |
| Watermarking | Forensic, per-user, for premium pre-release content |
| Token binding | License token bound to user, device, and video |

**Key rotation:** rotate content keys per title or per session for premium content. A leaked key should expose one title, not the catalog. Store key IDs in the manifest with `#EXT-X-KEY`, and never log key material.

**The hard part is not cryptography; it is device diversity.** FairPlay requires Apple certification. Widevine has security levels L1, L2, and L3 that determine whether 4K is allowed. PlayReady has different policies per device. The license service must return a policy that matches the device's robustness, or playback fails with an opaque error. Test matrix: iOS Safari, Android Chrome, Android app, Smart TV, Xbox, desktop browsers.

> [!CAUTION]
> A single DRM policy for every device is a support-ticket generator. The license service must understand device robustness, or it will either block capable devices or allow content on devices that cannot protect it.

### 3.4 Live Streaming

Live is a different latency and durability trade-off:

| Mode | Latency | Protocol | Use |
|---|---:|---|---|
| Standard HLS | 15–30 s | HLS/DASH segments | Large events, scale |
| Low-latency HLS | 3–6 s | LL-HLS, partial segments | Sports, auctions |
| WebRTC | < 1 s | SRTP, SFU | Interactive, meetings |

**Ingest:** RTMP or SRT to an ingest PoP; transcode to the ladder; package into 2-second segments, or 200 ms parts for LL-HLS; push to the CDN. The DVR window is stored as VOD segments for replay.

**Failure handling:** if the ingest drops, hold the last frame and show a slate; reconnect automatically within 5 seconds. A live stream that ends unexpectedly must transition to a clear "stream ended" state, not an infinite spinner.

**Scale:** a major event can draw 10M concurrent viewers. Pre-provision CDN capacity, use a single origin shield per region, and test with a canary stream 24 hours before. Autoscaling CDN capacity is not instant; capacity must be reserved.

> [!IMPORTANT]
> Live capacity is reserved, not autoscaled. A viral event does not give the CDN time to add PoPs. The principal-level answer is pre-provisioning and a canary stream, not a hope that autoscaling reacts.

### 3.5 Storage Tiering and Lifecycle

```text
Hot (0–30 days):      S3 Standard, CDN-cached, all renditions
Warm (30–365 days):   S3 Infrequent Access, popular renditions only
Cold (1–5 years):     S3 Glacier Instant Retrieval, source + 720p
Archive (> 5 years):  S3 Glacier Deep Archive, source only
```

**Delete the ladder for unviewed titles:** if a video has fewer than 10 views in 90 days, keep only 720p and the source; regenerate other renditions on demand. A cold transcode takes minutes but is rare. This cuts storage by 40–60% for long-tail catalogs.

**Deduplication:** identical source files with the same checksum are stored once; the video row references the master. This is common with re-uploads and test content.

### Debug the Design

> **Scenario:** A candidate sets `Cache-Control: max-age=60` on every segment and purges the CDN whenever a manifest changes. They store all renditions in S3 Standard forever. What breaks?

<details>
<summary>Reveal the bugs</summary>

Three problems. First, short TTLs destroy the cache hit ratio, so the origin and egress bill explode. Segments are immutable and should be cached for a year. Second, purging on manifest changes creates purge storms and cold caches; manifests should be versioned with new keys. Third, keeping every rendition in hot storage ignores the long tail; tier the catalog and delete unused ladders. The fix is immutable segments, versioned manifests, origin shielding, and lifecycle tiering.

</details>

### Interviewer Interrupt

> **Interviewer:** "Cut CDN cost by 30%. What do you do, in order?"

<details>
<summary>Model answer</summary>

First, migrate the top 20% of the catalog to AV1 or HEVC where device support allows. Second, apply per-title encoding to remove wasted bits. Third, improve the cache hit ratio with an origin shield and prefetch. Fourth, negotiate committed-use pricing across multiple CDNs. Fifth, cap the default mobile rendition at 720p for small screens. Measure each change against rebuffer rate, not just cost.

</details>

### Decision Fork: AV1 for the Whole Catalog or the Head?

> **Choose:** Your catalog has 2M titles. Do you encode everything in AV1 to maximize compression?

<details>
<summary>Reveal the recommendation</summary>

Encode AV1 only for titles with enough predicted views to repay the 10–30× encode cost. The long tail should stay on H.264 and 720p, with cold transcode on demand. The head gets the premium codecs; the tail gets a minimum viable ladder. This is an ROI decision, not a codec purity decision.

</details>

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why is chunked transcoding safe on spot instances?</summary>

Each chunk is idempotent, keyed by `(video_id, rendition, chunk_index)`. A preemption loses only the in-flight chunk; completed chunks are checkpointed to S3. The orchestrator requeues the lost task. That makes 80% spot usage safe.

</details>

<details>
<summary>Why is a 95% CDN hit ratio worth more than a 10% transcode optimization?</summary>

Egress is over 95% of cost. A 10% transcode saving is tiny; a few points of cache hit ratio change the origin egress bill directly. The economics decide where to optimize.

</details>

<details>
<summary>Why is DRM device-specific?</summary>

Widevine security levels, FairPlay certification, and PlayReady policies differ by device. A license policy that ignores robustness either blocks capable devices or allows content on devices that cannot protect it. The license service must match policy to device.

</details>

<details>
<summary>Why is live capacity reserved instead of autoscaled?</summary>

A major event can draw 10M concurrent viewers in minutes. CDN capacity cannot be provisioned instantly, so the design reserves capacity, uses a single origin shield per region, and validates with a canary stream 24 hours before.

</details>

---

## Failure Modes: What the User Sees

### Bottleneck Ranking

| Rank | Component | Limit | Mitigation |
|---|---|---|---|
| 1 | CDN egress | 4.8 Tbps peak; cost | Multi-CDN, better codecs, per-title encoding, hit ratio |
| 2 | Transcode backlog | 1,440 hours/day uploads | Spot autoscaling, priority queue, chunk parallelism |
| 3 | Origin and storage | 50 PB/day peak reads | Origin shield, immutable keys, tiered storage |
| 4 | DRM license service | 1.2M concurrent viewers | Stateless workers, key cache, HSM throughput |
| 5 | Metadata DB | Playback lookups | Redis cache, read replicas, CDN manifests |
| 6 | Upload ingest | 2.9 TB/day | Multipart parallel upload, presigned URLs, resumability |

### Failure Modes

| Failure | Impact | Detection | Behavior | User sees |
|---|---|---|---|---|
| CDN PoP outage | Viewers in a region rebuffer | QoE, PoP health | Multi-CDN steering within 30 s; DNS TTL 30 s; player retries | A brief quality drop, then recovery |
| Origin S3 outage | Cache misses fail | Origin errors | Serve cached segments; origin shield; lower renditions | Playback continues if cached |
| Transcode backlog | New videos not playable | Queue depth | Priority queue for premium; autoscale spot; processing ETA | "Processing" longer |
| Worker preemption | One chunk lost | Task retry | Idempotent retry; only in-flight chunk lost | No visible effect |
| DRM license failure | Playback blocked | License errors | Fallback license server; clear error; never unencrypted premium | An error, not a leak |
| Corrupt upload | Transcode fails | Probe and QC | Reject early; actionable creator error | Re-upload prompt |
| Manifest bug | Widespread playback failure | Canary, QoE | Canary 1% of titles; rollback; previous version | Some titles fail briefly |
| Live ingest drop | Stream freezes | Ingest health | Slate, auto-reconnect within 5 s, creator alert | A slate, then resume |
| Hot title overload | One title saturates a PoP | Per-title QoE | Pre-warm, request coalescing, dedicated capacity | A short startup delay |

### Consistency Per Operation

| Operation | Consistency | Rationale |
|---|---|---|
| Publish video | Strong status flip | A video is either playable or not |
| Manifest update | Immutable version | No partial manifests |
| View progress | Eventual, last-write-wins | Cross-device resume tolerates lag |
| DRM entitlement | Strong at license time | Rights enforcement |
| Analytics | Eventual | QoE dashboards can lag |

### Degraded Modes

1. **Lower-bitrate mode:** if the CDN is congested, cap the ladder at 720p and reduce egress.
2. **Static manifest mode:** if metadata is down, serve the last published manifest from the CDN.
3. **Transcode pause:** under cost pressure, pause non-premium transcodes and process only the first 720p rendition so new videos are playable.
4. **Live-to-VOD fallback:** if low-latency packaging fails, fall back to standard HLS with higher latency.

---

## At 10× Scale

At 1B DAU and 100M watch hours/day:

| Bottleneck | Symptom | Fix |
|---|---|---|
| CDN egress | 180 PB/day, 48 Tbps peak | Committed multi-CDN capacity; AV1/HEVC on the head; per-title encoding |
| Origin reads | 500 PB/day peak | More origin shields; regional packaging; immutable cache keys |
| Transcode | 14,400 hours/day uploads | Larger spot fleet; priority queues; parallel chunking |
| Storage | 26 PB/year | Tiering; delete unused ladders; deduplicate sources |
| DRM | 12M concurrent licenses | Stateless license workers; key cache; HSM scale-out |
| Metadata | 10× playback lookups | Redis, read replicas, edge manifests |
| Live | 100M concurrent viewers | Reserved CDN capacity; regional shields; canary events |

> [!IMPORTANT]
> At 10×, the first bottleneck is **CDN egress and reserved capacity**, not transcode. The second is **origin reads** for the long tail. Principal candidates name the bandwidth economics before the compute.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| One 1080p file for every viewer | Wastes egress on small screens and weak networks | Per-title ladder plus ABR |
| Fixed ladder for all content | Wastes bits on simple content, starves complex content | Per-title VMAF analysis |
| Store video in a database | Blob overhead, no edge throughput | Object storage plus CDN |
| Mutable segment URLs | Purge storms, cold caches | Immutable segments, versioned manifests |
| Cache the entire catalog at every PoP | Cost with no hit-ratio benefit | Cache the head; origin shield the tail |
| One DRM policy for all devices | Blocks capable devices or leaks to weak ones | Per-device robustness policy |
| Autoscale CDN for a live event | Capacity is not instant | Reserve capacity and canary |
| AV1 for the whole catalog | Encode cost exceeds egress savings | AV1 for top-viewed titles only |
| Keep every rendition hot forever | Storage cost grows with the long tail | Lifecycle tiering; delete unused ladders |
| Optimize transcode before egress | Egress is the dominant cost | Optimize bytes and cache hit ratio first |

### Spot the Mistake

> A candidate says: "Serve every viewer the 4K rendition and let ABR step down if the network is slow. Storage is already paid for, so the extra bytes are free." What is wrong?

<details>
<summary>Answer</summary>

The bytes are not free. Renditions are paid for once at storage; they are paid for again on **every** view as egress. Serving 4K at 16 Mbps instead of 720p at 2.5 Mbps multiplies egress by 6.4× for the same watch time, which turns $131M/year into roughly $840M/year.

ABR is a safety net for network variability, not a cost control. The default ladder must match the screen: a phone does not need 4K, and the CDN bill does not care that the file already exists.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Immutable segments, versioned manifests | Mutable URLs plus purge | Eliminates cache invalidation and purge storms | The CDN cannot honor long TTLs |
| Per-title encoding | Fixed ladder | 20–30% storage and egress savings | Analysis cost exceeds savings for the tail |
| H.264 baseline plus selective HEVC/AV1 | One codec for all | Device coverage plus egress ROI | A universal codec with free licensing emerges |
| Chunked transcode on spot | Monolithic jobs on reserved | Parallelism and cheap retries | Spot preemption becomes too frequent |
| Multi-CDN with QoE steering | Single CDN | Failover and price leverage | One CDN offers better QoE at lower cost |
| Origin shield | Direct origin fetches | Collapses misses and protects S3 | The catalog is tiny and fully edge-cached |
| Per-device DRM policy | One policy | Correctness and device coverage | A single DRM standard dominates |
| Reserved live capacity | Autoscaling | Capacity is not instant | The platform can provision in seconds |
| Tiered storage and ladder deletion | Keep everything hot | Cuts long-tail storage 40–60% | Storage becomes free |
| 720p default on small screens | Highest rendition | Saves egress with no perceived loss | Devices and networks improve uniformly |

---

## The 45-Minute Whiteboard Drill

| Minutes | What to do | What the interviewer is watching |
|---|---|---|
| 0–5 | Clarify requirements and scale | Do you separate playback, upload, and live? |
| 5–10 | Estimate watch time, egress, storage | Can you do the 18 PB/day math? |
| 10–20 | Draw the upload, transcode, and playback paths | Is the data plane immutable? |
| 20–30 | Deep dive: encoding ladder and codecs | Do you optimize for egress ROI? |
| 30–38 | Deep dive: CDN, ABR, DRM, live | Can you handle the long tail and devices? |
| 38–43 | Failure modes, storage tiering, cost | Do you know what the user sees? |
| 43–45 | Summarize and state trade-offs | Can you compress the design into one minute? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Requirements | Misses scale | States QPS and SLAs | Separates playback, upload, live, and cost |
| Design | Player-only diagram | Correct ingest and playback paths | Explains immutable segments and origin shield |
| Depth | One ladder for all | Per-title ladder | Codec ROI, DRM device matrix, live capacity |
| Communication | Jumps to ffmpeg | Structured | Leads with "egress is the business" |

<details>
<summary>Show the model whiteboard outline</summary>

1. **Frame:** "Video is a CDN business with a control plane. Egress is the cost."
2. **Scale:** 100M DAU, 10M watch hours/day, 18 PB/day, 4.8 Tbps peak, 1,440 upload hours/day.
3. **Ingest:** resumable multipart to S3; Kafka job; chunked transcode on spot.
4. **Packaging:** per-title ladder; H.264 baseline; HEVC/AV1 for the head; immutable HLS/DASH.
5. **Serving:** multi-CDN, origin shield, immutable cache keys, ABR with buffer plus throughput.
6. **DRM:** CENC, KMS/HSM, per-device policy, short-lived tokens, watermarking.
7. **Live:** reserved capacity, LL-HLS or WebRTC, slate and reconnect.
8. **Storage:** hot, warm, cold, archive; delete unused ladders.
9. **Cost:** codecs, per-title, cache hit ratio, committed pricing.
10. **Close:** "Encode for egress, cache the head, degrade the tail, protect the keys."

</details>

---

## Interview Simulator

Answer each question out loud before opening the model answer.

### Q1. How do you decide the encoding ladder?

<details>
<summary>Model answer</summary>

Start from device capabilities and network distribution, then run per-title complexity analysis to find the bitrate that hits VMAF 93 for each resolution. Cap the ladder at 4K only for titles with enough 4K-capable viewers to justify the storage and egress. Measure the actual rebuffer rate and bitrate distribution, and adjust quarterly.

**What earns the point:** tying the ladder to devices, quality target, and egress ROI.

</details>

### Q2. How do you handle a viral video that gets 100M views in a day?

<details>
<summary>Model answer</summary>

Pre-warm the first segments at the edge when view velocity crosses a threshold, use request coalescing at the origin shield, and dedicate CDN capacity. The manifest is immutable, so there is no purge. If the title is live, reserve capacity in advance; autoscaling CDN is not instantaneous.

**What earns the point:** pre-warming and request coalescing, not "the CDN scales automatically."

</details>

### Q3. How do you prevent someone from downloading a DRM-protected video?

<details>
<summary>Model answer</summary>

You cannot prevent a determined attacker with a compromised device; you raise the cost. Use CENC encryption, hardware-backed DRM such as Widevine L1 or FairPlay, HDCP for output, short-lived license tokens bound to the device, and forensic watermarking for pre-release content. Detect and revoke abnormal concurrent streams.

**What earns the point:** acknowledging the limit and naming the layered defenses.

</details>

### Q4. How would you cut CDN cost by 30%?

<details>
<summary>Model answer</summary>

In order: migrate the top 20% of the catalog to AV1 or HEVC where device support allows; apply per-title encoding to remove wasted bits; improve cache hit ratio with an origin shield and prefetch; negotiate committed-use pricing across multiple CDNs; cap the default mobile rendition at 720p for small screens. Measure each change against rebuffer rate, not just cost.

**What earns the point:** ordering by impact and preserving QoE as a guardrail.

</details>

### Q5. What is the hardest part of this system?

<details>
<summary>Model answer</summary>

The long tail. Popular titles are easy: cache them everywhere. The 80% of titles with few views still need low startup latency and correct DRM, but cannot justify dedicated cache or premium encoding. The design must degrade gracefully: origin shield, cold transcode, and a minimum viable ladder.

**What earns the point:** naming the long tail rather than the player or the codec.

</details>

### Q6. How do you test playback quality before a release?

<details>
<summary>Model answer</summary>

A device lab with real hardware across iOS, Android, TV, and browsers; network emulation for 3G, loss, and latency; automated playback tests measuring startup, rebuffer, and ABR switches; canary releases to 1% of traffic with QoE guardrails; and a synthetic monitor that plays a known title from each region every minute.

**What earns the point:** device diversity plus QoE guardrails, not just unit tests.

</details>

---

## Flashcards

<details>
<summary>Why is egress the dominant cost?</summary>

10M watch hours/day at 1.8 GB per stream-hour is 18 PB/day. At $0.02/GB, that is about $360K/day. Storage and transcode are millions per year; egress is hundreds of millions.
</details>

<details>
<summary>Why object storage plus CDN?</summary>

Segments are immutable, large, and read far more than written. Object storage gives durable, cheap blobs; the CDN gives global edge throughput. A database or file system adds overhead and cannot match the access pattern.
</details>

<details>
<summary>Why immutable segments and versioned manifests?</summary>

Segments never change, so they can be cached for a year. Manifests change, so a new version gets a new key. This eliminates purge storms and partial-manifest failures.
</details>

<details>
<summary>Why chunk before transcoding?</summary>

A monolithic 4K job takes hours and cannot be retried cheaply. GOP-aligned chunks enable parallel rendition encoding and idempotent retries; a spot preemption loses one chunk.
</details>

<details>
<summary>What does per-title encoding do?</summary>

It analyzes each title's complexity and chooses the lowest bitrate that hits a quality target, such as VMAF 93. It saves 20–30% of storage and egress versus a fixed ladder.
</details>

<details>
<summary>When do you use AV1?</summary>

Only for top-viewed titles where the egress savings repay the 10–30× encode cost. The long tail stays on H.264 and a minimum ladder.
</details>

<details>
<summary>What is an origin shield?</summary>

A regional cache between the PoPs and S3 that collapses misses. It turns many simultaneous misses into one origin fetch and protects the origin during a viral event.
</details>

<details>
<summary>How does ABR choose a rendition?</summary>

A hybrid of buffer level and measured throughput. Below 5 s of buffer, drop to the lowest sustainable rendition; above 20 s, step up only if throughput exceeds 1.3× the next bitrate; otherwise hold with a cooldown.
</details>

<details>
<summary>Why is DRM device-specific?</summary>

Widevine security levels, FairPlay certification, and PlayReady policies differ by device. The license service must match policy to device robustness or playback fails or content is under-protected.
</details>

<details>
<summary>Why is live capacity reserved?</summary>

A major event can draw 10M viewers in minutes. CDN capacity cannot be provisioned instantly, so the design reserves capacity, uses a regional origin shield, and validates with a canary stream.
</details>

<details>
<summary>What is the long-tail strategy?</summary>

Cache the head aggressively; origin-shield the tail. Keep a minimum ladder for unviewed titles, cold-transcode on demand, and tier storage. Delete unused renditions after 90 days.
</details>

<details>
<summary>What is the first bottleneck at 10×?</summary>

CDN egress and reserved capacity, then origin reads for the long tail. Bandwidth economics break before transcode compute.
</details>

<details>
<summary>What is the one-sentence summary?</summary>

Encode for egress, cache the head, degrade the tail, and protect the keys.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Watch time | 10M hours/day | **18 PB/day egress** |
| Peak | 1.2M concurrent × 4 Mbps | **4.8 Tbps** |
| Uploads | 1 hour/minute | **1,440 h/day, 2.9 TB/day** |
| Storage | Source + 1.5× renditions | **2.6 PB/year** |
| Ladder | Per-title, VMAF 93 | **20–30% savings** |
| Codecs | H.264 baseline, HEVC/AV1 head | **ROI per title** |
| Cache | Immutable segments, versioned manifests | **95–99% PoP hit** |
| DRM | CENC, KMS/HSM, per-device policy | **Keys never leave** |
| Live | Reserved capacity, LL-HLS/WebRTC | **3–30 s latency** |
| 10× | Egress, then origin | **Name the order** |

**The one sentence:** *Encode for egress, cache the head, degrade the tail, and protect the keys.*

---

## Glossary

| Term | Meaning |
|---|---|
| **ABR** | Adaptive bitrate; the player switches renditions based on network and buffer |
| **VMAF** | Video Multimethod Assessment Fusion; a perceptual quality metric |
| **GOP** | Group of pictures; the keyframe interval used for chunk boundaries |
| **CMAF** | Common Media Application Format; shared segments for HLS and DASH |
| **CENC** | Common Encryption; one encrypted segment decryptable by multiple DRM systems |
| **Origin shield** | A regional cache that collapses PoP misses before they reach S3 |
| **Per-title encoding** | A custom bitrate ladder chosen for each title's complexity |
| **LL-HLS** | Low-latency HLS using partial segments |
| **Egress** | Bytes served out of the CDN to viewers; the dominant cost |
| **Cold transcode** | Regenerating a rendition on demand from the source master |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why is egress the business?</summary>

At 10M watch hours/day, the platform serves 18 PB/day. At committed CDN pricing, that is about $360K/day, over 95% of total cost. Codec choice, per-title encoding, and cache hit ratio change the bill directly.

</details>

<details>
<summary>2. Why immutable segments and versioned manifests?</summary>

Segments never change, so they can be cached forever. Manifests change, so a new version gets a new key. This removes purge storms and partial-manifest failures from the design.

</details>

<details>
<summary>3. How does the long tail change the design?</summary>

The head justifies edge caching and premium codecs; the tail does not. Use an origin shield, a minimum ladder, cold transcode, and storage tiering. The tail must be cheap and still correct.

</details>

<details>
<summary>4. Why is DRM a device problem, not a crypto problem?</summary>

Widevine levels, FairPlay certification, and PlayReady policies differ by device. The license service must match policy to robustness, or playback fails or content is under-protected.

</details>

<details>
<summary>5. What breaks first at 10×?</summary>

CDN egress and reserved capacity, then origin reads for the long tail. Bandwidth breaks before transcode compute.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **100M DAU**, **10M watch hours/day**.
2. **18 PB/day** egress; **4.8 Tbps** peak.
3. **1,440 upload hours/day**; **2.9 TB/day** source.
4. **2.6 PB/year** origin storage.
5. **~$360K/day** egress at $0.02/GB.
6. **VMAF 93** target; **20–30%** per-title savings.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the flow
- [ ] 3 — I can draw the design
- [ ] 4 — I can defend the trade-offs
- [ ] 5 — I can handle the follow-ups

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the 45-minute drill without notes.

---

## Related

- [News feed](news-feed.md) — recommendation candidate generation
- [Notification platform](notification-platform.md) — delivery fanout
- [RAG system HLD](../../AI/ai-architecture/rag-system-hld.md) — embedding-based recommendations
- [Rate limiter](rate-limiter.md) — edge admission control and abuse
- [Kafka deep dive](../../technologies/kafka/README.md) — transcode job queues
- [PostgreSQL deep dive](../../technologies/postgresql/README.md) — metadata and rights
- [ClickHouse deep dive](../../technologies/clickhouse/README.md) — QoE and engagement analytics

---

*Calibrated to: Principal Engineer interview at YouTube / Netflix / Disney+ — 100M+ DAU, real egress and long-tail economics, no single point of failure.*
