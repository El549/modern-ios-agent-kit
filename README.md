# Modern iOS Agent Kit

面向现代 Apple / iOS 开发的 **跨 AI / 跨 Harness 工程规范与 Agent Skills 套件**（默认 **iOS 26+ / 中文**，同时完整支持 **English** 及 **iOS 17–27+**）。

**零安装、不往本机装脚本**：每次运行直接从 GitHub 拉取最新版本到临时目录执行，用完自动清理，保证永远拿到最新规范。

专门解决 AI 写 iOS 代码时频繁回退到老旧设计的 7 大通病：
1. 盲目在终端跑老式 `xcodebuild`，而不用最新 **Xcode 27 MCP**（`BuildProject`、`RenderPreview`、`AddInfoPlist` 等）；
2. 动辄新建独立 `Info.plist` 文件，破坏现代 `GENERATE_INFOPLIST_FILE = YES` + Build Settings；
3. 手工编辑 `project.pbxproj` 挂文件引用，破坏 Xcode 16+ `PBXFileSystemSynchronizedRootGroup` 自动同步目录；
4. SwiftUI 仍写老式 `ObservableObject` / `@StateObject` / `@Published`，甚至用 `.id(UUID())` 等命令式黑魔法强刷界面；
5. 用 `Timer` / `Task.sleep` 循环逐帧改 `@State` 手搓动画，而不用原生声明式动画（`withAnimation` / `PhaseAnimator` / `KeyframeAnimator` / `.symbolEffect`）；
6. 在 `View.body` 内做重计算、大数组排序、格式化器分配，或高频状态污染根视图导致主线程卡顿与无效重绘；
7. 仍写老式 GCD（`DispatchQueue` / `DispatchGroup` / 回调嵌套），不用 Swift 6 结构化并发、Actor 与 `@MainActor` 隔离纪律。

---

## 核心特性

- **零本机安装，永远最新**：直接通过一条 `curl | bash` 从 GitHub 运行，不在 `~/.local/bin` 或 `$HOME` 留任何常驻脚本，换任何新 Mac 都能秒用。
- **一处真源，全 AI / Harness 通用**：兼容 **Antigravity、Codex、Claude Code、Cursor、OpenCode、DeepSeek 及任意轻量/网页 Harness**。
- **不踩沙箱与 `.git` 边界坑**：同步进项目根目录（`AGENTS.md` + `.agents/skills/`），任何沙箱都能直接读取；非 iOS 项目零污染。
- **交互式向导（默认 iOS 26+ / 中文）**：自动探测当前项目 `IPHONEOS_DEPLOYMENT_TARGET`，逐步选择语言、最低版本、适用 Harness、架构、MCP 策略与 Git 追踪方式。
- **自动对接本机 Xcode 27 官方 Skills**：运行初始化时自动调用本机 `xcrun agent skills export` 现场导出 Apple 官方内置 Skills 并合并（零版权风险、自动追新 Xcode 版本）。
- **零外部依赖**：仅依赖 macOS 原生 `bash` + `curl` + `python3`，无需安装 Node 或 Homebrew。
- **默认不污染 Git**：默认写入 `.git/info/exclude`（仅本机忽略，不改团队 `.gitignore`、不脏 `git status`）；也支持一键提交给团队共享。

---

## 快速开始（1 条命令，无需本机安装）

在任意 iOS 项目（或包含 iOS 子项目的工程）根目录执行：

```bash
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash
```

按终端向导提示回车（或逐项自定义）即可完成初始化。

---

## 常用参数（直接通过 `bash -s --` 透传）

```bash
# 一键使用全部默认配置（中文 + iOS 26+ + Antigravity/Codex/DeepSeek + 本地隐藏）
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --yes

# 按当前项目已保存的选项，从 GitHub 拉取最新规范无痛刷新
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --update

# 重新走一遍交互向导修改选项
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --reconfigure

# 直接指定参数（示例：英文 + iOS 18+ + 全 Harness + 纳入 Git 追踪）
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/run.sh | bash -s -- --yes --lang en --min-ios 18 --harnesses all --track
```

---

## 目录结构

```text
modern-ios-agent-kit/
├── run.sh                          # GitHub 在线即用入口（零安装、临时目录执行后自动清理）
├── CONTRIBUTING.md                 # 仓库分支与中文提交规范
├── bin/
│   ├── ios-agent-init              # 本地调试入口（克隆仓库开发时使用）
│   └── lib/init.py                 # 零依赖 Python 3 交互向导与同步引擎
├── templates/
│   ├── zh/AGENTS.md.tmpl           # 中文硬红线、Git 规范与 Skill 路由模板
│   └── en/AGENTS.md.tmpl           # 英文硬红线、Git 规范与 Skill 路由模板
└── skills/
    ├── zh/                         # 中文深度 Skills（含 references/ 正反代码例）
    │   ├── xcode-modern-workflow/
    │   ├── swiftui-modern/
    │   ├── swiftui-animations/
    │   ├── swift-concurrency/
    │   └── ios-code-audit/
    └── en/                         # 英文深度 Skills
        ├── xcode-modern-workflow/
        ├── swiftui-modern/
        ├── swiftui-animations/
        ├── swift-concurrency/
        └── ios-code-audit/
```

---

## 贡献与 Git 规范

本仓库采用**全中文 Conventional Commits** 提交规范（`<type>(<scope>): <中文简明描述>`）与 `kebab-case` 分支命名规范（`feat/`、`fix/`、`refactor/`、`perf/`、`docs/`、`chore/`），详见 [CONTRIBUTING.md](./CONTRIBUTING.md)。

---

## License

MIT
