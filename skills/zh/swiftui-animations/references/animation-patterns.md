# SwiftUI 声明式动画正反例

## 1. 状态动画：严禁 `Timer` / `Task.sleep` 逐帧手搓

### ❌ 绝对禁止（手写单帧循环改 `@State`）
```swift
struct BadPulseButton: View {
    @State private var scale: CGFloat = 1.0

    var body: some View {
        Button("提交") {
            Task {
                for step in 1...20 { // ❌ 逐帧修改状态，疯狂重绘
                    scale = 1.0 + CGFloat(step) * 0.01
                    try? await Task.sleep(for: .milliseconds(16))
                }
                scale = 1.0
            }
        }
        .scaleEffect(scale)
    }
}
```

### ✅ 正确做法（`PhaseAnimator` 或 `withAnimation`）
```swift
struct GoodPulseButton: View {
    @State private var triggerCount = 0

    var body: some View {
        Button("提交") {
            triggerCount += 1
        }
        .phaseAnimator([false, true], trigger: triggerCount) { content, active in
            content.scaleEffect(active ? 1.12 : 1.0)
        } animation: { active in
            active ? .snappy(duration: 0.14) : .bouncy(duration: 0.28)
        }
    }
}
```

---

## 2. 精细多轨道编排：`KeyframeAnimator`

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

---

## 3. 列表卡片缩放导航转场（iOS 18+）

```swift
struct GalleryGridView: View {
    @Namespace private var zoomNamespace
    let items: [PhotoItem]

    var body: some View {
        NavigationStack {
            LazyVGrid(columns: [.init(.adaptive(minimum: 150))]) {
                ForEach(items) { item in
                    NavigationLink(value: item) {
                        PhotoCard(item: item)
                            .matchedTransitionSource(id: item.id, in: zoomNamespace)
                    }
                }
            }
            .navigationDestination(for: PhotoItem.self) { item in
                PhotoDetailView(item: item)
                    .navigationTransition(.zoom(sourceID: item.id, in: zoomNamespace))
            }
        }
    }
}
```

---

## 4. 数字与图标原生动效 + 尊重 Reduce Motion

```swift
struct CounterBadge: View {
    let count: Int
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        HStack(spacing: 6) {
            Image(systemName: "checkmark.circle.fill")
                .symbolEffect(.bounce, value: count)
            Text("\(count)")
                .monospacedDigit()
                .contentTransition(.numericText(value: Double(count)))
        }
        .animation(reduceMotion ? nil : .snappy, value: count)
    }
}
```

---

## 5. 连续过程式绘制：`TimelineView` + `Canvas`（禁止改 `@State`）

```swift
struct AudioWaveView: View {
    var body: some View {
        TimelineView(.animation) { timeline in
            let t = timeline.date.timeIntervalSinceReferenceDate
            Canvas { context, size in
                // ✅ 纯函数根据时间戳 t 绘制，零 @State 变更、零视图树 diff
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
