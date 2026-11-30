---
name: xcode-modern-workflow
description: >-
  Modern Xcode 16-27+ project and toolchain workflow. Read this skill before
  building, running tests, rendering SwiftUI previews, adding/moving/deleting
  project files, editing Info settings or Entitlements, or diagnosing build issues.
---

# Modern Xcode Project & Toolchain Workflow (Xcode 16–27+)

Eliminates legacy AI habits in Apple development: falling back to raw `xcodebuild`, hand-editing `project.pbxproj`, creating legacy standalone `Info.plist` files, or writing legacy `XCTestCase` / `.strings` files.

See [references/mcp-and-project-structure.md](./references/mcp-and-project-structure.md) for side-by-side examples.

---

## 1. Xcode MCP-First Discipline

Whenever `xcode` MCP tools are available in the session, **never fall back to raw shell `xcodebuild` or manual project XML edits**:

| Task | Preferred Xcode MCP Tools | Legacy Anti-Pattern (Avoid) |
| :--- | :--- | :--- |
| Build project | `BuildProject`, `GetBuildLog` | Raw `xcodebuild build ...` |
| Run tests | `RunAllTests`, `RunSomeTests`, `GetTestList` | Raw `xcodebuild test ...` |
| Inspect SwiftUI UI | `RenderPreview` | Guessing layout without visual verification |
| Diagnostics / compiler issues | `XcodeRefreshCodeIssuesInFile` | Dumping massive raw build logs |
| File CRUD | `XcodeWrite`, `XcodeUpdate`, `XcodeMakeDir`, `XcodeMV`, `XcodeRM` | Hand-editing `project.pbxproj` |
| Info configuration | `AddInfoPlist`, `UpdateTargetBuildSetting` | Creating a standalone `Info.plist` |
| Capabilities / Entitlements | `AddEntitlement` | Guessing raw `.entitlements` XML |
| Localization | `StringCatalogRead`, `StringCatalogEdit` | Creating legacy `Localizable.strings` |
| Official SDK docs | `DocumentationSearch` | Hallucinating APIs from stale memory |

> **Graceful Fallback**: Only if the active harness has no `xcode` MCP attached may you fall back to CLI build commands or standard file tools — and even then, **never** hand-edit `project.pbxproj` or create unnecessary standalone `Info.plist` files.

---

## 2. Modern File Synchronization (`PBXFileSystemSynchronizedRootGroup`)

Modern Xcode (16+) uses folder-based automatic synchronization (`PBXFileSystemSynchronizedRootGroup`):
- `.swift` files and resources placed inside synchronized folders automatically belong to the target.
- **Never** manually synthesize UUIDs or insert `PBXBuildFile` / `PBXFileReference` / `PBXSourcesBuildPhase` entries into `project.pbxproj`.
- Create or move files via `XcodeWrite` / `XcodeMakeDir` / `XcodeMV` (or directly in the synchronized folder).
- For target membership exceptions in multi-target projects, use `PBXFileSystemSynchronizedBuildFileExceptionSet` instead of downgrading the folder to a legacy `PBXGroup`.

---

## 3. Modern Info Configuration (`GENERATE_INFOPLIST_FILE = YES`)

Modern Xcode targets generate `Info.plist` automatically from build settings:
- Configure usage descriptions (`NSCameraUsageDescription`, `NSLocationWhenInUseUsageDescription`), display names, orientations, and versions via `AddInfoPlist` MCP or `UpdateTargetBuildSetting` (`INFOPLIST_KEY_*`).
- **Never** create a full standalone `Info.plist` or flip `GENERATE_INFOPLIST_FILE = NO` just to add a privacy string.
- **Only exception**: Complex nested dictionaries not expressible via build settings (e.g., custom `CFBundleURLTypes`, `UTExportedTypeDeclarations`, `BGTaskSchedulerPermittedIdentifiers`). Even then, prefer `AddInfoPlist` MCP or keep `GENERATE_INFOPLIST_FILE = YES` with a minimal partial plist containing only the extra keys.

---

## 4. Modern Testing, Localization & Previews

- **Unit Tests**: Prefer **Swift Testing** (`import Testing`, `@Test`, `@Suite`, `#expect`, `#require`, parameterized tests) over legacy `XCTestCase` (reserve `XCTest` for `XCUIApplication` UI automation).
- **Localization**: Use **String Catalogs (`.xcstrings`)** via `StringCatalogRead` / `StringCatalogEdit`.
- **Previews**: Use `#Preview { ... }` macro; never write `PreviewProvider`.

---

## 5. Verification Loop

After every non-trivial code edit:
1. Run `XcodeRefreshCodeIssuesInFile` or `BuildProject` and resolve all errors and Swift 6 concurrency warnings.
2. Run `RenderPreview` for visual UI edits.
3. Run `RunSomeTests` / `RunAllTests` for logic changes.
