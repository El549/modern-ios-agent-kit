# SwiftUI 布局、导航与 iOS 26 Liquid Glass 指南

## 1. iOS 26 Liquid Glass 与自适应原生控件

面向 iOS 26+ 时，优先使用系统原生 Liquid Glass 与自适应导航控件，**不要**再手写硬编码高度的底部栏或叠加多层自定义模糊背景去伪造系统质感。

### 1.1 基础玻璃材质与按钮样式
```swift
HStack(spacing: 12) {
    Button("筛选") { showFilter = true }
        .buttonStyle(.glass)

    Button("新建任务") { createTask() }
        .buttonStyle(.glassProminent)
        .tint(.accentColor)
}

Text("今日已完成 8 项")
    .padding(.horizontal, 14)
    .padding(.vertical, 8)
    .glassEffect()
```

### 1.2 多玻璃控件融合与形变（`GlassEffectContainer` + `glassEffectID`）
多个相邻玻璃控件必须包裹在 `GlassEffectContainer` 中，既能合并渲染开销，又支持平滑形变过渡：
```swift
struct FloatingActionCluster: View {
    @Namespace private var glassNS
    @State private var expanded = false

    var body: some View {
        GlassEffectContainer(spacing: 16) {
            HStack(spacing: 12) {
                Button {
                    withAnimation(.snappy) { expanded.toggle() }
                } label: {
                    Image(systemName: expanded ? "xmark" : "plus")
                }
                .buttonStyle(.glassProminent)
                .glassEffectID("primary-toggle", in: glassNS)

                if expanded {
                    Button("语音记录", systemImage: "mic") { startVoice() }
                        .buttonStyle(.glass)
                        .glassEffectID("voice-action", in: glassNS)
                }
            }
        }
    }
}
```

### 1.3 浮动 TabBar 滚动收起 + 现代 `Tab` API
```swift
TabView {
    Tab("任务", systemImage: "checklist") {
        TaskListView()
    }
    Tab("日程", systemImage: "calendar") {
        CalendarView()
    }
    Tab("设置", systemImage: "gearshape") {
        SettingsView()
    }
}
.tabBarMinimizeBehavior(.onScrollDown)
```

### Liquid Glass 避坑清单
- **禁止“玻璃叠玻璃”**：不要把 `.glassEffect()` 嵌套在已经带玻璃背景的系统 Toolbar / TabBar / Sheet 控件上。
- **只用于浮层导航与控制层**：内容主体列表与卡片保持清晰高对比度底色，Liquid Glass 只用于悬浮控件、导航栏与交互操作层。
- **兼容低版本**：若项目最低版本低于 iOS 26，使用 `#available(iOS 26, *)` 封装最小扩展，低版本自然降级为 `.ultraThinMaterial` / `.borderedProminent`。

---

## 2. 现代布局体系（消除 `GeometryReader` 滥用与魔法数字）

| 场景 | ✅ 现代推荐方案 | ❌ 禁止的老写法 |
| :--- | :--- | :--- |
| 按容器比例设宽高 | `.containerRelativeFrame(.horizontal, count: 2, spacing: 12)` | `GeometryReader { geo in ... .frame(width: geo.size.width / 2) }` |
| 监听视图尺寸变化 | `.onGeometryChange(for: CGSize.self) { $0.size } action: { ... }` | `GeometryReader` + `PreferenceKey` 样板代码 |
| 随滚动位置做视差/缩放 | `.visualEffect { content, proxy in ... }` | `GeometryReader` 内改 `@State`（会触发死循环重绘！） |
| 空间不足自动换排版 | `ViewThatFits { HStack { ... }; VStack { ... } }` | `UIScreen.main.bounds.width < 390` 硬编码判断 |
| 对齐多列数据 | `Grid` / `GridRow` | 多层嵌套 `HStack` + 硬编码 `.frame(width: 80)` |
| 底部悬浮操作栏避让内容 | `.safeAreaInset(edge: .bottom) { ... }` | `ZStack` 盖住列表底部导致最后一行点不到 |

---

## 3. 导航与弹窗（Navigation & Presentation）经典深坑

### 3.1 禁止在懒加载 Cell 内部挂 `.navigationDestination`
```swift
// ❌ 错误：LazyVStack / List 的每个 Row 重复注册 navigationDestination，导致路由混乱和性能劣化
List(tasks) { task in
    NavigationLink(value: task) { TaskRow(task: task) }
        .navigationDestination(for: TaskItem.self) { TaskDetail(task: $0) }
}

// ✅ 正确：统一挂在 List / 容器外层（NavigationStack 内部顶层）
NavigationStack(path: $router.path) {
    List(tasks) { task in
        NavigationLink(value: task) { TaskRow(task: task) }
    }
    .navigationDestination(for: TaskItem.self) { task in
        TaskDetail(task: task)
    }
}
```

### 3.2 优先用 `.sheet(item:)` 替代 `.sheet(isPresented:)` + 可选模型
```swift
// ❌ 易出空白 Sheet Bug：isPresented 变 true 时 selectedTask 尚未同步或刚被清空
@State private var showSheet = false
@State private var selectedTask: TaskItem?

// ✅ 单一数据源：非 nil 自动弹出，关闭自动置 nil
@State private var editingTask: TaskItem?

var body: some View {
    List(tasks) { task in
        Button(task.title) { editingTask = task }
    }
    .sheet(item: $editingTask) { task in
        TaskEditorSheet(task: task)
    }
}
```

### 3.3 导航结构纪律
- 严禁在 `NavigationStack` 内再嵌套 `NavigationStack`。
- 多端（iPad / macOS）优先使用 `NavigationSplitView`，小屏 iPhone 自动折叠为栈导航。
- 弹窗内的导航独立拥有自己的 `NavigationStack`；退出用 `@Environment(\.dismiss) private var dismiss`。
