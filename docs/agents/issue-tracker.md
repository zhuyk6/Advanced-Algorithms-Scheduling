# Issue tracker

事项和规格存放在 `zhuyk6/Advanced-Algorithms-Scheduling` 的 GitHub Issues。使用 `gh` 操作，创建事项前用 `gh repo view --json nameWithOwner` 核对目标。

- 创建事项用 `gh issue create --title "…" --body-file <file>`，查阅用 `gh issue view <n>`，按状态或标签筛选用 `gh issue list`。
- 评论用 `gh issue comment <n> --body-file <file>`。分诊用 `gh issue edit <n>` 添加或移除标签，标签见 [triage-labels.md](triage-labels.md)。处理完毕后用 `gh issue close <n>` 关闭事项。
- 用 `gh issue create --parent <n>` 创建子事项。用 `gh issue edit <child> --add-blocked-by <blocker>` 记录阻塞关系。所有阻塞事项关闭后，子事项才可开始。

## Pull requests as a triage surface

**PRs as a request surface: no.**

## Wayfinder

- 用 `wayfinder:map` 标记地图事项。子事项用 `wayfinder:research`、`wayfinder:prototype`、`wayfinder:grilling` 或 `wayfinder:task` 标明类型。
- 按地图顺序选择首个开放、无人认领且无未关闭阻塞事项的子事项。用 `gh issue edit <n> --add-assignee @me` 认领。
- 完成后评论记录结论，关闭子事项，并在地图的 Decisions-so-far 中添加摘要和链接。
