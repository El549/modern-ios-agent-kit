---
name: swiftui-animations
description: >-
  Modern declarative SwiftUI animation standards. Read before implementing
  transitions, state-driven motion, spring interactions, multi-step animations,
  symbol/numeric transitions, or continuous visual effects.
---

# Modern Declarative SwiftUI Animations

Bans manual frame-by-frame `Timer` / `Task.sleep` loops mutating `@State` and standardizes on SwiftUI's native interruptible spring and declarative animation system.

See [references/animation-patterns.md](./references/animation-patterns.md) for full code examples.

---

## 1. Hard Rule: Never Hand-Roll Frame-by-Frame `@State` Animations

- **Strictly forbidden**: `Timer.publish`, `Timer.scheduledTimer`, `CADisplayLink`, or `Task.sleep` loops mutating `@State` every 16ms to simulate motion or progress.
- Such loops break spring interruption/velocity handoff and hammer SwiftUI's diffing engine at 60–120Hz on the main thread.

---

## 2. Declarative Animation Decision Table

| Use Case | Standard SwiftUI API |
| :--- | :--- |
| Interactive state toggles (expand, select, modal) | `withAnimation(.snappy) { ... }` or `.animation(.smooth, value: state)` |
| Multi-step discrete sequence | `PhaseAnimator` / `.phaseAnimator(...)` |
| Choreographed multi-track curves | `KeyframeAnimator` / `.keyframeAnimator(...)` |
| Numeric counters & text swaps | `.contentTransition(.numericText(value:))` |
| SF Symbols motion | `.symbolEffect(.bounce, value: trigger)` / `.contentTransition(.symbolEffect(.replace))` |
| Shared-element morphing | `@Namespace` + `.matchedGeometryEffect(id:in:)` |
| Card-to-detail navigation zoom (iOS 18+) | `.matchedTransitionSource(id:in:)` + `.navigationTransition(.zoom(sourceID:in:))` |
| iOS 26 Liquid Glass morphing | `GlassEffectContainer` + `@Namespace` + `.glassEffectID(id, in:)` |
| Interactive gesture velocity handoff | `.interactiveSpring` during drag + `withAnimation(.spring)` on release |
| Insertion / removal | `.transition(...)` or custom `Transition` |
| Genuine procedural / particle / shader rendering | `TimelineView(.animation)` + `Canvas` / Metal shader (**zero `@State` mutation**) |

---

## 3. Quality & Accessibility Baseline

1. Prefer semantic springs: `.snappy`, `.smooth`, `.bouncy`, `.spring(duration:bounce:)`.
2. Never use deprecated parameterless `.animation(.default)`; always scope with `value:`.
3. Prefer compositor-friendly modifiers (`.offset`, `.scaleEffect`, `.rotationEffect`, `.opacity`, `.visualEffect`) over layout-invalidating frame animations.
4. Respect `@Environment(\.accessibilityReduceMotion)` for large motion or decorative loops.
