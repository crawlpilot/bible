# Languages — Java, Kotlin, Python

> Language depth for principal engineers: not syntax, but the runtime, type system, concurrency model, and production failure modes you are expected to reason about in design and debugging rounds.

## Java

| File | What it covers |
|---|---|
| [01-modern-language-features.md](java/01-modern-language-features.md) | Records, sealed types, pattern matching, virtual threads, modern idioms |
| [02-type-system-and-generics.md](java/02-type-system-and-generics.md) | Generics, variance, erasure, type inference, pitfalls |
| [03-concurrency-and-loom.md](java/03-concurrency-and-loom.md) | Threads, executors, CompletableFuture, virtual threads, structured concurrency |
| [04-data-structures-internals.md](java/04-data-structures-internals.md) | HashMap, ArrayList, trees, queues: internals and complexity |
| [05-functional-and-reactive.md](java/05-functional-and-reactive.md) | Streams, lambdas, reactive patterns, backpressure |
| [06-design-patterns-java-idioms.md](java/06-design-patterns-java-idioms.md) | GoF and modern patterns expressed idiomatically in Java |
| [07-metaprogramming.md](java/07-metaprogramming.md) | Reflection, annotations, proxies, bytecode, frameworks |
| [08-oom-debugging-and-profiling.md](java/08-oom-debugging-and-profiling.md) | Heap dumps, GC logs, profilers, OOM diagnosis |
| [README.md](java/README.md) | Java section overview and reading order |

## Kotlin

| File | What it covers |
|---|---|
| [01-language-features-and-idioms.md](kotlin/01-language-features-and-idioms.md) | Null safety, data/sealed classes, extensions, delegation |
| [02-coroutines-deep-dive.md](kotlin/02-coroutines-deep-dive.md) | Structured concurrency, dispatchers, cancellation, flows |
| [03-functional-and-scope-functions.md](kotlin/03-functional-and-scope-functions.md) | Higher-order functions, scope functions, DSLs |
| [04-design-patterns-kotlin.md](kotlin/04-design-patterns-kotlin.md) | Patterns with Kotlin idioms |
| [README.md](kotlin/README.md) | Kotlin section overview |

## Python

| File | What it covers |
|---|---|
| [01-language-internals.md](python/01-language-internals.md) | Object model, GIL, memory, import system, performance |
| [02-concurrency-and-asyncio.md](python/02-concurrency-and-asyncio.md) | Threads, processes, asyncio, cancellation, backpressure |
| [03-type-system.md](python/03-type-system.md) | Typing, generics, protocols, mypy/pyright, runtime validation |
| [04-functional-patterns.md](python/04-functional-patterns.md) | Iterators, generators, decorators, functools |
| [05-design-patterns-python.md](python/05-design-patterns-python.md) | Patterns with Python idioms |
| [README.md](python/README.md) | Python section overview |

## Reading Order

- **Java-heavy role:** Java 01 → 02 → 03 → 04 → 08, then [JVM deep dive](../technologies/java/README.md).
- **Kotlin role:** Kotlin 01 → 02 → 04, then Java concurrency for the JVM model.
- **Python role:** Python 01 → 02 → 03, then [practical coding drills](../DSA/practical-coding/README.md).

## How to Use This Section

- Pair each language topic with a production question: "How would this fail under load?"
- For concurrency, be able to explain the memory model, cancellation, and backpressure.
- For type systems, know what is checked at compile time versus runtime.
- Use the design-pattern files to discuss trade-offs, not to recite GoF names.

## Gap List

- Go and Rust (increasingly relevant for infrastructure roles)
- JVM memory model and happens-before, as a dedicated file
- Python packaging and dependency management in production
- Kotlin Multiplatform and server-side frameworks
