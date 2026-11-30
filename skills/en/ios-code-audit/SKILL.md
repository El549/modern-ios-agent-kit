---
name: ios-code-audit
description: >-
  Comprehensive modern iOS compliance and anti-pattern audit checklist. Read
  and run when reviewing iOS code, diagnosing jank/hangs/leaks, or performing a
  pre-commit quality audit.
---

# Modern iOS Code Audit Checklist

Audit the codebase across all 8 dimensions (prefer `XcodeGrep` or workspace search) and report findings ordered by severity (**Main-Thread / Data-Race / Crash Risk > Project Structure > Legacy / Accessibility Gaps**) with `file:line` and concrete modern fixes.

1. **Project & Toolchain**: Unrequested standalone `Info.plist`, `GENERATE_INFOPLIST_FILE = NO`, hand-edited `project.pbxproj`, legacy `XCTestCase` unit tests, `.strings` files, or `PreviewProvider`.
2. **SwiftUI Data Flow**: `ObservableObject`, `@StateObject`, `@ObservedObject`, `@Published`, `@EnvironmentObject`, `objectWillChange.send()`, `.id(UUID())` force-refresh hacks, derived state duplicated into `@State`, or parent inputs copied into child `@State`.
3. **Animations**: `Timer.publish` / `scheduledTimer` / `Task.sleep` loops mutating `@State`, deprecated parameterless `.animation(...)`, or missing `accessibilityReduceMotion`.
4. **Main Thread, Redraws & Leaks**: `DateFormatter()` / `NumberFormatter()` / `Data(contentsOf:)` / heavy sorting inside `body`, high-frequency state read in root views, `AnyView`, unstable `ForEach` IDs, `.onAppear { Task { ... } }`, or uncancelled `Task` loops / missing `AsyncStream.onTermination`.
5. **Swift 6 / 6.2 Concurrency**: `DispatchQueue`, `DispatchGroup`, `DispatchSemaphore`, `OperationQueue`, heavy `async` functions stuck on `@MainActor` under `DefaultActorIsolation = MainActor` (missing `@concurrent` or `actor`), unjustified `@unchecked Sendable` / `nonisolated(unsafe)`, or missing `Task.checkCancellation()`.
6. **SwiftData Persistence**: Bulk writes on `mainContext` instead of `@ModelActor`, `@Model` or `ModelContext` crossing actor boundaries, missing `#Index` on hot columns, or missing `VersionedSchema` / `SchemaMigrationPlan`.
7. **Layout, Navigation, iOS 26 & Accessibility**: Deprecated `NavigationView` / `foregroundColor` / `cornerRadius` / `.tabItem`, `.navigationDestination` inside lazy `ForEach` rows, nested `NavigationStack`, `.sheet(isPresented:)` with optional models instead of `.sheet(item:)`, glass-on-glass stacking, unlabeled icon buttons, or fixed `.frame(height:)` clipping Dynamic Type.
8. **Debug Leftovers**: Leftover `Self._printChanges()`, temporary `print(...)`, or `Task.sleep` race-condition band-aids.
