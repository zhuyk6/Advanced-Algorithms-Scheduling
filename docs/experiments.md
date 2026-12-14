# 调度实验与结果

在两份课程数据的示例集群上，固定 2,000 次评分预算，按加权等待排序的局部搜索比原队列顺序找到更多可接受移动。相对 FIFO，它将加权周转时间分别降低 **5.83%** 和 **12.79%**。若要在 SPT 和局部搜索之间选择，可直接查看[原始数据上的目标值、违约数和耗时](#如何选择)。

## 复跑与指标

在项目根目录执行以下命令。Python 脚本生成三张 CSV，Gnuplot 根据 CSV 生成 SVG。复跑到单独目录可以保留本次记录。

```sh
uv run python scripts/run_experiments.py --output /tmp/scheduling-experiments --plots
```

追加 `--stage small` 可只跑精确对照，省略 `--plots` 可只生成数据。完整命令依次运行小实例、预算与顺序对照、场景矩阵。每个结果都检查任务覆盖、到达约束、显存适配、执行时长和同卡区间。耗时为一次库调用的墙钟时间，覆盖生成调度的步骤，输入读取、验证、指标计算和制图在计时之外。结果保留 12 位小数，调度与校验使用精确分数。

主要优化指标为加权完成时间 $\mathrm{WCT}=\sum_i w_i C_i$。加权周转时间 $\mathrm{WFT}=\sum_i w_i(C_i-r_i)$ 去掉了同一实例中恒定的到达项，所以两者的绝对差值和算法排序一致。表中的相对降幅按 $(\mathrm{WFT}_{\text{FIFO}}-\mathrm{WFT})/\mathrm{WFT}_{\text{FIFO}}$ 计算。小实例的相对最优差距按 $(\mathrm{WFT}-\mathrm{WFT}^*)/\mathrm{WFT}^*$ 计算。CSV 保留两种指标、平均完成时间、截止违约数、集群平均 GPU 利用率、吞吐量、利用率极差和仿真跨度。[其他指标定义](model.md#指标口径)

## 实例来源与输入查看

小实例的逐任务输入在 `data/small/`，按下表搭配 GPU 配置。实验脚本按[小实例映射](../scripts/experiment_cases.py#L10)读取 CSV 和配置。

| GPU 配置 | 输入文件 |
| --- | --- |
| [small-single.json](../configs/small-single.json) | [future-heavy.csv](../data/small/future-heavy.csv)、[fifo-optimal.csv](../data/small/fifo-optimal.csv) |
| [small-mixed.json](../configs/small-mixed.json) | [memory-fit.csv](../data/small/memory-fit.csv)、[seed-1701.csv](../data/small/seed-1701.csv)、[seed-1702.csv](../data/small/seed-1702.csv)、[seed-1703.csv](../data/small/seed-1703.csv)、[seed-1704.csv](../data/small/seed-1704.csv) |

可单独运行任一实例，也可用固定种子的[生成脚本](../scripts/generate_small_datasets.py)把七份 CSV 重生成到临时目录。

```sh
uv run scheduling data/small/future-heavy.csv --cluster configs/small-single.json --policy fifo
uv run python scripts/generate_small_datasets.py --output /tmp/scheduling-small
```

`tasks1/reference` 和 `tasks2/reference` 使用原始 CSV 和示例集群。`course_variations()` 从这些输入派生 `compressed`、`equal-speed` 和 `wide-memory`。`synthetic_scenario()` 用种子 1729 生成 180 项任务，沿用示例集群。 [tasks1.csv](../data/tasks1.csv) · [tasks2.csv](../data/tasks2.csv) · [示例集群](../configs/example-cluster.json) · [课内派生](../scripts/experiment_cases.py#L49) · [合成生成器](../scripts/experiment_cases.py#L72)

`results/experiments/*.csv` 按运行记录输出指标。查看按需生成的逐任务输入时，把下方的 `name` 改成对应场景，例如 `tasks1/compressed` 或 `synthetic-bursts`。命令在标准错误流打印 GPU 参数，在标准输出流打印任务行，时间以精确分数显示。

```sh
uv run python - <<'PY'
import csv
import sys

from scripts.experiment_cases import course_scenarios, course_variations, synthetic_scenario

name = "tasks1/compressed"
course = course_scenarios()
if name == "synthetic-bursts":
    case = synthetic_scenario(course["tasks1"].gpus)
else:
    dataset, variant = name.split("/")
    original = course[dataset]
    case = next(item for item in (original, *course_variations(original)) if item.name == variant)

for gpu in case.gpus:
    print(f"GPU {gpu.id}: speed={gpu.speed}, memory={gpu.memory}", file=sys.stderr)
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("Task", "Workload", "Memory", "Deadline", "Weight", "ArrivalTime"))
for task in case.tasks:
    writer.writerow((task.id, task.workload, task.memory, task.deadline, task.weight, task.arrival_time))
PY
```

## 小实例的离线最优对照

精确求解器枚举显存适配的 GPU 分配和卡内任务顺序。固定顺序后把任务排在最早可启动的时刻，就得到该顺序的最小加权完成时间。求解器以 FIFO 为当前上界，用各剩余任务独立可取得的最早完成时刻计算乐观下界进行剪枝。测试集包含三个手工例和固定种子 1701–1704 的四个六任务实例。手工例分别覆盖为未来任务预留空闲、FIFO 已经最优、以及不同显存容量限制分配。两种局部搜索顺序都给 2,000 次预算。

| 实例 | 最优 WCT / WFT | FIFO 差距，绝对值 / WFT 比例 | 队列顺序差距 | 加权等待顺序差距 |
| --- | ---: | ---: | ---: | ---: |
| `future-heavy` | 24.00 / 14.00 | 8.00 / 57.14% | 0.00 / 0.00% | 0.00 / 0.00% |
| `fifo-optimal` | 10.00 / 10.00 | 0.00 / 0.00% | 0.00 / 0.00% | 0.00 / 0.00% |
| `memory-fit` | 113.67 / 89.67 | 29.00 / 32.34% | 0.00 / 0.00% | 0.00 / 0.00% |
| `seed-1701` | 157.83 / 101.83 | 13.00 / 12.77% | 0.00 / 0.00% | 0.00 / 0.00% |
| `seed-1702` | 183.33 / 140.83 | 10.00 / 7.10% | 0.00 / 0.00% | 0.00 / 0.00% |
| `seed-1703` | 241.33 / 167.33 | 82.67 / 49.40% | 13.67 / 8.17% | 13.67 / 8.17% |
| `seed-1704` | 268.67 / 197.17 | 37.17 / 18.85% | 0.00 / 0.00% | 2.50 / 1.27% |

队列顺序在 6 个实例上达到最优，加权等待顺序在 5 个实例上达到最优。两种顺序均因邻域耗尽停止。`seed-1703` 仍有 8.17% 的差距，说明单任务严格改善搜索可以停在次优解。`seed-1704` 则显示候选顺序能改变最终局部最优的质量。[完整小实例 CSV](../results/experiments/small-optimal.csv)

![FIFO 和两种局部搜索候选顺序在七个小实例上的加权周转时间最优差距](../results/experiments/small-optimal.svg)

**怎样读图。** 横轴每组对应一个小实例。纵轴是加权周转时间比该实例离线最优值高出多少，越低越好。0% 表示达到最优，柱高为零。例如 `future-heavy` 的 FIFO 柱为 57.14%，因为它的 WFT 是 22，离线最优 WFT 是 14。两种局部搜索的 WFT 都达到 14。

## 评分预算与候选顺序

两份课内数据都用[示例集群](../configs/example-cluster.json)。对照一提高队列顺序的评分预算。对照二保持预算为 2,000，仅把同一插入距离下的任务顺序改为按当前 $w_i(S_i-r_i)$ 从大到小。两种方法共用相同的初始 FIFO、邻域和接受条件。

### 加权等待顺序

局部搜索先按插入位置距基准位置的距离逐层枚举。在同一距离内，`weighted-wait` 按 **当前计划中的等待时间** $S_i-r_i$ 乘以权重 $w_i$，从大到小挑选要尝试移动的任务。得分相同则保留 GPU 配置顺序及同卡原执行顺序。对同一任务，仍按 GPU 配置顺序考察目标卡，每张卡先尝试基准位置前的插入点，再尝试基准位置后的插入点。每次接受一个移动，算法会更新计划，从距离 0 重开搜索并按新的开始时刻重新计算分数。真正接受移动仍要求整份计划的加权完成时间严格下降。 [候选排序](../src/scheduling/local_search.py#L44) · [接受后的重排](../src/scheduling/local_search.py#L186)

例如 `future-heavy` 的 FIFO 计划中，A 在时刻 0 到达并启动，权重 1，得分为 $1(0-0)=0$。B 在时刻 1 到达、时刻 2 启动，权重 10，得分为 $10(2-1)=10$。同样尝试移动一个位置时，算法先尝试移动 B，再为实际候选计算目标值。

| 数据集 | 配置 | WCT | WFT | WFT 降幅 | 截止违约 | 接受移动 / 评分 | 耗时（秒） |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `tasks1` | FIFO | 3,124,414.68 | 75,526.39 | 0.00% | 496 | — | 0.009 |
| `tasks1` | 队列 2,000 | 3,124,255.19 | 75,366.90 | 0.21% | 500 | 11 / 2,000 | 2.538 |
| `tasks1` | 队列 10,000 | 3,123,174.51 | 74,286.22 | 1.64% | 487 | 35 / 10,000 | 11.348 |
| `tasks1` | 加权等待 2,000 | 3,120,010.13 | 71,121.84 | 5.83% | 467 | 58 / 2,000 | 1.202 |
| `tasks2` | FIFO | 3,223,750.40 | 81,856.10 | 0.00% | 489 | — | 0.009 |
| `tasks2` | 队列 2,000 | 3,223,638.14 | 81,743.84 | 0.14% | 481 | 9 / 2,000 | 2.397 |
| `tasks2` | 队列 10,000 | 3,221,997.06 | 80,102.76 | 2.14% | 468 | 35 / 10,000 | 11.861 |
| `tasks2` | 加权等待 2,000 | 3,213,282.79 | 71,388.49 | 12.79% | 428 | 37 / 2,000 | 2.426 |

六次局部搜索都用满评分预算。原顺序提高预算后继续改善，说明 2,000 次时仍有可接受的移动。按加权等待排序在相同预算下接受了更多移动，且两份数据中都优于 10,000 次的原顺序。两份 FIFO 的固定到达项占 WCT 约 97.5%，因此加权等待顺序对应的 WCT 降幅约为 0.14% 和 0.32%，与表中的 WFT 降幅反映同一绝对收益。[完整控制实验 CSV](../results/experiments/controls.csv)

![队列顺序预算和加权等待顺序的加权周转收益与耗时](../results/experiments/controls.svg)

- **左图看收益。** 纵轴是相对同一份数据的 FIFO 的 WFT 降幅，0% 表示与 FIFO 一样，柱越高越好。以 `tasks2` 为例，加权等待 2,000 次的柱为 12.79%，队列顺序 10,000 次的柱为 2.14%。
- **右图看计算开销。** 纵轴是调度算法的实测秒数，对数刻度，点越低表示本次运行耗时越少。比如 `tasks2` 的两种配置分别耗时约 2.426 秒和 11.861 秒。每个点来自一次运行，耗时和目标值的优劣分别从左右两图判断。

## 场景矩阵

局部搜索统一用 2,000 次预算。用控制阶段两份原始数据的 WFT 之和选择顺序，选择目标值更低的加权等待顺序。场景矩阵的原始场景复用控制结果中的 FIFO 和选中的局部搜索结果。

| 场景 | 相对示例集群和原始任务的变化 |
| --- | --- |
| 原始 | 每份课程 CSV 各 1,000 项任务，GPU 速度 35、55、75，显存容量 12、16、24 |
| 压缩到达 | 到达时刻乘以 $3/4$，截止时刻随到达时刻平移，保持每项任务的截止余量不变 |
| 等速 | 三张卡速度都设为 55，保持总速度和显存配置不变 |
| 扩大显存 | 三张卡显存容量都设为 24，保持速度不变 |
| 合成突发 | 固定种子 1729 独立生成 180 项任务。每隔 44 个时间单位释放一批，每批 12 项的到达时刻在 8 个时间单位内散布。保持示例集群配置 |

每组场景都在相同输入上对比 FIFO、SPT、EDF 和选定的局部搜索。

| 数据集 | 场景 | 局部搜索 WFT 降幅 | 最小 WCT 的策略 | 截止违约 FIFO → 局部搜索 | 最少违约数 |
| --- | --- | ---: | --- | ---: | ---: |
| `tasks1` | 原始 | 5.83% | 局部搜索 | 496 → 467 | SPT 163 |
| `tasks1` | 压缩到达 | 7.59% | SPT | 969 → 939 | SPT 296 |
| `tasks1` | 等速 | 5.46% | 局部搜索 | 500 → 496 | SPT 185 |
| `tasks1` | 扩大显存 | 6.86% | SPT | 255 → 243 | SPT 124 |
| `tasks2` | 原始 | 12.79% | 局部搜索 | 489 → 428 | SPT 145 |
| `tasks2` | 压缩到达 | 9.27% | SPT | 960 → 931 | SPT 275 |
| `tasks2` | 等速 | 0.62% | 局部搜索 | 515 → 501 | SPT 189 |
| `tasks2` | 扩大显存 | 4.68% | SPT | 190 → 172 | SPT 102 |
| 合成 | 突发 | 10.12% | SPT | 43 → 37 | SPT、EDF 29 |

例如 `tasks1` 压缩到达时，局部搜索的平均 GPU 利用率由 99.88% 降至 97.22%，吞吐量由 0.408 降至 0.398 任务每时间单位，WCT 同时下降。资源与处理速度指标可以和任务加权目标呈现不同走势。[完整场景 CSV](../results/experiments/scenarios.csv)

![九组场景中三种策略的加权周转时间相对各自 FIFO 的降幅](../results/experiments/scenarios.svg)

**怎样读图。** `T1`、`T2` 分别是 `tasks1`、`tasks2`。每组三根柱都相对本组的 FIFO，FIFO 处在 0% 线上，负数表示 WFT 高于 FIFO。柱越高，该策略在同一组里的 WFT 和 WCT 都越低，因为两项指标只相差本组固定的到达项。例如 `T1 compressed` 中 SPT 为 +35.97%，局部搜索为 +7.59%，因此 SPT 的加权完成时间更小。跨组的百分比基线各自不同，图中保留了 CSV 中所有已绘正负值。

## 如何选择

**两份原始课程数据上，优先降低加权完成时间时选 2,000 次加权等待局部搜索。优先减少截止违约、需要按到达在线派发或重视调度计算开销时，本次结果更支持 SPT。**

| 原始数据 | WCT · SPT | WCT · 局部搜索 | 违约 · SPT | 违约 · 局部搜索 | 单次调度耗时 · SPT / 局部搜索（秒） |
| --- | ---: | ---: | ---: | ---: | ---: |
| `tasks1` | 3,178,606.96 | 3,120,010.13 | 163 | 467 | 0.024 / 1.202 |
| `tasks2` | 3,293,468.32 | 3,213,282.79 | 145 | 428 | 0.025 / 2.426 |

按最小 WCT 计，九组场景中 SPT 领先五组，即两组压缩到达、两组扩大显存和合成突发。局部搜索领先四组，即两组原始数据和两组等速。按截止违约数计，SPT 在八组中单独最少，在合成突发场景与 EDF 并列最少。 [场景原始结果](../results/experiments/scenarios.csv)

局部搜索能提前看到完整任务集，SPT 只派发已到达的任务。表中耗时是生成整份调度的单次算法计时。原始课程数据参与了候选顺序选择，课内变体仍使用同一任务来源，另用独立合成场景补充验证。结论适用于本次集群、负载和预算，所有场景的局部搜索均用满预算，大实例与全局最优的距离仍未知。
