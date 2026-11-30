---
name: ios-diagnostics-and-debugging
description: >-
  现代 iOS 调试、卡顿排查、内存泄漏诊断、崩溃分析与 Xcode 27 MCP 设备交互验证工作流。
  凡遇到 UI 掉帧卡顿、主线程阻塞、崩溃日志、内存暴涨、测试失败或需要真机/模拟器自动化 UI 验证时，必须先读取本 Skill。
---

# 现代 iOS 调试、性能排查与设备验证规范

本规范用结构化的排查路径与 Xcode 27 MCP 诊断工具，替代“瞎猜改代码 + 满屏打 `print`”的低效调试方式。

详细排错手册见 [references/profiling-and-triage.md](./references/profiling-and-triage.md)。

---

## 1. Xcode 27 MCP 诊断与验证工具矩阵

只要环境已挂载 `xcode` MCP，按以下流程精准取证（禁止盲目抓整段几千行日志淹没上下文）：

| 场景 | 必须优先使用的 Xcode MCP 工具 |
| :--- | :--- |
| 单文件快速语法/并发诊断 | `XcodeRefreshCodeIssuesInFile`、`GetFileCompilerFlags` |
| 编译报错精确定位 | `BuildProject` → 仅当失败时查 `GetBuildLog` |
| 静态界面视觉核验 | `RenderPreview`（改完 UI 必须渲染看一眼） |
| 模拟器/设备交互验证 | `DeviceInteractionStartWorkspaceSession` → `DeviceInteractionInstallAndRun` → `DeviceInteractionSynthesize` → `DeviceInteractionEndSession` |
| 运行时日志与断点调试 | `GetConsoleOutput`、`InvokeDebuggerCommand` |
| 线上崩溃与性能遥测 | `GetTopCrashIssues`、`GetCrashIssueLogs`、`GetTopFieldPerformanceIssues`、`GetFieldPerformanceIssueLogs` |

---

## 2. 四大高频运行时故障的标准定位路径

1. **主线程卡顿 / 掉帧 / Watchdog 杀进程（`0x8badf00d`）**
   - 先查是否有同步磁盘/网络 I/O、大 JSON 解码、图片解码或 SwiftData 批量写入跑在 `@MainActor` / `mainContext`；
   - 再查是否开启了 Swift 6.2 `DefaultActorIsolation = MainActor` 导致普通 `async` 重计算函数留在了主线程（改加 `@concurrent` 或移入后台 `actor`）。
2. **SwiftUI 异常高频重绘**
   - 调试定位时临时在可疑视图的 `body` 首行加 `let _ = Self._printChanges()`（查完务必删除！），精确找出究竟是哪个属性变更触发了整树重绘；
   - 把高频属性读操作抽进最小 Subview，并核查是否混用了 `.id(UUID())` 或在 `body` 内创建了引用类型对象。
3. **内存泄漏与循环引用**
   - 重点排查：① `Task { for await ... }` 无限循环强持有 `self` 且未在 `deinit`/`stop()` 中 `cancel()`；② `AsyncStream` 缺少 `continuation.onTermination` 清理回调；③ 遗留 `NotificationCenter` / `Delegate` / escaping 闭包强引用。
4. **并发死锁与竞态异常**
   - 检查协作线程池中是否混入了 `DispatchSemaphore.wait()` / 同步锁等待异步结果；
   - 检查 `actor` 内部跨 `await` 挂起点前后是否遗漏状态重验（Actor Reentrancy）。

---

## 3. 禁止的调试坏习惯

- 禁止在最终代码里残留 `Self._printChanges()`、临时 `print(...)` 调试噪音或写死的测试跳过标记；
- 禁止未复现根因就靠加 `DispatchQueue.main.asyncAfter` / `Task.sleep` 延迟“掩盖”竞态 Bug！
