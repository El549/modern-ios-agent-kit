---
name: swiftui-animations
description: >-
  现代 SwiftUI 声明式动画规范。凡实现页面过渡、状态切换、弹性交互、多阶段动效、
  数字/图标动画或连续视觉效果前，必须先读取本 Skill，严禁手写逐帧刷新动画。
---

# 现代 SwiftUI 声明式动画规范

本规范旨在彻底根除 AI 用 `Timer` / `Task.sleep` 循环 / `CADisplayLink` 逐帧手动改 `@State` 来“手搓动画”的糟糕习惯，回归 SwiftUI 原生插值、弹性物理与 GPU 合成体系。

完整代码示例见 [references/animation-patterns.md](./references/animation-patterns.md)。

---

## 1. 铁律：严禁手写逐帧改状态动画

- **绝对禁止**使用 `Timer.publish`、`Timer.scheduledTimer`、`while` + `Task.sleep` 循环每隔 16ms 修改一次 `@State var progress` 来驱动位移、缩放、透明度或进度条。
- 这种写法既无法享受 SwiftUI 的原生打断重定位（interruptible springs）、又会以 60–120Hz 疯狂触发 SwiftUI 视图树 diff，直接拖垮主线程与电量。

---

## 2. 声明式动画选型决策树

| 场景 | 必须选用的标准 SwiftUI 方式 |
| :--- | :--- |
| 用户交互触发的状态切换（展开/收起、选中、弹窗） | `withAnimation(.snappy) { ... }` 或 `.animation(.smooth, value: state)` |
| 离散的多阶段循环或触发式动效（弹一下→高亮→回落） | `PhaseAnimator` / `.phaseAnimator(...)` |
| 需要多轨道独立曲线编排的精细动效（位移+旋转+缩放不同步） | `KeyframeAnimator` / `.keyframeAnimator(...)` |
| 数字跳动、文案平滑替换 | `.contentTransition(.numericText(value:))` |
| SF Symbols 图标动效（弹跳、脉冲、替换、可变色） | `.symbolEffect(.bounce, value: trigger)` / `.contentTransition(.symbolEffect(.replace))` |
| 元素在两个视图位置间的平滑共享变形 | `@Namespace` + `.matchedGeometryEffect(id:in:)` |
| 列表卡片点开进入详情页的缩放转场（iOS 18+） | `.matchedTransitionSource(id:in:)` + `.navigationTransition(.zoom(sourceID:in:))` |
| iOS 26 多个玻璃控件平滑融合形变 | `GlassEffectContainer` + `@Namespace` + `.glassEffectID(id, in:)` |
| 手势拖拽结束后的弹性惯性衔接 | `.interactiveSpring` 跟随拖拽 + 松手时 `withAnimation(.spring)` 按速度落位 |
| 视图插入/移除动效 | `.transition(.move(edge: .bottom).combined(with: .opacity))` 或自定义 `Transition` 协议 |
| 真正连续的过程式图形/粒子/波形/Metal 着色器 | `TimelineView(.animation)` + `Canvas` / `.colorEffect`（**禁止在 TimelineView 里改 `@State`**） |

---

## 3. 动画质量与性能底线

1. **优先使用语义化 Spring 曲线**：`.snappy`、`.smooth`、`.bouncy`、`.spring(duration:bounce:)`，天然可被打断且流畅衔接手势初速度。
2. **禁止使用已废弃的无参 `.animation(.default)`**：隐式动画必须显式绑定 `value:`（`.animation(.smooth, value: isExpanded)`），防止无关状态变动触发意外动画。
3. **优先做 GPU 合成属性动画**：优先动 `.offset`、`.scaleEffect`、`.rotationEffect`、`.opacity` 和 `.visualEffect`，避免在高频动画里反复改变大容器的 `.frame` 尺寸导致整页重新布局（layout thrashing）。
4. **尊重系统“减弱动态效果”**：对大幅位移/弹跳动画读取 `@Environment(\.accessibilityReduceMotion)`，开启时自动降级为轻柔淡入淡出或关闭装饰性循环动效。
