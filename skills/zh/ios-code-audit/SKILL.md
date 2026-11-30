---
name: ios-code-audit
description: >-
  现代 iOS 全维度代码合规与反模式自检清单。当用户要求审查/重构 iOS 代码、排查卡顿与主线程阻塞、
  检查内存泄漏或完成大功能准备提交前自查时，读取并执行本 Skill。
---

# 现代 iOS 代码反模式自检清单

执行审计时，按以下 8 个维度逐项扫描（优先使用 Xcode MCP `XcodeGrep` 或工作区搜索），给出具体文件行号与现代化重构方案。

## 1. 工程与配置红线
- [ ] 是否出现了未经请求的独立 `Info.plist` 新增或 `GENERATE_INFOPLIST_FILE = NO`？
- [ ] 是否存在手工修改 `project.pbxproj` 的脏改动（破坏 `PBXFileSystemSynchronizedRootGroup`）？
- [ ] 是否新增了老式 `XCTestCase` 单元测试（应为 Swift Testing）、`.strings`（应为 `.xcstrings`）或 `PreviewProvider`（应为 `#Preview`）？

## 2. SwiftUI 响应式数据流反模式
快速检索：`ObservableObject`、`@StateObject`、`@ObservedObject`、`@Published`、`@EnvironmentObject`、`objectWillChange`、`.id(UUID`
- [ ] 新代码是否仍在使用 `ObservableObject` 体系而非 `@Observable`？
- [ ] 是否存在冗余 `@State` 存储派生值并用 `.onChange` / `.onAppear` 同步？
- [ ] 是否存在用 `UUID()` 或计数器强刷视图树的命令式写法？
- [ ] 是否误把父视图只读入参拷贝进子视图 `@State`？

## 3. 声明式动画反模式
快速检索：`Timer.publish`、`scheduledTimer`、`CADisplayLink`、`\.animation(\.`
- [ ] 是否用 `Timer` 或 `Task.sleep` 循环逐帧修改 `@State` 手搓动画？
- [ ] 是否使用了已废弃的无 `value:` 参数的 `.animation(...)`？
- [ ] 大幅动画是否忽略了 `accessibilityReduceMotion`？

## 4. 主线程阻塞、无效重绘与内存泄漏
快速检索：`DateFormatter()`、`NumberFormatter()`、`Data(contentsOf:`、`AnyView`、`UIScreen.main`、`Self._printChanges`
- [ ] `View.body` 内是否存在格式化器分配、同步 I/O、正则编译、大数组排序/过滤？
- [ ] 高频变化属性是否被直接读在顶层容器 `body` 里导致整页重绘？
- [ ] `ForEach` 是否使用了不稳定 ID（如内联 `UUID()` 或可变下标）？
- [ ] 是否用 `.onAppear { Task { ... } }` 替代了自动取消的 `.task(id:)`？
- [ ] 长生命周期 `Task` 循环或 `AsyncStream` 是否漏掉 `[weak self]`、`cancel()` 或 `onTermination`？

## 5. Swift 6 / 6.2 现代并发反模式
快速检索：`DispatchQueue`、`DispatchGroup`、`DispatchSemaphore`、`OperationQueue`、`@unchecked Sendable`、`nonisolated(unsafe)`、`Task.detached`
- [ ] 新代码是否混入了 GCD / `OperationQueue` / 多层 completion 回调？
- [ ] 在启用 `DefaultActorIsolation = MainActor` 时，重计算 `async` 函数是否漏标 `@concurrent` 或未移入后台 `actor` 导致阻塞主线程？
- [ ] 是否存在无正当同步理由（未用 `Mutex` 等验证保护）的 `@unchecked Sendable` 暴力消警告？
- [ ] 长异步任务是否漏掉 `Task.checkCancellation()` 协作取消？

## 6. SwiftData 持久化与并发安全
快速检索：`mainContext.insert`、`ModelContext`
- [ ] 是否在 `@MainActor` / `mainContext` 上循环执行大批量插入或网络同步（应改用 `@ModelActor` 分批入库）？
- [ ] 是否跨 Actor/线程传递了 `@Model` 实例或 `ModelContext`（应传 `PersistentIdentifier` 或 `Sendable` DTO）？
- [ ] 高频查询字段是否漏加 `#Index`，Schema 变更是否缺少 `VersionedSchema` / `SchemaMigrationPlan`？

## 7. 布局、导航、iOS 26 Liquid Glass 与无障碍
快速检索：`NavigationView`、`foregroundColor`、`cornerRadius(`、`tabItem`、`onTapGesture`、`\.frame\(height:`
- [ ] 是否仍有废弃 API（`NavigationView`、`foregroundColor`、`cornerRadius`、`.tabItem`）？
- [ ] 是否把 `.navigationDestination` 误挂在懒加载 `ForEach` / `List` Row 内部，或嵌套了 `NavigationStack`？
- [ ] 是否用 `.sheet(isPresented:)` + 可选模型导致空白弹窗隐患（应改用 `.sheet(item:)`）？
- [ ] iOS 26+ 是否存在“玻璃叠玻璃”或相邻玻璃控件漏包 `GlassEffectContainer`？
- [ ] 纯图标按钮是否缺少可读标签，含文字卡片是否写死固定 `.frame(height:)` 阻断 Dynamic Type？

## 8. 调试残留检查
- [ ] 是否残留 `Self._printChanges()`、临时 `print(...)` 或靠 `Task.sleep` 掩盖的竞态补丁？

## 输出格式要求
按 **严重程度（阻断主线程/数据竞争/崩溃风险 > 工程结构破坏 > 过时写法/无障碍缺陷）** 分组列出问题，每条包含：`文件:行号`、问题根因、以及可直接落地的现代替换方案。
