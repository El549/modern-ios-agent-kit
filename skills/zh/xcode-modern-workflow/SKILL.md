---
name: xcode-modern-workflow
description: >-
  现代 Xcode 工程与工具链规范。凡涉及构建项目、运行测试、渲染 SwiftUI 预览、
  增删改工程文件、修改 Info 配置或 Entitlements、查看编译诊断时，必须先读取本 Skill。
---

# 现代 Xcode 工程与工具链规范（Xcode 16–27+）

本规范旨在彻底消除 AI 在 Xcode 工程操作中沿用老旧写法的问题：盲目调用 `xcodebuild`、手工破坏 `project.pbxproj`、随意新建独立 `Info.plist`、沿用老 `.strings` 或老 `XCTest`。

详细对照与排查说明见 [references/mcp-and-project-structure.md](./references/mcp-and-project-structure.md)。

---

## 1. Xcode MCP 优先原则

只要当前会话挂载了 `xcode` MCP 工具，**严禁退回终端跑 `xcodebuild` 或手工拼接工程 XML**：

| 任务 | 必须优先使用的 Xcode MCP 工具 | 禁止的旧做法 |
| :--- | :--- | :--- |
| 构建项目 | `BuildProject`、`GetBuildLog` | 终端手拼 `xcodebuild build ...` |
| 运行测试 | `RunAllTests`、`RunSomeTests`、`GetTestList` | 终端手拼 `xcodebuild test ...` |
| 查看 SwiftUI 界面 | `RenderPreview` | 盲写 UI 不验证，或自己写截图脚本 |
| 静态诊断 / 报错 | `XcodeRefreshCodeIssuesInFile` | 全量编译刷屏日志 |
| 读写 / 移动 / 删除文件 | `XcodeWrite`、`XcodeUpdate`、`XcodeMakeDir`、`XcodeMV`、`XcodeRM` | 手改 `project.pbxproj` |
| 修改 Info 配置 | `AddInfoPlist`、`UpdateTargetBuildSetting` | 新建独立 `Info.plist` 文件 |
| 修改权限 Capabilities | `AddEntitlement` | 手工编辑 `.entitlements` XML 猜字段 |
| 本地化文案 | `StringCatalogRead`、`StringCatalogEdit` | 新建老式 `Localizable.strings` |
| 查官方 SDK 文档 | `DocumentationSearch` | 靠过时训练记忆瞎猜新 API |

> **降级条件**：仅当当前使用的 AI / Harness 未挂载 `xcode` MCP 时，才允许使用终端命令构建或普通文件工具写入代码；但即便降级，依然**严禁**手改 `project.pbxproj`、**严禁**无故新建独立 `Info.plist`。

---

## 2. 现代文件管理（禁止手改 `project.pbxproj`）

现代 Xcode（Xcode 16+）默认使用 **`PBXFileSystemSynchronizedRootGroup`**（文件系统同步文件夹）：
- 文件夹内的 `.swift` / 资源文件会自动同步进对应 Target，**不需要、也不允许**手工往 `project.pbxproj` 里写入 UUID、创建 `PBXBuildFile` 或 `PBXFileReference`。
- 新增 Swift 文件或子目录时，直接用 Xcode MCP（`XcodeWrite` / `XcodeMakeDir`）或在同步目录下创建文件即可。
- 只有在极少数老旧 `PBXGroup` 工程中确实需要调整引用时，先检查 `project.pbxproj` 是否包含 `PBXFileSystemSynchronizedRootGroup`，不要凭假设硬改。
- 若多 Target 项目需要把同步目录中的某个文件排除出特定 Target，使用 Xcode 的 Target Membership 例外配置（`PBXFileSystemSynchronizedBuildFileExceptionSet`），切勿为了一个文件把整个同步目录退回老式 `PBXGroup`。

---

## 3. 现代 Info 配置（禁止随意新建 `Info.plist`）

现代 Xcode 工程默认开启 `GENERATE_INFOPLIST_FILE = YES`：
- 权限说明（如 `NSCameraUsageDescription`、`NSLocationWhenInUseUsageDescription`）、显示名称、版本号、方向支持等，**一律通过 Build Settings（`INFOPLIST_KEY_*`）或 Xcode MCP 的 `AddInfoPlist` / `UpdateTargetBuildSetting` 配置**。
- **严禁**因为需要加一个权限 Key 就直接新建一个手写 XML 的 `Info.plist` 并覆盖 `INFOPLIST_FILE`！这会破坏自动生成的 Bundle 配置导致编译或运行崩溃。
- **唯一例外**：仅当需要复杂嵌套字典（如自定义 `CFBundleURLTypes`、`UTExportedTypeDeclarations`、`BGTaskSchedulerPermittedIdentifiers`）且 Build Settings 无法直接表达时，先使用 `AddInfoPlist` MCP，或仅创建仅含自定义差异键的局部 plist 并保持 `GENERATE_INFOPLIST_FILE = YES`。

---

## 4. 现代测试与本地化

- **测试框架**：新写的单元测试优先使用 **Swift Testing**（`import Testing`、`@Test`、`@Suite`、`#expect`、`#require`、参数化测试），不要再新建继承 `XCTestCase` 的老式单元测试（UI 自动化测试 `XCUIApplication` 除外）。
- **本地化**：统一使用 **String Catalogs（`.xcstrings`）**，通过 `StringCatalogRead` / `StringCatalogEdit` 管理，不新建 `.strings` / `.stringsdict`。
- **预览**：使用 `#Preview { ... }` 宏，禁止写老式 `struct Foo_Previews: PreviewProvider`。

---

## 5. 最小校验闭环

每次完成代码修改后：
1. 调用 `XcodeRefreshCodeIssuesInFile` 或 `BuildProject` 确认 **零 Error、零 Swift 6 并发 Warning**；
2. 涉及界面改动时调用 `RenderPreview` 验证真实渲染效果；
3. 涉及逻辑改动时调用 `RunSomeTests` / `RunAllTests` 验证通过。
