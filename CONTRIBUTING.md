# 贡献与协作规范

本仓库遵循统一的 **中文 Conventional Commits** 提交规范与 **kebab-case** 分支命名规范，确保提交历史清晰、可追溯。

---

## 1. 分支命名规范

所有非主干分支一律使用**小写字母 + 短横线（kebab-case）**，单一分支只做一件事：

| 分支前缀 | 适用场景 | 示例 |
| :--- | :--- | :--- |
| `main` | 稳定主干分支（禁止 `push --force`） | `main` |
| `feat/<主题>` | 新增 Skill、向导选项或工具能力 | `feat/swiftdata-skill` |
| `fix/<主题>` | 修复脚本 Bug、模板错误或兼容问题 | `fix/xcode-export-timeout` |
| `refactor/<主题>` | 重构脚手架或规范结构 | `refactor/init-cli` |
| `perf/<主题>` | 性能优化 | `perf/fast-sync` |
| `docs/<主题>` | 文档与说明更新 | `docs/readme-examples` |
| `chore/<主题>` | 工程配置、CI、许可证等杂项维护 | `chore/repo-setup` |

---

## 2. 提交信息规范（全中文）

所有提交信息一律使用**中文**并遵循 Conventional Commits 格式：

```text
<type>(<scope>): <中文简明描述>
```

- **`<type>`（必填）**：
  - `feat`：新功能
  - `fix`：缺陷修复
  - `refactor`：代码/结构重构（无功能增减）
  - `perf`：性能优化
  - `docs`：文档与规范文案调整
  - `test`：补充或修改测试
  - `style`：格式排版调整（不影响逻辑）
  - `chore`：构建脚本、工程配置与杂项
- **`<scope>`（可选）**：影响范围，如 `cli`、`skills`、`templates`、`install`、`docs`。
- **描述要求**：使用中文祈使句、简洁明确、结尾不加句号。

### 提交示例
- `feat: 初始化 modern-ios-agent-kit 现代 iOS Agent 规范套件`
- `feat(skills): 新增 SwiftData 现代持久化规范`
- `fix(cli): 修复多目录工程部署版本探测偶发误判问题`
- `docs(readme): 补充 Git 提交与分支命名规范说明`
