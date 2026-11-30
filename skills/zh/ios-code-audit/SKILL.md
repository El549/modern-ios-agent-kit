---
name: ios-code-audit
description: >-
  现代 iOS 代码合规与反模式自检清单。当用户要求审查/重构 iOS 代码、排查卡顿与主线程阻塞、
  或完成一个大功能准备提交前自查时，读取并执行本 Skill。
---

# 现代 iOS 代码反模式自检清单

执行审计时，按以下 6 个维度逐项扫描（优先使用 Xcode MCP `XcodeGrep` 或搜索工具），给出具体文件行号与现代化重构方案。

## 1. 工程与配置红线
- [ ] 是否出现了未经请求的独立 `Info.plist` 新增或 `GENERATE_INFOPLIST_FILE = NO`？
- [ ] 是否存在手工修改 `project.pbxproj` 的脏改动（尤其是破坏 `PBXFileSystemSynchronizedRootGroup`）？
- [ ] 是否新增了老式 `XCTestCase` 单元测试（应为 Swift Testing）或 `PreviewProvider`（应为 `#Preview`）？

## 2. SwiftUI 响应式数据流反模式
快速检索关键词：`ObservableObject`、`@StateObject`、`@ObservedObject`、`@Published`、`@EnvironmentObject`、`objectWillChange`、`.id(UUID`
- [ ] 新代码是否仍在使用 `ObservableObject` 体系而非 `@Observable`？
- [ ] 是否存在冗余 `@State` 存储派生值并用 `.onChange` / `.onAppear` 同步？
- [ ] 是否存在用 `UUID()` 或计数器强刷视图树的命令式写法？
- [ ] 是否误把父视图只读入参拷贝进子视图 `@State`？

## 3. 声明式动画反模式
快速检索关键词：`Timer.publish`、`scheduledTimer`、`CADisplayLink`、`\.animation(\.`
- [ ] 是否用 `Timer` 或 `Task.sleep` 循环逐帧修改 `@State` 手搓动画？
- [ ] 是否使用了已废弃的无 `value:` 参数的 `.animation(...)`？
- [ ] 大幅动画是否忽略了 `accessibilityReduceMotion`？

## 4. 主线程阻塞与无效重绘
快速检索关键词：`DateFormatter()`、`NumberFormatter()`、`Data(contentsOf:`、`AnyView`、`UIScreen.main`
- [ ] `View.body` 内是否存在格式化器分配、同步 I/O、正则编译、大数组排序/过滤？
- [ ] 高频变化属性是否被直接读在顶层容器 `body` 里导致整页重绘？
- [ ] `ForEach` 是否使用了不稳定 ID（如内联 `UUID()` 或可变下标）？
- [ ] 是否用 `.onAppear { Task { ... } }` 替代了自动取消的 `.task(id:)`？

## 5. Swift 6 现代并发反模式
快速检索关键词：`DispatchQueue`、`DispatchGroup`、`DispatchSemaphore`、`OperationQueue`、`@unchecked Sendable`、`nonisolated(unsafe)`、`Task.detached`
- [ ] 新代码是否混入了 GCD / `OperationQueue` / 多层 completion 回调？
- [ ] 是否在 `@MainActor` 中直接跑同步重计算 / JSON 大解码 / 图片处理？
- [ ] 是否存在无正当同步理由的 `@unchecked Sendable` 暴力消警告？
- [ ] 长异步任务是否漏掉 `Task.checkCancellation()` 协作取消？

## 6. 过时 SwiftUI API 清理
快速检索关键词：`NavigationView`、`foregroundColor`、`cornerRadius(`、`tabItem`
- [ ] 是否已替换为 `NavigationStack`、`foregroundStyle`、`clipShape(.rect(cornerRadius:))`、`Tab` API？

## 输出格式要求
按 **严重程度（阻断主线程/数据竞争 > 工程结构破坏 > 过时写法）** 分组列出问题，每条包含：`文件:行号`、问题根因、以及可直接落地的现代替换方案。
