# Declarative SwiftUI Animation Examples

## 1. Multi-Phase Tap Feedback (`PhaseAnimator`)

```swift
struct GoodPulseButton: View {
    @State private var triggerCount = 0

    var body: some View {
        Button("Submit") { triggerCount += 1 }
            .phaseAnimator([false, true], trigger: triggerCount) { content, active in
                content.scaleEffect(active ? 1.12 : 1.0)
            } animation: { active in
                active ? .snappy(duration: 0.14) : .bouncy(duration: 0.28)
            }
    }
}
```

## 2. Multi-Track Choreography (`KeyframeAnimator`)

```swift
private struct ShakeValues {
    var offsetX: Double = 0
    var rotation: Angle = .zero
}

struct ErrorShakeCard: View {
    let shakeTrigger: Int

    var body: some View {
        RoundedRectangle(cornerRadius: 16)
            .fill(.red.opacity(0.15))
            .frame(height: 80)
            .keyframeAnimator(initialValue: ShakeValues(), trigger: shakeTrigger) { content, value in
                content
                    .offset(x: value.offsetX)
                    .rotationEffect(value.rotation)
            } keyframes: { _ in
                KeyframeTrack(\.offsetX) {
                    SpringKeyframe(-10, duration: 0.08)
                    SpringKeyframe(10, duration: 0.08)
                    SpringKeyframe(-6, duration: 0.08)
                    SpringKeyframe(0, duration: 0.12)
                }
                KeyframeTrack(\.rotation) {
                    LinearKeyframe(.degrees(-2), duration: 0.08)
                    LinearKeyframe(.degrees(2), duration: 0.08)
                    SpringKeyframe(.zero, duration: 0.2)
                }
            }
    }
}
```

## 3. Continuous Procedural Rendering (`TimelineView` + `Canvas`, Zero `@State` Mutation)

```swift
struct AudioWaveView: View {
    var body: some View {
        TimelineView(.animation) { timeline in
            let t = timeline.date.timeIntervalSinceReferenceDate
            Canvas { context, size in
                var path = Path()
                let midY = size.height / 2
                for x in stride(from: 0.0, through: size.width, by: 4) {
                    let y = midY + sin(x * 0.05 + t * 4) * 16
                    if x == 0 { path.move(to: CGPoint(x: x, y: y)) }
                    else { path.addLine(to: CGPoint(x: x, y: y)) }
                }
                context.stroke(path, with: .color(.accentColor), lineWidth: 2)
            }
        }
    }
}
```
