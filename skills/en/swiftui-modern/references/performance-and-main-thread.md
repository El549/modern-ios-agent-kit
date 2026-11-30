# SwiftUI Performance & Main-Thread Protection

## 1. Isolate High-Frequency Observable Reads

```swift
struct DashboardView: View {
    @State private var model = DashboardModel()

    var body: some View {
        VStack {
            ElapsedBadge(model: model) // Only this subview tracks elapsedSeconds
            ExpensiveChartView(points: model.chartPoints)
            HeavyListView(items: model.items)
        }
    }
}

private struct ElapsedBadge: View {
    let model: DashboardModel
    var body: some View {
        Text("Elapsed: \(model.elapsedSeconds)s")
            .contentTransition(.numericText())
    }
}
```

## 2. Avoid Allocations & Sorting Inside `body`

- Use lightweight `FormatStyle` (`Text(item.updatedAt, format: .dateTime.year().month().day())`) instead of constructing `DateFormatter()` inside `body`.
- Pre-sort or compute heavy collections off the hot render path.

## 3. Debounced Search with `.task(id:)`

```swift
struct SearchResultsView: View {
    @State private var query = ""
    @State private var results: [SearchResult] = []
    @Environment(SearchService.self) private var service

    var body: some View {
        List(results) { ResultRow(result: $0) }
            .searchable(text: $query)
            .task(id: query) {
                let trimmed = query.trimmingCharacters(in: .whitespacesAndNewlines)
                guard !trimmed.isEmpty else { results = []; return }
                try? await Task.sleep(for: .milliseconds(250))
                guard !Task.isCancelled else { return }
                results = (try? await service.search(trimmed)) ?? []
            }
    }
}
```
