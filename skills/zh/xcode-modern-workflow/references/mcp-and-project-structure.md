# Xcode MCP 与现代工程结构参考对照

## 1. 新建文件：现代同步目录 vs 老式引用

### ❌ 错误做法（老旧 AI 习惯）
- 创建 `NewView.swift` 后，试图用脚本或正则往 `project.pbxproj` 中手工伪造 24 位十六进制 UUID 并插入 `PBXBuildFile`、`PBXFileReference`、`PBXSourcesBuildPhase`。
- 结果：极易破坏 `project.pbxproj` 语法、制造合并冲突或重复引用导致编译失败。

### ✅ 正确做法（Xcode 16–27+）
1. 先确认目标文件夹是否属于 `PBXFileSystemSynchronizedRootGroup`（现代 Xcode 模板默认开启）。
2. 直接通过 `XcodeWrite` 或在对应源目录下创建文件（例如 `Sources/Features/Home/HomeView.swift`）。
3. 随后调用 `BuildProject` 验证 Xcode 已自动识别并编译该文件。

---

## 2. 配置隐私权限与 Info 键

### ❌ 错误做法
在项目根目录手写完整 `Info.plist`（包含 `CFBundleExecutable`、`CFBundleIdentifier` 等模板键），然后把 `GENERATE_INFOPLIST_FILE` 改成 `NO`。

### ✅ 正确做法
- **有 Xcode MCP 时**：优先调用 `AddInfoPlist` 或 `UpdateTargetBuildSetting` 设置对应的 `INFOPLIST_KEY_*`，例如：
  - `INFOPLIST_KEY_NSCameraUsageDescription`
  - `INFOPLIST_KEY_NSPhotoLibraryUsageDescription`
  - `INFOPLIST_KEY_CFBundleDisplayName`
- **复杂结构（如 URL Schemes）**：保持 `GENERATE_INFOPLIST_FILE = YES`，让 Xcode 自动合并最小增量 plist，绝不手写重复的系统基础键。

---

## 3. 单元测试：Swift Testing vs 老 XCTest

### ❌ 旧写法
```swift
import XCTest

final class TaskStoreTests: XCTestCase {
    func testAddTask() {
        let store = TaskStore()
        store.add("Buy milk")
        XCTAssertEqual(store.items.count, 1)
    }
}
```

### ✅ 现代写法（Swift Testing）
```swift
import Testing
@testable import MyApp

@Suite("TaskStore 核心逻辑")
struct TaskStoreTests {
    @Test("添加任务后列表数量递增")
    @MainActor
    func addTaskIncreasesCount() {
        let store = TaskStore()
        store.add("Buy milk")
        #expect(store.items.count == 1)
    }

    @Test("空标题会被拒绝", arguments: ["", "   ", "\n"])
    @MainActor
    func rejectsBlankTitles(input: String) {
        let store = TaskStore()
        store.add(input)
        #expect(store.items.isEmpty)
    }
}
```

---

## 4. Xcode 27 常用 MCP 工具速查

- **工程探索**：`XcodeListWorkspaces`、`XcodeListSchemes`、`XcodeListTargets`、`XcodeListRunDestinations`、`XcodeGlob`、`XcodeGrep`、`XcodeLS`、`XcodeRead`
- **构建与诊断**：`BuildProject`、`GetBuildLog`、`XcodeRefreshCodeIssuesInFile`、`GetConsoleOutput`
- **测试与预览**：`GetTestList`、`RunSomeTests`、`RunAllTests`、`RenderPreview`
- **配置与权限**：`GetTargetBuildSettings`、`UpdateTargetBuildSetting`、`AddInfoPlist`、`AddEntitlement`
- **模拟器交互**：`DeviceInteractionStartWorkspaceSession`、`DeviceInteractionInstallAndRun`、`DeviceInteractionSynthesize`、`DeviceInteractionEndSession`
