---
name: swift-concurrency
description: >-
  Swift 6 / 6.2 modern structured concurrency and data-race safety standards.
  Read before writing async code, networking, background processing, actors,
  Sendable types, or bridging legacy callback APIs.
---

# Swift 6 Modern Concurrency & Thread Safety Standards

Replaces legacy GCD/callback patterns with structured Swift Concurrency while keeping heavy work off `@MainActor` and ensuring zero Swift 6 data-race warnings.

- Core concurrency patterns: [references/concurrency-patterns.md](./references/concurrency-patterns.md)
- Swift 6.2 Approachable Concurrency (`DefaultActorIsolation`, `@concurrent`, `nonisolated(nonsending)`, `sending`, `Mutex`, `Task.immediate`) & migration guide: [references/swift-6-2-approachable-concurrency.md](./references/swift-6-2-approachable-concurrency.md)

---

## 1. Banned Legacy Concurrency Patterns

Do **not** introduce in new code (only wrap legacy C/ObjC APIs at the boundary into `async` / `AsyncStream`):
- `DispatchQueue.main.async` / `DispatchQueue.global().async`
- `DispatchGroup` / `DispatchSemaphore` (blocking cooperative threads with `DispatchSemaphore.wait()` risks deadlock!)
- `OperationQueue`
- Nested `@escaping (Result<T, Error>) -> Void` completion handlers
- Unjustified `Task.detached` (breaks structured cancellation and priority inheritance)

---

## 2. Structured Concurrency First

1. Fixed parallel async operations → `async let`.
2. Dynamic fan-out → `withTaskGroup` / `withThrowingTaskGroup`.
3. View-scoped async work → SwiftUI `.task` / `.task(id:)`.
4. Cooperative cancellation → check `try Task.checkCancellation()` or `Task.isCancelled` in loops and multi-step pipelines.

---

## 3. `@MainActor` Discipline & Offloading Heavy Work

- Keep UI state and lightweight coordination on `@MainActor`.
- **Never** run heavy JSON decoding, image downsampling, cryptography, large disk I/O, or expensive sorting synchronously inside `@MainActor`.
- Offload heavy work to a dedicated `actor` or background `nonisolated` / `@concurrent` (Swift 6.2 Approachable Concurrency) function, returning only the final `Sendable` result to `@MainActor`.
- Always account for **actor reentrancy**: re-check actor state after every `await` suspension point.

---

## 4. `Sendable` Discipline

1. Prefer immutable value types (`struct`, `enum`) across concurrency boundaries.
2. Protect shared mutable state with an `actor` (or `Synchronization.Mutex` on iOS 18+ when synchronous lock semantics are genuinely required).
3. **Never** slap `@unchecked Sendable` or `nonisolated(unsafe)` merely to silence compiler errors without proven internal synchronization and an explanatory comment.
