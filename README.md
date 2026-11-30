# Modern iOS Agent Kit

> 面向现代 Apple / iOS 开发的跨 AI Agent 工程规范与 Skills 套件，默认 **iOS 26+ · 中文**（同时支持 English 与 iOS 17–27+）。

---

## 快速开始

在 iOS 项目（或包含 iOS 子项目的工程）根目录执行：

```bash
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash
```

### 执行后会做什么

1. **在线拉取并清理**：从 GitHub 拉取最新规范至系统临时目录运行，结束后自动删除临时文件，不在本机安装任何常驻脚本。
2. **交互式配置**：自动探测当前工程的 `IPHONEOS_DEPLOYMENT_TARGET`，引导确认目标平台、最低系统版本、规范语言、适用 Harness、架构与测试偏好、Xcode MCP 策略及 Git 追踪方式。
3. **生成规范与 Skills**：在当前项目根目录写入 `AGENTS.md`（保留你已有的自定义备注）与 `.agents/skills/`；按所选 Harness 可选额外生成 `CLAUDE.md`、`.claude/skills/`、`.cursor/rules/modern-ios.mdc` 或单文件汇总 `.agents/ios-rules-bundled.md`，并按需现场导出本机 Xcode 官方 Agent Skills 合并进来。
4. **安全处理 Git**：默认将生成文件写入当前仓库的 `.git/info/exclude`（仅本机忽略，不改 `.gitignore`、不脏 `git status`）；不修改任何业务源码。

---

## 核心解决的问题

| 领域 | 规范约束 |
| :--- | :--- |
| **Xcode 工具链** | 优先使用 Xcode 27 MCP（`BuildProject`、`RenderPreview`、`AddInfoPlist` 等），无 MCP 环境安全降级 |
| **Info 与工程结构** | 遵循 `GENERATE_INFOPLIST_FILE = YES` 与 `PBXFileSystemSynchronizedRootGroup`，禁止新建多余 `Info.plist` 或手改 `project.pbxproj` |
| **SwiftUI 数据流** | 全面使用 `@Observable` 与计算派生状态，禁止 `ObservableObject` 及 `.id(UUID())` 等命令式强刷 |
| **声明式动画** | 使用 `withAnimation`、`PhaseAnimator`、`KeyframeAnimator` 等原生动画，禁止 `Timer` / 循环逐帧改状态 |
| **主线程与性能** | 保持 `View.body` 纯净轻量，细粒度拆分 Subview 隔离重绘，异步任务绑定 `.task(id:)` |
| **Swift 6 并发** | 使用结构化并发、`actor`、`@MainActor` 与 `Sendable`，淘汰 GCD / 回调嵌套并将重计算移出主线程 |
| **Git 协作** | 统一中文 Conventional Commits 与 `kebab-case` 分支命名规范 |

---

## 兼容性与特性

- **多 Harness 通用**：支持 Antigravity、Codex、Claude Code、Cursor、OpenCode、DeepSeek 及轻量/网页 Harness
- **原生 Xcode Skills 对齐**：自动检测并现场导出本机 Xcode 内置官方 Agent Skills 合并至 `.agents/skills/`
- **Git 友好**：默认写入 `.git/info/exclude` 仅本机生效，也可按需纳入仓库共享
- **零外部依赖**：仅需系统自带 `bash`、`curl` 与 `python3`

---

## 内置 Skills

| Skill | 职责 |
| :--- | :--- |
| `xcode-modern-workflow` | Xcode 27 MCP 工作流、同步目录、Build Settings Info 与 Swift Testing |
| `swiftui-modern` | `@Observable` 数据流、iOS 26 Liquid Glass、布局/导航避坑、无障碍与防重绘 |
| `swiftui-animations` | 声明式动画选型决策树、多阶段 / 关键帧动效与玻璃形变过渡 |
| `swift-concurrency` | Swift 6 / 6.2 Approachable Concurrency（`@concurrent`、`sending`、`Mutex`）与迁移 |
| `swiftdata-modern` | `@Model`、`#Index` / `#Unique`、`@ModelActor` 后台入库与 Schema 版本迁移 |
| `ios-diagnostics-and-debugging` | Xcode 27 MCP 诊断/设备交互、卡顿、内存泄漏与 Instruments 排查 |
| `ios-code-audit` | 8 维度代码审查与反模式自检清单 |

---

## 贡献与许可

提交与分支规范见 [CONTRIBUTING.md](./CONTRIBUTING.md) · 开源许可：[MIT](./LICENSE)
