# SwiftUI Reactive State & Data-Flow Examples

## 1. `@Observable` + Computed Derived State (Never Duplicate State)

```swift
@MainActor
@Observable
final class TaskStore {
    var tasks: [TaskItem] = []
    var filterText = ""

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

## 2. Never Copy Parent Inputs into Child `@State`

```swift
// ✅ Good
struct ProfileHeader: View {
    let username: String
    var body: some View { Text(username) }
}
```

## 3. `@Bindable` for Passed `@Observable` Objects

```swift
struct TaskEditorView: View {
    @Bindable var task: TaskItem

    var body: some View {
        Form {
            TextField("Title", text: $task.title)
            Toggle("Completed", isOn: $task.isCompleted)
        }
    }
}
```

## 4. `@Entry` Macro for Environment Values (iOS 18+)

```swift
extension EnvironmentValues {
    @Entry var appTheme: AppTheme = .standard
}
```
