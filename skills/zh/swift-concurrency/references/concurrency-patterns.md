# Swift 6 现代并发正反例

## 1. 并行请求：结构化并发 vs GCD

### ❌ 旧写法（GCD + DispatchGroup + 回调）
```swift
func loadDashboard(completion: @escaping (Result<Dashboard, Error>) -> Void) {
    let group = DispatchGroup()
    var profile: Profile?
    var feed: [Post] = []
    group.enter()
    fetchProfile { profile = $0; group.leave() }
    group.enter()
    fetchFeed { feed = $0; group.leave() }
    group.notify(queue: .main) {
        completion(.success(Dashboard(profile: profile!, feed: feed)))
    }
}
```

### ✅ 现代写法（`async let` 结构化并发）
```swift
func loadDashboard() async throws -> Dashboard {
    async let profile = api.fetchProfile()
    async let feed = api.fetchFeed()
    return try await Dashboard(profile: profile, feed: feed)
}
```

---

## 2. 重计算离开主线程（防主线程阻塞）

### ❌ 错误做法：在 `@MainActor` 里同步解码大文件
```swift
@MainActor
@Observable
final class ImportStore {
    var records: [Record] = []

    func importJSON(from url: URL) async throws {
        let data = try Data(contentsOf: url) // ❌ 同步磁盘 I/O 阻塞主线程
        records = try JSONDecoder().decode([Record].self, from: data) // ❌ 主线程重解码
    }
}
```

### ✅ 正确做法：耗时 I/O 与解码放在后台 Actor / 后台任务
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
        // 后台完成 I/O 与解码，仅最终赋值回到 @MainActor
        records = try await importer.decodeRecords(from: url)
    }
}
```

---

## 3. Actor 重入（Reentrancy）去重缓存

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
            cache[url] = nil // 失败后清理，避免缓存永久卡死
            throw error
        }
    }
}
```

---

## 4. 用 `AsyncStream` 优雅桥接遗留代理/通知 API

```swift
func locationUpdates() -> AsyncStream<CLLocation> {
    AsyncStream { continuation in
        let delegate = LocationBridge { location in
            continuation.yield(location)
        }
        manager.delegate = delegate
        manager.startUpdatingLocation()

        continuation.onTermination = { @Sendable _ in
            Task { @MainActor in
                manager.stopUpdatingLocation()
            }
        }
    }
}
```
