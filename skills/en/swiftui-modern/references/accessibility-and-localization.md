# SwiftUI Accessibility & Localization Standards

## 1. VoiceOver & Semantic Controls
- Icon-only buttons MUST expose a clear label: `Button("Delete", systemImage: "trash", role: .destructive) { ... }.labelStyle(.iconOnly)`.
- Prefer `Button` over `.onTapGesture` for interactive elements so keyboard focus, highlight state, 44×44pt hit targets, and button traits work automatically.
- Hide decorative images with `.accessibilityHidden(true)` and group related static labels with `.accessibilityElement(children: .combine)`.
- Never convey meaning by color alone; pair semantic colors with symbols or text.

## 2. Dynamic Type
- Always use semantic text styles (`.headline`, `.body`, `.caption`) and `@ScaledMetric` rather than rigid pixel sizes.
- Use `.frame(minHeight:)` instead of fixed `.frame(height:)` on text-bearing cards so Accessibility text sizes never clip.
- Use `ViewThatFits` or `dynamicTypeSize.isAccessibilitySize` to reflow horizontal rows into vertical stacks at large text sizes.

## 3. String Catalogs (`.xcstrings`) & `FormatStyle`
- Use `LocalizedStringKey` / `LocalizedStringResource` and String Catalogs; never concatenate translated sentence fragments.
- Format dates, numbers, percentages, and currencies with `FormatStyle` (`.dateTime`, `.currency(code:)`, `.percent`).
