---
name: swiftui-modern
description: >-
  Modern SwiftUI reactive data flow, state ownership, up-to-date APIs, and
  main-thread performance standards. Read before writing, modifying, or
  reviewing any SwiftUI view, model, navigation, list, or state logic.
---

# Modern SwiftUI Reactive & Performance Standards

Prevents imperative "force refresh" hacks, misused `@State` / legacy `ObservableObject`, outdated APIs, unnecessary full-tree re-renders, and main-thread hangs.

- State & data-flow examples: [references/state-and-dataflow.md](./references/state-and-dataflow.md)
- Performance & main-thread protection: [references/performance-and-main-thread.md](./references/performance-and-main-thread.md)
- Layout, navigation traps & iOS 26 Liquid Glass: [references/layout-navigation-and-ios26.md](./references/layout-navigation-and-ios26.md)
- Accessibility, Dynamic Type & localization: [references/accessibility-and-localization.md](./references/accessibility-and-localization.md)

---

## 1. Reactive Data-Flow Rules (Single Source of Truth)

1. **Always use `@Observable` (Observation framework)**
   - On iOS 17+, model observable state with `@MainActor @Observable final class`.
   - **Never** introduce `ObservableObject`, `@Published`, `@StateObject`, `@ObservedObject`, or `@EnvironmentObject` in new code.
2. **Strict Property Wrapper Ownership**
   - Read-only input → plain `let` (never wrap in `@State`)
   - View-owned local value state or view-owned `@Observable` instance → `private @State`
   - Two-way mutation of parent value state → `@Binding`
   - Creating `$binding` to an injected/passed `@Observable` object → `@Bindable`
   - Shared ancestor/app service or system environment → `@Environment(Store.self)` / `@Environment(\.dismiss)`
3. **Derived State = Computed Properties**
   - Filtered lists, counts, validation flags, and formatted strings MUST be computed properties — never duplicated into secondary `@State` synced via `.onChange` or `.onAppear`.
4. **Zero Imperative Force-Refresh Hacks**
   - Never use `.id(refreshUUID)` to tear down and recreate a view tree.
   - Never add `var reloadTrigger = 0` counters to poke SwiftUI into redrawing.
   - Never call `objectWillChange.send()` or mutate state during `body` evaluation.

---

## 2. Eliminating Redundant Re-Renders & Main-Thread Stalls

1. **Keep `View.body` Pure and Cheap**
   - Zero disk I/O, JSON decoding, regex compilation, `DateFormatter`/`NumberFormatter` allocation, or heavy sorting/filtering inside `body`.
2. **Isolate High-Frequency Reads in Small Subviews**
   - `@Observable` tracks property reads per view `body`. Extract timers, search fields, or scroll-progress badges into tiny subviews so sibling content never invalidates.
3. **Lifecycle-Bound Async Work**
   - Prefer `.task` / `.task(id:)` over `.onAppear { Task { ... } }` for automatic cancellation.
4. **Collections & Identity**
   - Use `List` or `LazyVStack` / `LazyHStack` for large datasets.
   - Ensure stable, unique `Identifiable.id` values (never inline `UUID()` or mutable indices).
   - Never use `AnyView`; use `@ViewBuilder` or generics.

---

## 3. Modern SwiftUI API Replacements

| Legacy API (Do Not Use) | Modern Replacement |
| :--- | :--- |
| `NavigationView` | `NavigationStack` / `NavigationSplitView` + `navigationDestination(for:)` |
| `foregroundColor(_:)` | `foregroundStyle(_:)` |
| `cornerRadius(_:)` | `clipShape(.rect(cornerRadius:))` |
| `ObservableObject` / `@StateObject` / `@Published` | `@Observable` + `@State` / `@Bindable` / `@Environment` |
| `.tabItem { ... }` | `Tab("Title", systemImage: "...") { ... }` (iOS 18+) |
| Boilerplate `EnvironmentKey` | `@Entry` macro (iOS 18+) |
| Single-param `onChange(of:) { new in }` | Two-param `onChange(of:) { oldValue, newValue in }` |
| `GeometryReader` just for sizing/reading bounds | `containerRelativeFrame` / `onGeometryChange` / `visualEffect` |
| `PreviewProvider` | `#Preview { ... }` |
| `UIScreen.main.bounds` | Layout context / `containerRelativeFrame` / `GeometryProxy` |

> On **iOS 26+**, embrace native Liquid Glass, adaptive toolbars/tab bars, and semantic materials instead of hard-coded legacy chrome.
