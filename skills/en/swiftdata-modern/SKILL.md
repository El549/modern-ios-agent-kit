---
name: swiftdata-modern
description: >-
  Modern SwiftData persistence, indexing, schema migration, and Swift 6
  concurrency safety standards. Read before modeling @Model types, writing
  @Query views, implementing background @ModelActor syncs, or migrating schemas.
---

# Modern SwiftData Persistence & Concurrency Standards

Prevents legacy Core Data boilerplate and main-thread freezes caused by running bulk imports on `mainContext` or passing `@Model` instances across Swift 6 actor boundaries.

See [references/swiftdata-patterns.md](./references/swiftdata-patterns.md) for code examples.

---

## 1. Modeling, Indexing & Migration
1. **Use `#Index` and `#Unique` inside `@Model` (iOS 18+)** for frequently filtered/sorted columns and compound uniqueness constraints.
2. **Declare explicit `@Relationship(deleteRule:)`** (`.cascade`, `.nullify`, etc.) to avoid orphan records.
3. **Plan `VersionedSchema` & `SchemaMigrationPlan`** from v1 so schema changes never crash upgrades.

## 2. Swift 6 Concurrency & Main-Thread Discipline
1. **Never pass `@Model` objects or `ModelContext` across actors/threads** — transfer `PersistentIdentifier` or immutable `Sendable` DTO structs.
2. **Offload bulk writes & syncs to `@ModelActor`**: Keep `mainContext` for lightweight UI edits only. Disable `autosaveEnabled`, batch `save()` every ~500 items, and check `Task.checkCancellation()`.

## 3. Queries, Previews & Tests
- Push predicates and sort descriptors into `@Query` (via subview `init`) instead of fetching all rows and filtering inside `View.body`.
- Always use `ModelConfiguration(isStoredInMemoryOnly: true)` for `#Preview` and Swift Testing suites.
