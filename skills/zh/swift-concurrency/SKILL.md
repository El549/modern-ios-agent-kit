---
name: swift-concurrency
description: >-
  Swift 6 / 6.2 现代并发编程与数据竞争安全规范。凡编写异步逻辑、网络请求、后台计算、
  Actor、线程切换或桥接旧回调 API 前，必须读取本 Skill。
---

# Swift 6 现代并发与线程安全规范

本规范旨在彻底淘汰老旧的 GCD / 回调地狱写法，同时防止误把重计算留在 `@MainActor` 上造成主线程卡顿，确保代码在 Swift 6 严格并发检查下**零警告、零数据竞争**。

- 并发正反代码示例见 [references/concurrency-patterns.md](./references/concurrency-patterns.md)
- Swift 6.2 Approachable Concurrency（`DefaultActorIsolation`、`@concurrent`、`nonisolated(nonsending)`、`sending`、`Mutex`、`Task.immediate`）与迁移排查见 [references/swift-6-2-approachable-concurrency.md](./references/swift-6-2-approachable-concurrency.md)

---

## 1. 严格禁止的旧并发写法

在新代码中**禁止**使用以下遗留 API（除非桥接极少数尚未支持 async 的底层 C/ObjC 框架，且必须立即封装成 `async` / `AsyncStream`）：
- `DispatchQueue.main.async` / `DispatchQueue.global().async`
- `DispatchGroup` / `DispatchSemaphore`（尤其严禁在 Swift Concurrency 协作线程池上使用 `DispatchSemaphore.wait()`，会引发线程饥饿死锁！）
- `OperationQueue`
- 多层嵌套 `@escaping (Result<T, Error>) -> Void` 回调
- 无理由的 `Task.detached`（会丢弃结构化取消与优先级继承）

---

## 2. 结构化并发优先

1. **并行固定数量的异步操作** → 使用 `async let`；
2. **动态数量的并发扇出任务** → 使用 `withTaskGroup` / `withThrowingTaskGroup`；
3. **视图生命周期绑定的异步任务** → 使用 SwiftUI `.task` / `.task(id:)`，自动跟随视图销毁取消；
4. **协作式取消**：所有长循环、批量处理必须检查 `try Task.checkCancellation()` 或 `Task.isCancelled`。

---

## 3. `@MainActor` 纪律与防主线程阻塞

- **UI 状态与轻量协调放在 `@MainActor`**：View、Observable UI Store 标注 `@MainActor`。
- **重计算必须离开主线程**：JSON 大对象解码、图像处理/缩略图下采样、加密哈希、大文件读写、复杂排序聚合，**严禁直接写在 `@MainActor` 方法里同步执行**！
  - 使用独立 `actor`、或明确脱离主线程的 `nonisolated` 异步函数（在开启 Swift 6.2 Approachable Concurrency / `DefaultActorIsolation = MainActor` 的工程中，显式使用 `@concurrent` 标注后台执行函数）。
- **切忌在 `actor` 内出现可重入（Reentrancy）竞态**：跨 `await` 挂起点之后，重新校验 `actor` 内部状态，不要假设 `await` 前后状态未变。

---

## 4. `Sendable` 与共享可变状态纪律

1. 跨并发边界传递的数据模型优先设计为**不可变值类型**（`struct` / `enum`，天然满足 `Sendable`）。
2. 需要保护共享可变状态时，优先使用 **`actor`**；若因极低延迟同步访问必须使用锁，使用 Swift 标准 `Synchronization` 框架的 `Mutex`（iOS 18+）。
3. **严禁滥用 `@unchecked Sendable` 或 `nonisolated(unsafe)`** 来暴力消除编译器报错！只有当类型内部已有经过验证的同步机制（如 `Mutex`）且写明注释说明安全性时才允许使用。
