# SwiftUI 响应式数据流与状态所有权正反例

## 1. 状态建模：`@Observable` vs 老式 `ObservableObject`

### ❌ 旧写法（禁止在新代码中使用）
```swift
final class TaskListViewModel: ObservableObject {
    @Published var tasks: [TaskItem] = []
    @Published var filterText = ""
    @Published var filteredTasks: [TaskItem] = [] // ❌ 冗余派生状态

    func refresh() {
        filteredTasks = tasks.filter { $0.title.contains(filterText) }
        objectWillChange.send() // ❌ 命令式手动刷新
    }
}

struct TaskListView: View {
    @StateObject private var vm = TaskListViewModel()
    @State private var refreshID = UUID() // ❌ 强刷黑魔法

    var body: some View {
        List(vm.filteredTasks) { Text($0.title) }
            .id(refreshID)
            .onChange(of: vm.filterText) { _ in vm.refresh() }
    }
}
```

### ✅ 现代响应式写法（`@Observable` + 派生计算属性）
```swift
@MainActor
@Observable
final class TaskStore {
    var tasks: [TaskItem] = []
    var filterText = ""

    // ✅ 派生状态直接计算，数据源一变视图自动精确更新，零同步 Bug
    var filteredTasks: [TaskItem] {
        guard !filterText.isEmpty else { return tasks }
        return tasks.filter { $0.title.localizedStandardContains(filterText) }
    }
}

struct TaskListView: View {
    @State private var store = TaskStore()

    var body: some View {
        List(store.filteredTasks) { task in
            TaskRowView(task: task)
        }
        .searchable(text: $store.filterText)
    }
}
```

---

## 2. 禁止把父视图传入的数据拷贝到子视图 `@State`

### ❌ 错误做法（破坏单一数据源）
```swift
struct ProfileHeader: View {
    @State private var username: String // ❌ 拷贝后父视图更新不会同步，还要写 onChange 修补

    init(username: String) {
        _username = State(initialValue: username)
    }

    var body: some View { Text(username) }
}
```

### ✅ 正确做法
```swift
struct ProfileHeader: View {
    let username: String // ✅ 只读直接用 let；需要双向编辑则用 @Binding

    var body: some View { Text(username) }
}
```

---

## 3. `@Bindable` 的正确使用场景

当 `@Observable` 对象由父视图或 `@Environment` 传入，而子视图需要给控件提供 `$binding` 时，使用 `@Bindable`：

```swift
struct TaskEditorView: View {
    @Bindable var task: TaskItem // ✅ 轻量创建 Binding，不拥有生命周期

    var body: some View {
        Form {
            TextField("标题", text: $task.title)
            Toggle("已完成", isOn: $task.isCompleted)
        }
    }
}
```

---

## 4. 环境注入：`@Entry` 宏（iOS 18+）

### ❌ 旧写法（繁琐的 `EnvironmentKey` 样板）
```swift
private struct ThemeKey: EnvironmentKey {
    static let defaultValue = AppTheme.standard
}
extension EnvironmentValues {
    var appTheme: AppTheme {
        get { self[ThemeKey.self] }
        set { self[ThemeKey.self] = newValue }
    }
}
```

### ✅ 现代写法
```swift
extension EnvironmentValues {
    @Entry var appTheme: AppTheme = .standard
}
```
