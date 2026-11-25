# FLOWBD-A1：铁铬液流电池COMSOL自动建模与流场智能优化

本仓库按功能分为两部分：

1. **COMSOL自动建模与批量仿真**（`paper/`、`skills/`、`docs/`、`examples/`）：中文稿《FLOWBD-A1辅助的铁铬液流电池自动建模与批量仿真》的配套数据、图表复现代码、参考COMSOL模型及历史自动化脚本。
2. **流场设计AI智能体：GP主动学习与贝叶斯优化**（`gpbo/`）：英文稿 *An AI Agent for Flow-Field Design through Active Learning and Bayesian Optimization* 的完整代码、400条存档响应、基准结果与复现日志。

## 一、COMSOL自动建模论文复现入口

中文稿《FLOWBD-A1辅助的铁铬液流电池自动建模与批量仿真》的图3—图7、统计指标和示例集中在 [paper/](paper/README.md)。

```bash
git clone https://github.com/cupzhoutianhang/FLOWBD-A1.git
cd FLOWBD-A1
python -m pip install -r paper/requirements.txt
python paper/reproduce.py
python -m unittest discover -s paper/tests -v
```

支持Python 3.10及以上版本。输出默认位于 `paper/output/`。CSV统计与图表复算不需要COMSOL或LLM账号。完整说明、文件索引和运行范围见 [论文配套目录](paper/README.md)。

### 目录与用途

| 目录 | 用途 |
|---|---|
| `paper/data/` | 论文统计、配对输出、批次、成本及375点响应表 |
| `paper/scripts/` | 数据检查、指标复算和图3—图7绘制 |
| `paper/models/` | 作者提供的COMSOL 6.3参考MPH |
| `paper/examples/` | 三工况任务定义和外部文献对照空表 |
| `paper/preview/` | 此次复现生成的图表及数值结果 |
| `skills/comsol-automated-modeling/` | 历史COMSOL模型操作脚本及相关说明 |
| `docs/LEGACY_README.md` | 原版使用文档，供查阅旧流程 |

运行方式、依赖和数据字段见各目录说明。参考MPH的实际求解需要COMSOL及相关模块许可。

## 二、流场设计AI智能体（`gpbo/`）

复现入口：

```bash
git clone https://github.com/cupzhoutianhang/FLOWBD-A1.git
cd FLOWBD-A1/gpbo
python -m pip install -r requirements-lock.txt
python -m pip install -e ".[plots]"
python examples/replay.py --method GP-EI --seed 0 --plot
python examples/verify_reference.py
python -m unittest discover -s tests -v
```

需要Python 3.12。存档复现不需要COMSOL；在线评估器需要MPh与COMSOL 6.3许可。完整说明见 [gpbo/README.md](gpbo/README.md)。

### 目录与功能

| 目录 | 功能 |
|---|---|
| `gpbo/src/flowbd_bo/` | 智能体核心：GP模型、EI/UCB/AL/greedy采集、批次虚拟观测、持久化优化器状态、存档与COMSOL评估器、验证与回放引擎 |
| `gpbo/examples/` | 运行入口：单次回放、四套基准协议、十模型分组验证、GP与Shapley分析、在线COMSOL运行、整体复跑与参考核对 |
| `gpbo/configs/` | 在线COMSOL运行的配置模板（模型路径、参数映射、输出单位、候选表） |
| `gpbo/data/raw/` | 400条原始标量存档及累计响应表 |
| `gpbo/reference/` | 冻结参考结果：查询历史、轨迹、分组预测、Shapley值、敏感性与审计表 |
| `gpbo/review_results/` | 完整复跑的数值输出（500次运行、78,000次查询） |
| `gpbo/review_logs/` | 复跑的真实stdout/stderr、执行清单与输出哈希 |
| `gpbo/tests/` | 优化器完整性测试与COMSOL接口mock测试 |
| `gpbo/docs/` | 方法、智能体架构、数据字典、在线配置、参考结果及正文数值核对 |

自动测试见 `.github/workflows/gpbo.yml`，仅在 `gpbo/` 变动时运行。该部分的固定标签为 `gpbo-ces-2026-11-25`。

## 固定版本与许可

COMSOL自动建模部分的固定标签为 `paper-repro-2026-10-22-r2`，流场智能体部分为 `gpbo-ces-2026-11-25`。文件校验清单见 [paper/manifest.json](paper/manifest.json)，数据口径见 [数据说明](paper/data/README.md)。两部分代码均采用根目录MIT许可证；COMSOL软件与许可文件不属于仓库内容。
