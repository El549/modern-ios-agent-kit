# modern-ios-agent-kit 仓库协作规范

开发或维护本仓库时，必须遵守以下规范：

1. **Git 提交信息（全中文 Conventional Commits）**
   - 格式：`<type>(<scope>): <中文简明描述>`（结尾不加句号）
   - 允许的 `<type>`：`feat`、`fix`、`refactor`、`perf`、`style`、`docs`、`test`、`chore`
   - 示例：`feat(skills): 新增 SwiftData 现代持久化规范`、`fix(cli): 修复部署版本探测正则`
2. **分支命名规范（kebab-case）**
   - 稳定主干为 `main`，禁止强推（`git push --force`）或直接提交未验证改动；
   - 功能/修复分支一律使用小写短横线前缀：`feat/<主题>`、`fix/<主题>`、`refactor/<主题>`、`perf/<主题>`、`docs/<主题>`、`chore/<主题>`。
3. **双语同步**：修改 `templates/` 或 `skills/` 时，保持 `zh/` 与 `en/` 核心规则同步更新，并在提交前执行脚本语法检查与临时目录端到端测试。
4. **版权底线**：绝不将 Apple Xcode 导出的专有 Skills 原文提交进本仓库，仅在运行时通过本机 `xcrun agent skills export` 现场导出。
