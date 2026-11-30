# Modern SwiftData Patterns

## 1. `@Model` with `#Unique` & `#Index` (iOS 18+)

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

    init(remoteID: String, title: String, isCompleted: Bool = false, dueDate: Date? = nil) {
        self.remoteID = remoteID
        self.title = title
        self.isCompleted = isCompleted
        self.dueDate = dueDate
    }
}
```

## 2. Background Chunked Sync with `@ModelActor`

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
            modelContext.insert(
                TaskEntity(remoteID: dto.id, title: dto.title, isCompleted: dto.isCompleted)
            )
            if (index + 1) % chunkSize == 0 {
                try modelContext.save()
            }
        }
        try modelContext.save()
    }
}
```
