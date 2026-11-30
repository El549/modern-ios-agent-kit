# iOS Profiling & Triage Reference

## 1. Diagnosing SwiftUI Invalidations
Temporarily add `let _ = Self._printChanges()` inside `#if DEBUG` at the top of a suspect `body`:
- Frequent `@self changed`: parent passes unstable closures/objects or changing explicit `.id`.
- Frequent `_store changed`: extract the high-frequency property read into a tiny child view.
- Always remove `Self._printChanges()` before finishing.

## 2. Instruments Quick Reference
- **UI Jank / Hangs**: **Hangs** + **Time Profiler** (target < 16.6ms at 60Hz, < 8.3ms at 120Hz).
- **SwiftUI CPU Spikes**: **SwiftUI** template (View Body counts & durations).
- **Memory Growth**: **Leaks** + **Allocations** (use Mark Generation across push/pop cycles).
- **Battery Drain**: **Energy Log** (hunt lingering timers, continuous animations, or location updates).
