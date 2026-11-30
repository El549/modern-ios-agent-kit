# Modern iOS Agent Kit

面向现代 Apple / iOS 开发的 **跨 AI / 跨 Harness 工程规范与 Agent Skills 套件**（默认 **iOS 26+ / 中文**，同时完整支持 **English** 及 **iOS 17–27+**）。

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

- **一处真源，全 AI / Harness 通用**：兼容 **Antigravity、Codex、Claude Code、Cursor、OpenCode、DeepSeek 及任意轻量/网页 Harness**。
- **不踩沙箱与 `.git` 边界坑**：通过一条命令同步进项目根目录（`AGENTS.md` + `.agents/skills/`），任何沙箱都能直接读取；非 iOS 项目零污染。
- **交互式向导（默认 iOS 26+ / 中文）**：自动探测当前项目 `IPHONEOS_DEPLOYMENT_TARGET`，逐步选择语言、最低版本、适用 Harness、架构、MCP 策略与 Git 追踪方式。
- **自动对接本机 Xcode 27 官方 Skills**：运行初始化时自动调用本机 `xcrun agent skills export` 现场导出 Apple 官方内置 Skills 并合并（零版权风险、自动追新 Xcode 版本）。
- **零外部依赖**：仅依赖 macOS 原生 `bash` + `python3`，无需安装 Node 或 Homebrew。
- **默认不污染 Git**：默认写入 `.git/info/exclude`（仅本机忽略，不改团队 `.gitignore`、不脏 `git status`）；也支持一键提交给团队共享。

---

## 快速开始

### 1. 新电脑首次安装（1 条命令）

在任意新 Mac 上直接执行一行安装命令：

```bash
curl -fsSL https://raw.githubusercontent.com/El549/modern-ios-agent-kit/main/install.sh | bash
```

或在本地仓库直接安装：

```bash
./install.sh
```

### 2. 在任意 iOS 项目根目录运行（1 条命令）

```bash
cd /path/to/YourIOSProject
ios-agent-init
```

按提示回车（或直接自定义每项配置）即可完成初始化。

---

## 常用参数

```bash
# 交互式向导（首次初始化；已配置过的项目会询问沿用或重配）
ios-agent-init

# 一键使用全部默认配置（中文 + iOS 26+ + Antigravity/Codex/DeepSeek + 本地隐藏）
ios-agent-init --yes

# 拉取最新规范并按当前项目已保存的选项无痛刷新
ios-agent-init --update

# 重新走一遍交互向导修改选项
ios-agent-init --reconfigure

# 直接指定参数（示例：英文 + iOS 18+ + 全 Harness + 纳入 Git 追踪）
ios-agent-init --yes --lang en --min-ios 18 --harnesses all --track
```

---

## 目录结构

```text
modern-ios-agent-kit/
├── install.sh                      # 新电脑一行安装脚本
├── bin/
│   ├── ios-agent-init              # 命令行入口
│   └── lib/init.py                 # 零依赖 Python 3 交互向导与同步引擎
├── templates/
│   ├── zh/AGENTS.md.tmpl           # 中文硬红线与 Skill 路由模板
│   └── en/AGENTS.md.tmpl           # 英文硬红线与 Skill 路由模板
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
