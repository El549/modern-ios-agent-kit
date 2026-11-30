# SwiftUI Layout, Navigation & iOS 26 Liquid Glass Guide

## 1. iOS 26 Liquid Glass & Adaptive Chrome

On iOS 26+, embrace native Liquid Glass primitives and adaptive bars instead of hard-coded custom blur overlays:

- Apply `.glassEffect(_:in:)` for floating custom surfaces and `.buttonStyle(.glass)` / `.buttonStyle(.glassProminent)` for glass actions.
- Group neighboring glass elements inside `GlassEffectContainer` and coordinate fluid shape morphing with `@Namespace` + `.glassEffectID(_:in:)`.
- Use the modern `Tab("Title", systemImage: "...") { ... }` API with `.tabBarMinimizeBehavior(.onScrollDown)` instead of legacy `.tabItem`.
- **Anti-patterns**: Never stack glass-on-glass over native system toolbars/tab bars, and keep primary scrolling content surfaces crisp and high-contrast.

```swift
GlassEffectContainer(spacing: 16) {
    HStack(spacing: 12) {
        Button {
            withAnimation(.snappy) { expanded.toggle() }
        } label: {
            Image(systemName: expanded ? "xmark" : "plus")
        }
        .buttonStyle(.glassProminent)
        .glassEffectID("toggle", in: glassNS)

        if expanded {
            Button("Voice", systemImage: "mic") { startVoice() }
                .buttonStyle(.glass)
                .glassEffectID("voice", in: glassNS)
        }
    }
}
```

---

## 2. Modern Layout (Eliminate `GeometryReader` Abuse)

| Need | Modern API | Avoid |
| :--- | :--- | :--- |
| Proportional sizing | `.containerRelativeFrame(...)` | `GeometryReader` width math |
| Observing view geometry | `.onGeometryChange(for:_:action:)` | `GeometryReader` + `PreferenceKey` boilerplate |
| Scroll-driven transforms | `.visualEffect { content, proxy in ... }` | Mutating `@State` inside `GeometryReader` |
| Responsive fallback | `ViewThatFits { HStack { ... }; VStack { ... } }` | `UIScreen.main.bounds` width checks |
| Tabular alignment | `Grid` / `GridRow` | Hard-coded `.frame(width:)` columns |
| Floating bottom bar | `.safeAreaInset(edge: .bottom)` | `ZStack` covering list bottom rows |

---

## 3. Navigation & Presentation Pitfalls

- **Never attach `.navigationDestination(for:)` inside a lazy `ForEach` / `List` row** — attach it once outside the `List` at the `NavigationStack` level.
- **Prefer `.sheet(item: $editingItem)`** over `.sheet(isPresented:)` paired with a separate optional model property (prevents blank-sheet race bugs).
- **Never nest `NavigationStack` inside `NavigationStack`**. Use `NavigationSplitView` for multi-column iPad/macOS layouts and `@Environment(\.dismiss)` for dismissal.
