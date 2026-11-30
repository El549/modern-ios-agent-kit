# Swift 6.2 Approachable Concurrency 与迁移深度指南

Swift 6.2 引入的 **Approachable Concurrency** 大幅改变了并发心智模型：从“到处乱跳后台线程 + 满屏 `Sendable` 报错”演进为“**默认留在调用者隔离域，仅对真正重计算显式声明并发**”。

---

## 1. 先检查工程的隔离默认配置

写并发代码前，先通过 Xcode MCP `GetTargetBuildSettings` 确认目标 Target 是否启用了：
- `SWIFT_VERSION = 6`
- `SWIFT_DEFAULT_ACTOR_ISOLATION = MainActor`（Xcode 26/27 新建 App 模板常用默认）
- `SWIFT_UPCOMING_FEATURE_NONISOLATED_NONSENDING_BY_DEFAULT = YES`

> **关键影响**：开启 `DefaultActorIsolation = MainActor` 后，未显式标注隔离域的类型与函数默认运行在 `@MainActor`——这意味着**无意间把重计算写进普通 `async` 函数，现在可能会留在主线程跑并导致卡顿！**

---

## 2. Swift 6.2 核心关键字精准用法

### 2.1 `nonisolated(nonsending)`：留在调用者隔离域，零多余线程切换
适用于轻量异步编排函数（例如只做网络等待、组合数据，不需要切去后台线程池）：
```swift
// ✅ 留在调用者的 Actor 上执行，即使传入非 Sendable 参数也安全
nonisolated(nonsending)
func formatSummary(for draft: MutableDraft) async -> String {
    await Task.yield()
    return "\(draft.title) (\(draft.itemCount))"
}
```

### 2.2 `@concurrent`：显式把重计算卸到后台协作线程池
凡涉及大 JSON 解码、图片下采样、加密压缩、复杂排序过滤、本地大文件 I/O，**必须显式使用 `@concurrent`（或独立 `actor`）离开主线程**，绝不要再用 `Task.detached` 凑合：
```swift
struct MediaProcessor {
    // ✅ 明确保证脱离 @MainActor，在后台协作线程池运行
    @concurrent
    static func downsampleImage(at url: URL, maxPixelSize: Int) async throws -> CGImage {
        try Task.checkCancellation()
        // 耗时磁盘读取与图像解码完全在后台完成
        return try decodeThumbnail(url: url, maxPixelSize: maxPixelSize)
    }
}
```

### 2.3 `sending`：安全转移非 `Sendable` 对象所有权
替代懒惰的 `@unchecked Sendable`！当一个非 `Sendable` 对象在原处创建后不再使用，需要移交给另一个 Actor 处理时，用 `sending` 让编译器通过 Region-Based Isolation 静态证明零数据竞争：
```swift
final class ExportBuffer { // 非 Sendable
    var rows: [String] = []
}

actor FileExporter {
    func write(_ buffer: sending ExportBuffer, to url: URL) throws {
        let output = buffer.rows.joined(separator: "\n")
        try output.write(to: url, atomically: true, encoding: .utf8)
    }
}

func runExport(exporter: FileExporter, url: URL) async throws {
    let buffer = ExportBuffer()
    buffer.rows.append("id,title")
    try await exporter.write(buffer, to: url)
    // 移交后此处不可再访问 buffer，编译器静态保证安全
}
```

### 2.4 `Synchronization.Mutex`（iOS 18+）：确实需要同步锁时的现代标准
绝大多数共享状态应优先用 `actor`。仅当高频微秒级同步读取（例如音频回调、底层缓存计数）无法挂起 `await` 时，使用标准 `Mutex` 替代 `NSLock` / `DispatchQueue.sync`：
```swift
import Synchronization

final class MetricsCounter: Sendable {
    private let count = Mutex(0)

    func increment() {
        count.withLock { $0 += 1 }
    }

    var currentValue: Int {
        count.withLock { $0 }
    }
}
```

### 2.5 `Task.immediate`（Swift 6.2）
当你需要启动一个异步任务并希望其**同步立即执行到第一个 `await` 挂起点**（消除 `Task { ... }` 排入队列导致的 1 帧 UI 闪烁或顺序抖动）时使用：
```swift
Task.immediate {
    isLoading = true // 同步立即生效，无首帧抖动
    defer { isLoading = false }
    items = try await service.fetchItems()
}
```

---

## 3. Swift 6 严格并发常见报错与正确解法（禁止暴力绕过）

| 常见编译器报错 | ❌ 禁止的偷懒做法 | ✅ 正确工程解法 |
| :--- | :--- | :--- |
| Type `Foo` does not conform to `Sendable` | 直接加 `: @unchecked Sendable` | 优先改为不可变 `struct` / `enum`；或用 `actor` / `sending` / `Mutex` |
| Call to main actor-isolated method in synchronous nonisolated context | 随意套 `Task.detached` | 将调用方标记 `@MainActor` 或改为 `async` 并 `await` |
| Static property is not concurrency-safe | 加 `nonisolated(unsafe)` | 改为不可变 `let`（且类型为 `Sendable`），或移入 `@MainActor` / `actor` |
| 第三方旧 SDK 未适配 Swift 6 Sendable | 关闭整个 Target 的严格检查 | 仅对该模块使用 `@preconcurrency import LegacySDK` |

---

## 4. `Task` 生命周期与内存泄漏防线

- **长循环监听任务必须可取消且避免强持有循环引用**：
  ```swift
  // ✅ SwiftUI 视图直接用 .task，视图消失自动取消
  .task {
      for await event in eventBus.stream() {
          handle(event)
      }
  }
  ```
- 若在非 SwiftUI 类（如 Store/Service）中保存 `private var observeTask: Task<Void, Never>?`，必须在 `deinit` 或 `stop()` 中调用 `observeTask?.cancel()`，且长循环内使用 `[weak self]`，防止对象永远无法释放！
