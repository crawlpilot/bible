"""Drill 5 — Concurrent web crawler.

Level 1: BFS crawl from a start URL, same host only, no duplicates
Level 2: concurrency with asyncio, bounded by max_concurrency
Level 3: max_depth and max_pages limits; failed fetches are recorded, not fatal
Level 4: per-host politeness: at most N in-flight requests per host

Design notes
- The fetcher is injected (`async (url) -> list[str]`), so tests use a fake
  graph and the interview never depends on the network.
- Workers pull from an asyncio.Queue. `seen` is updated *before* enqueueing,
  so a URL is never scheduled twice. That is the classic bug to call out.
- Termination: queue.join() returns when every enqueued item has had
  task_done() called, then workers are cancelled.
- Threads vs asyncio: crawling is I/O-bound, so asyncio gives thousands of
  in-flight requests on one core. Parsing at scale moves to a process pool.
"""
from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Awaitable, Callable
from urllib.parse import urldefrag, urljoin, urlparse

Fetcher = Callable[[str], Awaitable[list[str]]]


def normalize(base: str, link: str) -> str:
    url, _ = urldefrag(urljoin(base, link))
    return url.rstrip("/") or url


@dataclass
class CrawlResult:
    visited: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    peak_concurrency: int = 0


async def crawl(
    start: str,
    fetch: Fetcher,
    max_concurrency: int = 10,
    max_depth: int = 10,
    max_pages: int = 1000,
    per_host_limit: int = 2,
) -> CrawlResult:
    host = urlparse(start).netloc
    start = normalize(start, start)
    result = CrawlResult()
    seen = {start}
    queue: asyncio.Queue[tuple[str, int]] = asyncio.Queue()
    queue.put_nowait((start, 0))
    host_sems: dict[str, asyncio.Semaphore] = defaultdict(
        lambda: asyncio.Semaphore(per_host_limit)
    )
    in_flight = 0

    async def worker() -> None:
        nonlocal in_flight
        while True:
            url, depth = await queue.get()
            try:
                if len(result.visited) >= max_pages:
                    continue
                result.visited.append(url)
                async with host_sems[urlparse(url).netloc]:
                    in_flight += 1
                    result.peak_concurrency = max(result.peak_concurrency, in_flight)
                    try:
                        links = await fetch(url)
                    finally:
                        in_flight -= 1
                if depth >= max_depth:
                    continue
                for link in links:
                    nxt = normalize(url, link)
                    if urlparse(nxt).netloc != host or nxt in seen:
                        continue
                    seen.add(nxt)
                    queue.put_nowait((nxt, depth + 1))
            except Exception as exc:  # one bad page must not stop the crawl
                result.failed[url] = repr(exc)
            finally:
                queue.task_done()

    workers = [asyncio.create_task(worker()) for _ in range(max_concurrency)]
    await queue.join()
    for w in workers:
        w.cancel()
    await asyncio.gather(*workers, return_exceptions=True)
    return result
