# 异构 GPU 集群调度

项目为课程任务集提供 FIFO、SPT 和 EDF 的离散事件仿真，以及从 FIFO 调度出发的离线局部搜索。三种在线基线共用到达事件、GPU 分配规则和评估指标。

## 运行基线

使用 Python 3.13 或更新版本及 `uv`，在项目根目录运行。

```sh
for dataset in tasks1 tasks2; do
  for policy in fifo spt edf; do
    uv run scheduling "data/$dataset.csv" --cluster configs/example-cluster.json \
      --policy "$policy" --trace "/tmp/$dataset-$policy.csv"
  done
done
```

`--policy` 默认为 `fifo`。命令将指标输出为 JSON。可选的 `--trace` 将任务调度记录写入 CSV，按派发顺序记录任务、GPU、到达、开始、完成、截止时间和违约标记。仿真以精确分数计算时间和违约，导出的时间为十进制近似值。

示例集群使用三张 GPU，显存容量分别为 12、16、24，计算速度分别为 35、55、75。这是用于跑通课程数据的仿真配置。可通过 JSON 数组设置每张卡的 `id`、`speed` 和 `memory`，显存容量与任务 CSV 的 `Memory` 使用同一单位。

## 派发规则

每次派发只考虑已到达且仍在等待，并且有显存适配的空闲 GPU 的任务。每项候选任务对应速度最快的适配空闲 GPU。GPU 速度相同则按配置顺序选择。

| 策略 | 排序依据 |
| --- | --- |
| FIFO | 到达时刻最早 |
| SPT | 在对应 GPU 上执行时长最短，即工作量除以该 GPU 的速度。每次派发后按剩余空闲 GPU 重新计算 |
| EDF | 绝对截止时刻最早。截止时间为软约束，过期任务仍可派发 |

SPT 和 EDF 的优先级相同时，先比较到达时刻。三种策略在到达时刻也相同时，均按 CSV 中的原始行序选择。

## 示例集群的基线对照

| 数据集 | 策略 | 完成任务数 | 加权完成时间 | 平均完成时间 | 截止违约数 | 平均 GPU 利用率 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `tasks1.csv` | FIFO | 1,000 | 3,124,414.68 | 1,282.07 | 496 | 95.27% |
| `tasks1.csv` | SPT | 1,000 | 3,178,606.96 | 1,304.54 | 163 | 82.23% |
| `tasks1.csv` | EDF | 1,000 | 3,126,545.25 | 1,282.77 | 530 | 95.09% |
| `tasks2.csv` | FIFO | 1,000 | 3,223,750.40 | 1,264.10 | 489 | 94.77% |
| `tasks2.csv` | SPT | 1,000 | 3,293,468.32 | 1,291.55 | 145 | 82.33% |
| `tasks2.csv` | EDF | 1,000 | 3,226,035.25 | 1,264.98 | 521 | 94.55% |

## 运行离线局部搜索

```sh
for dataset in tasks1 tasks2; do
  uv run scheduling "data/$dataset.csv" --cluster configs/example-cluster.json \
    --policy local-search --max-evaluations 2000 --trace "/tmp/$dataset-local-search.csv"
done
```

`--max-evaluations` 默认为 2,000 次候选评分，设为 `0` 时返回 FIFO 调度。用 `--candidate-order weighted-wait` 可在同一插入距离下优先考察当前加权等待时间较大的任务。默认候选顺序为 `queue`。 [离线局部搜索说明](docs/local-search.md)

## 复跑调度实验

```sh
uv run python scripts/run_experiments.py --output /tmp/scheduling-experiments --plots
```

实验依次比较小规模离线最优解、候选排序与评分预算、以及不同负载和 GPU 配置。`--plots` 使用 Gnuplot 生成 SVG，省略时只输出 CSV。 [实验设计、结果与图表](docs/experiments.md)

七个精确对照实例的任务 CSV 在 `data/small/`，可搭配对应的 GPU 配置单独运行。 [小实例、GPU 配置和生成方式](docs/experiments.md#实例来源与输入查看)

## 项目资料

- [课程要求与数据说明](REQUIREMENTS.md)
- [形式化模型与指标定义](docs/model.md)
- [FIFO 复现依据与手算示例](docs/research/fifo.md)
