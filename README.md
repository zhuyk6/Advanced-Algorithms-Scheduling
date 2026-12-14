# 异构 GPU 集群调度

高级算法课程项目，模拟任务在不同计算速度和显存容量的 GPU 上就绪、分配和执行。每张 GPU 同一时刻至多执行一项任务，任务到达后才可启动，执行期间不可抢占。主要目标是最小化加权完成时间（WCT），截止时间作为软约束，违约次数单独统计。 [调度模型与指标](docs/model.md)

## 快速开始

需要 Python 3.13 或更新版本和 `uv`。在仓库根目录运行一个两任务、单 GPU 的例子。

```sh
trace_dir=$(mktemp -d /tmp/gpu-scheduling.XXXXXX)
uv run scheduling data/small/future-heavy.csv --cluster configs/small-single.json \
  --policy fifo --trace "$trace_dir/future-heavy.csv"
```

终端输出 JSON 指标，这个例子的 `weighted_completion_time` 为 `32`，`deadline_misses` 为 `1`。`--trace` 另外写出逐任务 CSV，包含 GPU、到达、启动、完成时刻和违约标记。

`--policy` 支持 `fifo`（默认）、`spt`、`edf` 和 `local-search`。三种在线基线从已到达且能分配给空闲 GPU 的任务中选择，分别优先到达最早、预计执行最短和截止时刻最早的任务。 [FIFO 复现依据](docs/research/fifo.md)

## 运行离线局部搜索

局部搜索读取完整任务集，从 FIFO 调度出发移动任务，只接受降低 WCT 的候选。下面在一份课程数据上复用实验中的加权等待顺序。

```sh
uv run scheduling data/tasks1.csv --cluster configs/example-cluster.json \
  --policy local-search --candidate-order weighted-wait --max-evaluations 2000
```

`--max-evaluations` 默认为 2,000 次候选评分，设为 `0` 时返回 FIFO。`--candidate-order` 默认为 `queue`，`weighted-wait` 在相同插入距离内优先尝试加权等待时间较大的任务。 [局部搜索、伪代码与复杂度](docs/local-search.md)

## 复跑调度实验

先跑七个小实例，与离线最优解对照。把输出写入新的临时目录，方便与仓库中的结果比较。

```sh
results_dir=$(mktemp -d /tmp/scheduling-experiments.XXXXXX)
uv run python scripts/run_experiments.py --output "$results_dir" --stage small
```

小规模对照生成 `small-optimal.csv`。省略 `--stage small` 后会运行完整实验，并生成预算与候选顺序对照 `controls.csv`、场景对照 `scenarios.csv`。安装 Gnuplot 后可加 `--plots` 生成对应 SVG。 [实验配置与图表读法](docs/experiments.md) · [仓库中的实验结果](results/experiments/)

**怎样解读结果。** 两份原始课程数据上，2,000 次加权等待局部搜索的 WCT 更低，SPT 的截止违约更少。九组场景按 WCT 比较，SPT 领先五组，局部搜索领先四组。同一场景下，加权周转时间（WFT）与 WCT 的排序相同，实验图用相对 FIFO 的 WFT 降幅表示收益。局部搜索可提前看到完整任务集，比较结果包含这项信息优势。 [原始数据对比与策略选择](docs/experiments.md#如何选择)

## 仓库导航

- **需求与设计。** 查看课程任务、术语和离线问题的复杂性。 [课程要求](REQUIREMENTS.md) · [术语表](GLOSSARY.md) · [NP-hard 证明](docs/complexity.md)
- **代码入口。** 从命令行进入调度仿真和指标计算，小规模精确求解器用于实验对照。 [CLI](src/scheduling/cli.py) · [基线仿真](src/scheduling/simulation.py) · [局部搜索](src/scheduling/local_search.py) · [指标](src/scheduling/metrics.py) · [精确求解](src/scheduling/exact.py)
- **数据。** 课程任务 CSV、小实例和 GPU 配置均可直接读取。 [任务数据](data/) · [GPU 配置](configs/) · [小实例映射与生成方式](docs/experiments.md#实例来源与输入查看)
- **协作。** 开发约定、领域文档和事项流程从仓库指南进入。 [AGENTS.md](AGENTS.md) · [协作指南](docs/agents/)

## 开发检查

`make check` 运行 Ruff 和 ty，`make test` 运行 pytest。调整 Python 文件格式时使用 `make format`。

## 许可证

本仓库采用 MIT 许可证。 [许可证全文](LICENSE)
