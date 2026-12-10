# Issue tracker

事项和规格存放在 `.scratch/<feature-slug>/`。每个功能使用一个目录。

- 规格写入 `spec.md`。
- 每张工单写入 `issues/<NN>-<slug>.md`，从 `01` 开始编号。发布时按需创建目录，查找时按路径或功能目录内的编号定位。
- 在工单顶部附近用 `Status:` 记录分诊状态，取值见 [triage-labels.md](triage-labels.md)。在文末的 `## Comments` 下追加讨论记录。

## Wayfinder

- 在 `.scratch/<effort>/map.md` 记录笔记、已定事项和待澄清问题。子工单沿用 `issues/<NN>-<slug>.md`，并用 `Type:` 记录 `research`、`prototype`、`grilling` 或 `task`。
- 用 `Blocked by: NN, NN` 标记依赖。按编号领取首个尚未领取且依赖均已解决的工单，开始前写入 `Status: claimed`。
- 完成时在 `## Answer` 下记录结论，写入 `Status: resolved`，并在 `map.md` 的 Decisions-so-far 中添加摘要和链接。
