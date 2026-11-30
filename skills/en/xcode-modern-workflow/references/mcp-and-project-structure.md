# Xcode MCP & Modern Project Structure Reference

## 1. File Creation: Synchronized Folders vs Legacy `pbxproj`

- **Avoid**: Generating fake 24-hex UUIDs and patching `project.pbxproj` directly.
- **Prefer**: Confirm the source directory uses `PBXFileSystemSynchronizedRootGroup`, create files with `XcodeWrite` (or directly inside the synchronized folder), then verify via `BuildProject`.

## 2. Privacy Keys & Info Settings

- **Avoid**: Creating a complete hand-written `Info.plist` and setting `GENERATE_INFOPLIST_FILE = NO`.
- **Prefer**: Use `AddInfoPlist` or `UpdateTargetBuildSetting` with `INFOPLIST_KEY_*` keys (e.g. `INFOPLIST_KEY_NSCameraUsageDescription`).

## 3. Unit Tests: Swift Testing vs `XCTestCase`

```swift
import Testing
@testable import MyApp

@Suite("TaskStore")
struct TaskStoreTests {
    @Test("Adding a task increments count")
    @MainActor
    func addTaskIncrementsCount() {
        let store = TaskStore()
        store.add("Buy milk")
        #expect(store.items.count == 1)
    }

    @Test("Rejects blank titles", arguments: ["", "   ", "\n"])
    @MainActor
    func rejectsBlankTitles(input: String) {
        let store = TaskStore()
        store.add(input)
        #expect(store.items.isEmpty)
    }
}
```
