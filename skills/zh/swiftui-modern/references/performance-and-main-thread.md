# SwiftUI 性能优化与防主线程阻塞指南

## 1. 为什么 AI 写出的 SwiftUI 容易卡顿或阻塞主线程？

常见 5 大根源：
1. **整棵大树一起重绘**：把高频变化状态（如搜索输入、拖拽偏移、计时器）直接读在顶层容器 `body` 里，导致页面所有无关子视图每秒重算 60–120 次。
2. **`body` 内做重计算**：每次视图刷新都重新创建 `DateFormatter`、编译正则、做 $O(N \log N)$ 排序过滤或同步读 `UserDefaults` / 文件。
3. **主线程跑同步重活**：在 `@MainActor` 方法里直接解码大 JSON、压缩图片、跑大量数据库聚合。
4. **滥用 `.id(UUID())` / 非稳定 ID**：每次刷新销毁并重建全部底层渲染节点，丢弃滚动位置与动画状态。
5. **在 `.onAppear` 裸起未管理 `Task`**：页面快速切换时并发请求堆积、反复回写状态引起抖动。

---

## 2. 细粒度拆分隔离重绘

### ❌ 高频状态污染整页
```swift
struct DashboardView: View {
    @State private var model = DashboardModel()

    var body: some View {
        VStack {
            Text("倒计时：\(model.elapsedSeconds)") // 每秒变化
            ExpensiveChartView(points: model.chartPoints) // 跟着每秒无效重算 body！
            HeavyListView(items: model.items)
        }
    }
}
```

### ✅ 将高频读取隔离开
```swift
struct DashboardView: View {
    @State private var model = DashboardModel()

    var body: some View {
        VStack {
            ElapsedBadge(model: model) // 仅此小视图读取 elapsedSeconds
            ExpensiveChartView(points: model.chartPoints)
            HeavyListView(items: model.items)
        }
    }
}

private struct ElapsedBadge: View {
    let model: DashboardModel
    var body: some View {
        Text("倒计时：\(model.elapsedSeconds)")
            .contentTransition(.numericText())
    }
}
```

---

## 3. 禁止在 `body` 内做重计算与格式化对象分配

### ❌ 每次刷新都创建 `DateFormatter` 并全量排序
```swift
var body: some View {
    let formatter = DateFormatter() // ❌ 昂贵分配
    formatter.dateStyle = .medium
    let sorted = items.sorted { $0.updatedAt > $1.updatedAt } // ❌ 每次重绘全量排序
    return List(sorted) { Text(formatter.string(from: $0.updatedAt)) }
}
```

### ✅ 使用现代 `FormatStyle` 与缓存/后台预处理
```swift
var body: some View {
    List(store.sortedItems) { item in
        Text(item.updatedAt, format: .dateTime.year().month().day()) // ✅ 轻量值类型 FormatStyle
    }
}
```

---

## 4. `.task(id:)` 替代 `.onAppear` + 手动防抖与取消

```swift
struct SearchResultsView: View {
    @State private var query = ""
    @State private var results: [SearchResult] = []
    @Environment(SearchService.self) private var service

    var body: some View {
        List(results) { ResultRow(result: $0) }
            .searchable(text: $query)
            .task(id: query) {
                let trimmed = query.trimmingCharacters(in: .whitespacesAndNewlines)
                guard !trimmed.isEmpty else {
                    results = []
                    return
                }
                // 防抖：query 变化时旧任务会被自动 cancel
                try? await Task.sleep(for: .milliseconds(250))
                guard !Task.isCancelled else { return }
                results = (try? await service.search(trimmed)) ?? []
            }
    }
}
```

---

## 5. 布局与渲染快查表

- **用 `onGeometryChange` / `containerRelativeFrame` / `visualEffect` 替代 `GeometryReader`**：避免不必要的两遍布局计算和尺寸撑爆。
- **图像解码下移后台**：大列表缩略图使用异步下采样（`CGImageSourceCreateThumbnailAtIndex` / `preparingThumbnail(of:)`）在后台完成后再赋值显示，禁止在主线程直接把 4K 原图塞进小卡片。
- **使用 `.drawingGroup()` 需谨慎**：仅针对复杂矢量/Canvas 合成，切勿对普通表单或滚动列表乱加。
