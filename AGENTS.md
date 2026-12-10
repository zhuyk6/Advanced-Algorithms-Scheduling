# Repository Guidelines

## Python 代码规范

- 为函数和方法的参数与返回值添加类型标注，无返回值时使用 `-> None`。
- 内部数据优先用普通类或 `@dataclass` 建模。Pydantic 模型仅用于外部边界。
- 在读取 CSV、配置等外部边界校验不可信数据。内部逻辑依赖边界建立的不变量，避免重复校验。

## 开发

- 用 `uv` 管理依赖。用 `uv add` 添加项目依赖，用 `uv add --dev` 添加开发依赖。提交依赖变更时一并更新 `pyproject.toml` 和 `uv.lock`。
- 修改 Python 代码时，按需用 `make format` 格式化并整理导入，用 `make check` 检查代码和类型，用 `make test` 运行测试。

## Grilling

- Ask exactly one question at a time.
- Provide a recommended answer for each question.
- Wait for explicit user confirmation before proceeding.
- Use the native interactive question tool when available.
- Do not begin implementation until the user explicitly approves the final design.

## Agent skills

### Issue tracker

事项和规格使用 `zhuyk6/Advanced-Algorithms-Scheduling` 的 GitHub Issues。创建、查找或更新事项前，阅读 `docs/agents/issue-tracker.md`。

### Triage labels

使用默认 triage 标签。分诊前，阅读 `docs/agents/triage-labels.md`。

### Domain docs

项目采用单一领域上下文。讨论领域术语或架构决策前，阅读 `docs/agents/domain.md`。
