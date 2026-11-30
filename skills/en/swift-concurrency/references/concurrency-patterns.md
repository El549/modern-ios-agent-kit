# Swift 6 Modern Concurrency Examples

## 1. Structured Parallelism (`async let`)

```swift
func loadDashboard() async throws -> Dashboard {
    async let profile = api.fetchProfile()
    async let feed = api.fetchFeed()
    return try await Dashboard(profile: profile, feed: feed)
}
```

## 2. Offloading Heavy I/O & Decoding Off `@MainActor`

```swift
actor RecordImporter {
    func decodeRecords(from url: URL) throws -> [Record] {
        try Task.checkCancellation()
        let data = try Data(contentsOf: url)
        return try JSONDecoder().decode([Record].self, from: data)
    }
}

@MainActor
@Observable
final class ImportStore {
    var records: [Record] = []
    private let importer = RecordImporter()

    func importJSON(from url: URL) async throws {
        records = try await importer.decodeRecords(from: url)
    }
}
```

## 3. Reentrancy-Safe Actor Cache

```swift
actor ImageCache {
    private enum Entry {
        case inProgress(Task<PlatformImage, Error>)
        case ready(PlatformImage)
    }

    private var cache: [URL: Entry] = [:]

    func image(for url: URL) async throws -> PlatformImage {
        if let entry = cache[url] {
            switch entry {
            case .ready(let image): return image
            case .inProgress(let task): return try await task.value
            }
        }
        let task = Task { try await downloadAndDecode(url) }
        cache[url] = .inProgress(task)
        do {
            let image = try await task.value
            cache[url] = .ready(image)
            return image
        } catch {
            cache[url] = nil
            throw error
        }
    }
}
```
