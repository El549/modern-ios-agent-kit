# Swift 6.2 Approachable Concurrency & Migration Guide

## 1. Check Target Isolation Settings First
Inspect target build settings (`GetTargetBuildSettings`) for `SWIFT_VERSION = 6`, `SWIFT_DEFAULT_ACTOR_ISOLATION = MainActor`, and `SWIFT_UPCOMING_FEATURE_NONISOLATED_NONSENDING_BY_DEFAULT = YES`. When `DefaultActorIsolation = MainActor` is enabled, plain functions stay on `@MainActor` by default—so heavy work MUST explicitly opt into background execution.

## 2. Key Swift 6.2 Primitives
- **`nonisolated(nonsending)`**: Stays on the caller's executor without unnecessary thread hops, allowing non-`Sendable` arguments safely in lightweight async helpers.
- **`@concurrent`**: Explicitly moves CPU-heavy decoding, image downsampling, encryption, or large file I/O onto the background cooperative thread pool (replaces ad-hoc `Task.detached`).
- **`sending`**: Transfers ownership of a non-`Sendable` value safely across isolation boundaries via region-based isolation (replaces lazy `@unchecked Sendable`).
- **`Synchronization.Mutex` (iOS 18+)**: Standard Swift lock when synchronous microsecond-scale access is genuinely needed instead of `NSLock` / `DispatchQueue.sync`.
- **`Task.immediate`**: Starts synchronously up to the first suspension point to eliminate first-frame UI state jitter.

## 3. Fixing Strict Concurrency Warnings Properly
- Never silence errors with `@unchecked Sendable` or `nonisolated(unsafe)` unless backed by proven synchronization (e.g. `Mutex`) and documented.
- Use `@preconcurrency import LegacySDK` only at legacy module boundaries—never disable strict checking across the target.
- Store and cancel long-lived `Task` handles in `deinit` / `stop()`, and use `[weak self]` in infinite `AsyncSequence` loops outside SwiftUI `.task`.
