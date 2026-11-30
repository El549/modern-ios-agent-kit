---
name: swiftui-modern
description: >-
  现代 SwiftUI 响应式数据流、状态所有权、最新 API 与主线程性能优化规范。
  凡编写、修改或审查任何 SwiftUI View、Model、导航、列表或状态管理代码前，必须读取本 Skill。
---

# 现代 SwiftUI 响应式与性能规范

本规范用于杜绝命令式“主动触发刷新”、滥用 `@State` / `ObservableObject`、老旧 API，以及因为不当刷新和主线程重计算导致的卡顿。

- 状态与数据流完整正反例见 [references/state-and-dataflow.md](./references/state-and-dataflow.md)
- 性能、防整树重绘与防主线程阻塞清单见 [references/performance-and-main-thread.md](./references/performance-and-main-thread.md)
- 布局、导航陷阱与 iOS 26 Liquid Glass 指南见 [references/layout-navigation-and-ios26.md](./references/layout-navigation-and-ios26.md)
- VoiceOver 无障碍、Dynamic Type 与本地化规范见 [references/accessibility-and-localization.md](./references/accessibility-and-localization.md)

---

## 1. 响应式数据流铁律（Single Source of Truth）

1. **全面使用 `@Observable`（Observation 框架）**
   - 凡支持 iOS 17+ 的项目，所有共享/可变模型一律使用 `@Observable`（`@MainActor @Observable final class ...`）。
   - **禁止**在新代码中使用 `ObservableObject`、`@Published`、`@StateObject`、`@ObservedObject`、`@EnvironmentObject`。
2. **严格遵守属性包装器所有权决策树**
   - **只读输入值** → 普通 `let`（不要包成 `@State`）
   - **视图私有的本地值状态 / 本视图创建的 `@Observable` 实例** → `private @State`
   - **需要双向修改父视图的值类型状态** → `@Binding`
   - **需要从父视图传入或环境获取的 `@Observable` 对象生成 `$binding`** → `@Bindable`（仅在需要 `$model.prop` 时声明）
   - **跨层级注入的共享 `@Observable` 服务 / 系统环境值** → `@Environment(Store.self)` / `@Environment(\.dismiss)`
3. **派生状态一律用计算属性，绝不存冗余 `@State`**
   - 能由已有状态算出来的值（如过滤列表、计数、`isValid`、格式化文本），必须是**计算属性**，严禁再建一个 `@State` 然后用 `.onChange` / `.onAppear` 手动同步。
4. **严禁“主动触发刷新”的命令式黑魔法**
   - 禁止用 `.id(refreshUUID)` 强制销毁重建整棵视图树；
   - 禁止定义 `var reloadTrigger = 0` 来“踹一脚”刷新界面；
   - 禁止手动调用 `objectWillChange.send()`；
   - 禁止在 `body` 求值期间修改任何 `@State` 或 `@Observable` 属性。

---

## 2. 避免无效重绘与主线程阻塞

1. **`View.body` 必须绝对轻量且纯**
   - 禁止在 `body` 内做磁盘 I/O、JSON 编解码、正则表达式编译、创建 `DateFormatter` / `NumberFormatter`、大数组排序/深拷贝或同步网络请求。
2. **利用 `@Observable` 的属性级追踪做细粒度子视图拆分**
   - `@Observable` 只在某个 View 的 `body` **实际读取了某属性**时才会订阅该属性。
   - 把频繁变化的状态（如搜索框文本、倒计时、滚动进度）隔离在最小子视图内，避免整个大页面跟着高频重绘。
3. **异步加载绑定视图生命周期**
   - 使用 `.task` / `.task(id: query)` 替代 `.onAppear { Task { ... } }`，视图消失或 `id` 变化时自动取消旧任务。
4. **列表与集合渲染纪律**
   - 大列表使用 `List` 或 `LazyVStack` / `LazyHStack`；
   - `ForEach` 必须使用稳定、唯一的 `Identifiable.id`，严禁在 `body` 中现场生成 `UUID()` 当 ID，也不要拿可变数组下标或重复文本当 `id: \.self`；
   - 禁止用 `AnyView` 擦除类型（会破坏 SwiftUI 结构标识和 diff 性能），改用 `@ViewBuilder` 或泛型。

---

## 3. 现代 SwiftUI API 替换清单（禁止生成过时 API）

| 禁止的旧 API | 必须使用的现代 API |
| :--- | :--- |
| `NavigationView` | `NavigationStack` / `NavigationSplitView` + `navigationDestination(for:)` |
| `foregroundColor(_:)` | `foregroundStyle(_:)` |
| `cornerRadius(_:)` | `clipShape(.rect(cornerRadius:))` |
| `ObservableObject` / `@StateObject` / `@Published` | `@Observable` + `@State` / `@Bindable` / `@Environment` |
| `.tabItem { ... }` | `Tab("标题", systemImage: "...") { ... }`（iOS 18+） |
| 手写 `EnvironmentKey` 样板代码 | `@Entry` 宏（iOS 18+） |
| `onChange(of: x) { newVal in }`（单参旧版） | `onChange(of: x) { oldValue, newValue in }` |
| `GeometryReader` 仅用于拿尺寸/位置 | `containerRelativeFrame` / `onGeometryChange` / `visualEffect` |
| `PreviewProvider` | `#Preview { ... }` |
| `UIScreen.main.bounds` | 环境尺寸 / `containerRelativeFrame` / `GeometryProxy` |

> 若项目最低版本为 **iOS 26+**，优先遵循系统原生的 Liquid Glass、自适应 Toolbar/TabBar 与标准语义材质，不要硬编码旧式固定高度或自定义半透明毛玻璃去覆盖系统原生控件。
