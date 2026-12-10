# 异构 GPU 集群调度

当前实现课程任务集的 FIFO 离散事件仿真。仿真按到达顺序选择可派发任务，并分配到最快且显存适配的空闲 GPU。

## 运行 FIFO

使用 Python 3.13 或更新版本及 `uv`，在项目根目录运行。

```sh
uv run scheduling data/tasks1.csv --cluster configs/example-cluster.json --trace /tmp/tasks1-fifo.csv
uv run scheduling data/tasks2.csv --cluster configs/example-cluster.json --trace /tmp/tasks2-fifo.csv
```

命令将指标输出为 JSON。可选的 `--trace` 将任务调度记录写入 CSV，按派发顺序记录任务、GPU、到达、开始、完成、截止时间和违约标记。仿真以精确分数计算时间和违约，导出的时间为十进制近似值。

示例集群使用三张 GPU，显存容量分别为 12、16、24，计算速度分别为 35、55、75。这是用于跑通课程数据的仿真配置。可通过 JSON 数组设置每张卡的 `id`、`speed` 和 `memory`，显存容量与任务 CSV 的 `Memory` 使用同一单位。

## 示例集群的 FIFO 结果

| 数据集 | 完成任务数 | 加权完成时间 | 截止违约数 | 平均 GPU 利用率 |
| --- | ---: | ---: | ---: | ---: |
| `tasks1.csv` | 1,000 | 3,124,414.68 | 496 | 95.27% |
| `tasks2.csv` | 1,000 | 3,223,750.40 | 489 | 94.77% |

## 项目资料

- [课程要求与数据说明](REQUIREMENTS.md)
- [形式化模型与指标定义](docs/model.md)
- [FIFO 复现依据与手算示例](docs/research/fifo.md)
