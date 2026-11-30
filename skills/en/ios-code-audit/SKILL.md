---
name: ios-code-audit
description: >-
  Modern iOS compliance and anti-pattern audit checklist. Read and run this
  skill when reviewing iOS code, diagnosing UI jank or main-thread hangs, or
  performing a pre-commit quality check.
---

# Modern iOS Code Audit Checklist

Audit the codebase across these 6 categories (using `XcodeGrep` or workspace search) and report findings ordered by severity (**Main-Thread / Data-Race > Project Structure > Legacy Patterns**) with `file:line` and concrete modern fixes.

1. **Project & Toolchain**: Unrequested standalone `Info.plist`, `GENERATE_INFOPLIST_FILE = NO`, hand-edited `project.pbxproj`, legacy `XCTestCase` unit tests, or `PreviewProvider`.
2. **SwiftUI Data Flow**: `ObservableObject`, `@StateObject`, `@ObservedObject`, `@Published`, `@EnvironmentObject`, `objectWillChange.send()`, `.id(UUID())` force-refresh hacks, derived state duplicated into `@State`.
3. **Animations**: `Timer.publish` / `scheduledTimer` / `Task.sleep` loops mutating `@State`, deprecated parameterless `.animation(...)`, missing `accessibilityReduceMotion` checks.
4. **Main Thread & Re-Renders**: `DateFormatter()` / `NumberFormatter()` / `Data(contentsOf:)` / heavy sorting inside `body`, high-frequency state read in root views, `AnyView`, unstable `ForEach` IDs, `.onAppear { Task { ... } }`.
5. **Swift 6 Concurrency**: `DispatchQueue`, `DispatchGroup`, `DispatchSemaphore`, `OperationQueue`, heavy synchronous work on `@MainActor`, unjustified `@unchecked Sendable` / `nonisolated(unsafe)`, missing `Task.checkCancellation()`.
6. **Deprecated SwiftUI APIs**: `NavigationView`, `foregroundColor`, `cornerRadius(`, `.tabItem`, `UIScreen.main.bounds`.
