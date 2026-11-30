---
name: swiftdata-modern
description: >-
  现代 SwiftData 持久化、索引、Schema 迁移与 Swift 6 并发安全规范。
  凡涉及本地数据库建模（@Model）、@Query 查询、后台批量写入（@ModelActor）或数据迁移前，必须读取本 Skill。
---

# 现代 SwiftData 持久化与并发规范

本规范旨在防止 AI 用过时的 Core Data 模板写新项目，以及防止把批量写入、网络同步直接塞进 `mainContext` 导致主线程卡死或 Swift 6 并发崩溃。

完整代码示例见 [references/swiftdata-patterns.md](./references/swiftdata-patterns.md)。

---

## 1. 模型与索引设计纪律

1. **优先使用 `#Index` 与 `#Unique`（iOS 18+）**：
   - 在 `@Model` 类体内用 `#Index<Model>([\.field], [\.a, \.b])` 为高频过滤/排序字段建索引，杜绝全表扫描卡顿；
   - 复合唯一约束用 `#Unique<Model>([\.a, \.b])`，单字段唯一约束用 `@Attribute(.unique)`（插入冲突自动 upsert）。
2. **显式声明关系删除策略**：
   - 关系属性明确写 `@Relationship(deleteRule: .cascade)` / `.nullify`，不要依赖模糊默认行为产生孤儿数据。
3. **生产数据模型必须纳入版本化迁移**：
   - 从 v1 开始规划 `VersionedSchema` 与 `SchemaMigrationPlan`，绝不靠“删 App 重装”掩盖 Schema 变更。

---

## 2. 严格遵守 Swift 6 并发与防主线程阻塞红线

1. **绝对禁止跨线程 / 跨 Actor 传递 `@Model` 实例或 `ModelContext`**：
   - `@Model` 是绑定在创建它的 `ModelContext` 隔离域上的引用类型；
   - 跨并发边界只允许传递 `PersistentIdentifier`（`model.persistentModelID`）或不可变 `Sendable` DTO `struct`。
2. **重写入 / 网络同步 / 批量导入必须放进 `@ModelActor` 后台执行**：
   - `mainContext` 只做轻量 UI 交互修改（如勾选单条任务、编辑单条标题）；
   - 导入几百/几千条数据时，在 `@ModelActor` 中关闭 `autosaveEnabled`，每 500 条分批 `save()` 并检查 `Task.checkCancellation()`，严禁阻塞主线程！

---

## 3. `@Query` 与预览/测试最佳实践

- **动态筛选与排序**：用子视图 `init` 注入 `Query(filter: #Predicate { ... }, sort: [...])`，不要把全部几万条数据 `@Query` 进内存再在 `body` 里 `.filter {}`。
- **预览与单元测试隔离**：`#Preview` 与 Swift Testing 一律使用 `ModelConfiguration(isStoredInMemoryOnly: true)` 内存容器，避免污染真机/模拟器持久化文件且测试毫秒级完成。
