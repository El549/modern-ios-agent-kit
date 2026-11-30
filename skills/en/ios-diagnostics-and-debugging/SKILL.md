---
name: ios-diagnostics-and-debugging
description: >-
  Modern iOS debugging, hang/jank triage, memory leak diagnosis, crash log
  analysis, and Xcode 27 MCP device verification workflow. Read whenever
  diagnosing UI jank, main-thread hangs, crashes, memory growth, or running
  simulator UI verification.
---

# Modern iOS Diagnostics, Profiling & Device Verification

Replaces guesswork and `print`-spam debugging with structured triage powered by Xcode 27 MCP diagnostics and Instruments workflows.

See [references/profiling-and-triage.md](./references/profiling-and-triage.md) for detailed playbooks.

---

## 1. Xcode 27 MCP Diagnostics Matrix

| Need | Preferred Xcode MCP Tools |
| :--- | :--- |
| Fast per-file syntax/concurrency check | `XcodeRefreshCodeIssuesInFile`, `GetFileCompilerFlags` |
| Targeted build diagnostics | `BuildProject` → `GetBuildLog` on failure only |
| Visual UI check | `RenderPreview` |
| Simulator/device interactive verification | `DeviceInteractionStartWorkspaceSession` → `DeviceInteractionInstallAndRun` → `DeviceInteractionSynthesize` → `DeviceInteractionEndSession` |
| Runtime logs & LLDB | `GetConsoleOutput`, `InvokeDebuggerCommand` |
| Field crashes & hangs | `GetTopCrashIssues`, `GetCrashIssueLogs`, `GetTopFieldPerformanceIssues`, `GetFieldPerformanceIssueLogs` |

---

## 2. Standard Triage for Top 4 Production Failures

1. **Main-Thread Hangs / Watchdog (`0x8badf00d`)**: Audit for synchronous I/O, JSON decoding, image decoding, SwiftData bulk writes on `mainContext`, or Swift 6.2 `DefaultActorIsolation = MainActor` keeping heavy `async` functions on the main thread (mark `@concurrent` or move to an `actor`).
2. **Excessive SwiftUI Redraws**: Temporarily inspect with `Self._printChanges()` (remove before committing!), extract high-frequency reads into small subviews, and remove `.id(UUID())` hacks.
3. **Memory Leaks & Retain Cycles**: Audit long-lived `Task` loops for `[weak self]` + `cancel()` in `deinit`, `AsyncStream.onTermination` cleanup, and legacy observer/closure captures.
4. **Concurrency Deadlocks & Races**: Ban `DispatchSemaphore.wait()` on cooperative threads and verify actor state after every `await` suspension point.

---

## 3. Debugging Redlines
- Never leave `Self._printChanges()` or ad-hoc `print` noise in committed code.
- Never "fix" race conditions with arbitrary `Task.sleep` or `DispatchQueue.main.asyncAfter` delays—fix the actual isolation or lifecycle ownership.
