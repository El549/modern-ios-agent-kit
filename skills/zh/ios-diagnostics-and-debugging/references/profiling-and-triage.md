# iOS 运行时排错与 Instruments 诊断参考手册

## 1. 定位 SwiftUI 无效重绘：`Self._printChanges()`

当怀疑某个页面滑动掉帧或 CPU 异常偏高时，在可疑视图的 `body` 顶部**临时**加入：

```swift
var body: some View {
    #if DEBUG
    let _ = Self._printChanges()
    #endif
    // ...
}
```

- 如果控制台不断刷出 `@self changed`：说明父视图每次重建都传入了不等价的闭包/引用对象或新 ID。
- 如果刷出 `_store changed`：说明该视图直接读取了 `@Observable` 上高频变化的属性，需要把那一行拆到独立小 Subview。
- **排错结束后务必删除 `Self._printChanges()`。**

---

## 2. 主线程阻塞与 Watchdog (`0x8badf00d`) 快速排查清单

1. **启动阶段卡死**：检查 `App.init()`、首屏 `.onAppear` / 同步 `ModelContainer` 迁移、同步读取大配置文件；把非首屏初始化延后到首帧后的 `.task`。
2. **滚动卡顿**：
   - 检查 Cell 内是否有同步图片加载/4K 原图直接渲染（改用后台 `preparingThumbnail(of:)` 下采样）；
   - 检查是否用 `VStack` 替代了 `LazyVStack` / `List` 一次性渲染几百行；
   - 检查是否在 `body` 中执行 `.sorted` / `.filter` / `DateFormatter()`。
3. **Swift 6.2 `DefaultActorIsolation = MainActor` 隐蔽卡顿**：
   - 普通 `func parseHeavyData() async` 在默认 MainActor 隔离下不会自动切后台！必须显式标注 `@concurrent` 或放进独立 `actor`。

---

## 3. 内存泄漏 4 个高发源头与修复模板

### 源头 A：非 SwiftUI 对象里的长生命周期 `Task` 强持有 `self`
```swift
// ❌ 强引用 self 导致对象永不释放
observeTask = Task {
    for await msg in stream {
        self.handle(msg)
    }
}

// ✅ 弱引用 self + deinit 取消
observeTask = Task { [weak self] in
    for await msg in stream {
        guard let self else { break }
        await self.handle(msg)
    }
}
```

### 源头 B：`AsyncStream` 忘记 `onTermination`
每次桥接回调/定位/通知到 `AsyncStream` 时，必须实现 `continuation.onTermination` 释放 observer / delegate / token。

### 源头 C：在 `View` 结构体里每次 `body` 重新实例化重对象
`@State private var store = MyStore()` 仅在首次创建时初始化；绝不要在 `body` 或子视图 `init` 里直接 `let store = MyStore()`。

---

## 4. Xcode Instruments 推荐模板速查

| 现象 | 首选 Instruments 模板 | 关注指标 |
| :--- | :--- | :--- |
| 滑动掉帧 / 界面假死 | **Hangs** + **Time Profiler** | Main Thread > 16.6ms（60Hz）/ > 8.3ms（120Hz）调用栈 |
| SwiftUI 页面发热耗电 | **SwiftUI**（View Body / View Properties） | 高频 `body` 重算次数与长耗时 View |
| 内存持续上涨不回落 | **Leaks** + **Allocations**（Mark Generation） | 反复进出同一页面后未释放的对象实例 |
| 电量消耗异常 | **Energy Log** / **CPU Counters** | 后台常驻 Timer、高频定位或持续动画 |
