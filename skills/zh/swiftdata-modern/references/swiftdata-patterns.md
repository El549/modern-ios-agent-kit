# SwiftData 现代模式正反例

## 1. `@Model` + `#Index` + `#Unique`（iOS 18+）

```swift
import Foundation
import SwiftData

@Model
final class TaskEntity {
    #Unique<TaskEntity>([\.remoteID])
    #Index<TaskEntity>([\.isCompleted], [\.dueDate], [\.isCompleted, \.dueDate])

    var remoteID: String
    var title: String
    var isCompleted: Bool
    var dueDate: Date?

    @Relationship(deleteRule: .cascade, inverse: \SubtaskEntity.parent)
    var subtasks: [SubtaskEntity] = []

    init(remoteID: String, title: String, isCompleted: Bool = false, dueDate: Date? = nil) {
        self.remoteID = remoteID
        self.title = title
        self.isCompleted = isCompleted
        self.dueDate = dueDate
    }
}
```

---

## 2. 后台批量导入（`@ModelActor` + DTO，不阻塞主线程）

### ❌ 错误做法：在 `@MainActor` 里往 `mainContext` 循环插几千条
```swift
@MainActor
func syncFromServer(_ dtos: [TaskDTO], context: ModelContext) throws {
    for dto in dtos { // ❌ 主线程逐条插入并触发 UI 频繁刷新
        context.insert(TaskEntity(remoteID: dto.id, title: dto.title))
    }
    try context.save()
}
```

### ✅ 正确做法：使用 `@ModelActor` 后台分批入库
```swift
struct TaskDTO: Sendable, Decodable {
    let id: String
    let title: String
    let isCompleted: Bool
}

@ModelActor
actor TaskSyncActor {
    func upsertBatch(_ dtos: [TaskDTO], chunkSize: Int = 500) throws {
        modelContext.autosaveEnabled = false
        defer { modelContext.autosaveEnabled = true }

        for (index, dto) in dtos.enumerated() {
            try Task.checkCancellation()
            let entity = TaskEntity(
                remoteID: dto.id,
                title: dto.title,
                isCompleted: dto.isCompleted
            )
            modelContext.insert(entity)

            if (index + 1) % chunkSize == 0 {
                try modelContext.save()
            }
        }
        try modelContext.save()
    }
}
```

---

## 3. 版本化 Schema 与安全迁移

```swift
enum AppSchemaV1: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [TaskEntityV1.self] }

    @Model
    final class TaskEntityV1 {
        var title: String
        init(title: String) { self.title = title }
    }
}

enum AppSchemaV2: VersionedSchema {
    static let versionIdentifier = Schema.Version(2, 0, 0)
    static var models: [any PersistentModel.Type] { [TaskEntityV2.self] }

    @Model
    final class TaskEntityV2 {
        var title: String
        var priority: Int = 0
        init(title: String, priority: Int = 0) {
            self.title = title
            self.priority = priority
        }
    }
}

enum AppMigrationPlan: SchemaMigrationPlan {
    static var schemas: [any VersionedSchema.Type] { [AppSchemaV1.self, AppSchemaV2.self] }
    static var stages: [MigrationStage] { [migrateV1toV2] }

    static let migrateV1toV2 = MigrationStage.lightweight(
        fromVersion: AppSchemaV1.self,
        toVersion: AppSchemaV2.self
    )
}
```

---

## 4. 预览与测试专用内存容器

```swift
@MainActor
func makeInMemoryContainer() throws -> ModelContainer {
    let config = ModelConfiguration(isStoredInMemoryOnly: true)
    return try ModelContainer(for: TaskEntity.self, configurations: config)
}
```
