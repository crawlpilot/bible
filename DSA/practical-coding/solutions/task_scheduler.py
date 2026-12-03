"""Drill 6 — Dependency-aware task scheduler.

Level 1: given tasks and dependencies, return a valid execution order or raise
         on a cycle (Kahn's algorithm; report the tasks in the cycle)
Level 2: run tasks with up to `workers` in parallel; return the start order
Level 3: retries with a per-task max_attempts; a task that exhausts retries
         fails, and everything downstream of it is marked skipped, not run
Level 4: priorities: among ready tasks, higher priority starts first

Design notes
- In-degree map + ready heap ordered by (-priority, name) gives deterministic
  output, which makes the tests stable and the interviewer happy.
- Execution is asyncio with a semaphore. Each task is an injected coroutine
  factory, so the scheduler never knows what a task does.
- Failure propagation is a BFS over the reverse graph from the failed task.
"""
from __future__ import annotations

import asyncio
import heapq
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Awaitable, Callable


class CycleError(ValueError):
    def __init__(self, nodes: set[str]) -> None:
        super().__init__(f"cycle among: {sorted(nodes)}")
        self.nodes = nodes


@dataclass
class Task:
    name: str
    run: Callable[[], Awaitable[None]]
    deps: list[str] = field(default_factory=list)
    priority: int = 0
    max_attempts: int = 1


@dataclass
class RunReport:
    start_order: list[str] = field(default_factory=list)
    succeeded: set[str] = field(default_factory=set)
    failed: dict[str, str] = field(default_factory=dict)
    skipped: set[str] = field(default_factory=set)
    attempts: dict[str, int] = field(default_factory=lambda: defaultdict(int))


def topo_order(tasks: dict[str, Task]) -> list[str]:
    indeg, children = _graph(tasks)
    ready = [(-tasks[n].priority, n) for n, d in indeg.items() if d == 0]
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        _, n = heapq.heappop(ready)
        order.append(n)
        for c in children[n]:
            indeg[c] -= 1
            if indeg[c] == 0:
                heapq.heappush(ready, (-tasks[c].priority, c))
    if len(order) != len(tasks):
        raise CycleError({n for n, d in indeg.items() if d > 0})
    return order


def _graph(tasks: dict[str, Task]) -> tuple[dict[str, int], dict[str, list[str]]]:
    indeg = {n: 0 for n in tasks}
    children: dict[str, list[str]] = defaultdict(list)
    for t in tasks.values():
        for d in t.deps:
            if d not in tasks:
                raise KeyError(f"{t.name} depends on unknown task {d}")
            indeg[t.name] += 1
            children[d].append(t.name)
    return indeg, children


async def run_all(task_list: list[Task], workers: int = 4) -> RunReport:
    tasks = {t.name: t for t in task_list}
    topo_order(tasks)  # fail fast on cycles before running anything
    indeg, children = _graph(tasks)
    report = RunReport()
    ready = [(-tasks[n].priority, n) for n, d in indeg.items() if d == 0]
    heapq.heapify(ready)
    running: set[asyncio.Task[tuple[str, BaseException | None]]] = set()

    async def execute(name: str) -> tuple[str, BaseException | None]:
        t = tasks[name]
        err: BaseException | None = None
        for _ in range(t.max_attempts):
            report.attempts[name] += 1
            try:
                await t.run()
                return name, None
            except Exception as exc:
                err = exc
        return name, err

    def skip_downstream(root: str) -> None:
        stack = list(children[root])
        while stack:
            c = stack.pop()
            if c in report.skipped:
                continue
            report.skipped.add(c)
            stack.extend(children[c])

    while ready or running:
        while ready and len(running) < workers:
            _, n = heapq.heappop(ready)
            if n in report.skipped:
                continue
            report.start_order.append(n)
            running.add(asyncio.create_task(execute(n)))
        if not running:
            break
        done, running = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
        for fut in sorted(done, key=lambda f: f.result()[0]):
            name, err = fut.result()
            if err is not None:
                report.failed[name] = repr(err)
                skip_downstream(name)
                continue
            report.succeeded.add(name)
            for c in children[name]:
                indeg[c] -= 1
                if indeg[c] == 0 and c not in report.skipped:
                    heapq.heappush(ready, (-tasks[c].priority, c))
    return report
