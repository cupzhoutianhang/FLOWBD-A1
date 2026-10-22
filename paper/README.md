# FLOWBD-A1 论文配套代码与示例

本目录对应中文稿《FLOWBD-A1辅助的铁铬液流电池自动建模与批量仿真》的图3—图7和相关统计。运行入口读取随附CSV，输出图表、统计指标和本次运行记录。参考MPH与三工况任务清单示例一并提供。

## 快速复现

需要 Python 3.10 及以上版本。以下命令从仓库根目录执行，Windows、Linux和macOS的Python入口均可使用。

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r paper/requirements.txt
python paper/reproduce.py
python -m unittest discover -s paper/tests -v
```

图表位于 `paper/output/fig3.png` 至 `fig7.png`，并同时导出PDF及 `metrics.json`、`run_info.json`。相同输入在不同字体或Matplotlib版本下可能有细微排版差异；主要数值与图中数据不随版本变化。`requirements-tested.txt`记录本次实测的主要依赖版本。

只核算统计指标时无需绘图库或COMSOL：

```bash
python paper/reproduce.py --metrics-only
```

自定义目录及分辨率：

```bash
python paper/reproduce.py --data-dir paper/data --output-dir paper/output --dpi 600
```

## 目录与论文对应

| 位置 | 内容 | 论文位置 |
|---|---|---|
| `data/task_outcomes_v4.csv` | 最终有效状态记录 | 第4.1节、图3 |
| `data/paired_outputs_v4.csv` | 72组内部配对电压与压降 | 第4.2节、图4 |
| `data/batch_rounds_v4.csv` | 批次执行阶段计数 | 第4.3节、图5a、5b |
| `data/failure_categories.csv` | 单独汇总的93项错误计数 | 第4.3节、图5c |
| `data/time_assumptions_v4.csv` | 人员时间情景参数 | 第4.4节、图6 |
| `data/battery_response_v4.csv` | 375个工况点及派生指标 | 第4.5节、图7 |
| `models/` | 作者提供的COMSOL参考模型 | 第3.1—3.2节 |
| `scripts/` | 数据检查、统计及绘图 | 图3—图7复算 |
| `examples/three_cases.json` | 深度1.4 mm、流量10/25/40 mL/min的任务定义 | 三工况配置示例 |
| `manifest.json` | 已发布数据和模型的SHA256 | 文件完整性检查 |
| `preview/` | 此次运行生成的预览与指标 | 快速浏览 |

## 工况清单示例

```bash
python paper/plan_cases.py
```

生成 `paper/output/cases.csv`，每行记录工况编号、带单位的参数和 `pending` 状态。此命令只准备任务输入，不调用求解器，也不会生成模拟的成功记录。

实际求解需要自行安装并获得COMSOL及模型所需模块的许可。在COMSOL 6.3中打开 `models/iron_chromium_interdigitated_reference.mph`，核对参数、几何选择、网格、研究步和结果定义后运行。模型中 `W_ch` 表示流道深度，`U` 表示体积流量；此映射只适用于本参考文件。已有批量模型操作代码保留于仓库根目录的 `skills/comsol-automated-modeling/scripts/`，其历史说明见 `docs/LEGACY_README.md`。

参考模型的配置和适用范围见 [MODEL_NOTES.md](MODEL_NOTES.md)，数据字段与统计口径见 [data/README.md](data/README.md)。本次发布已测试CSV复算和工况清单导出，未重新执行COMSOL批量求解；旧自动化脚本未在此次发布中做许可环境的集成测试。完整FLOWBD-A1宿主、LLM服务配置和MCP服务实现不在本次公开文件中，因此不能仅凭本目录复现完整智能体系统。

## Search与外部文献对比

本包中的72组配对数据是内部参考流程与智能体输出比较。尚未提供完成工况匹配的外部文献对照数据，也未实现Search连接器。`examples/literature_comparison_template.csv`只提供原文来源、条件、单位和对比数值的空表结构，供后续真实检索和人工复核使用。

## 结果预览

图3为任务类别比较，图7为375点后处理。

![图3任务完成情况](preview/fig3.png)

![图7工况后处理](preview/fig7.png)

复算得到的智能体最终有效比例为433/480=90.2083%；电压和压降平均绝对相对差分别为0.203333%与0.466144%；给定人员时间情景下的GUI与智能体交点为18.5714项。统计含义和局限以论文及数据说明为准。

## 引用与版本

本文对应发布标签为 `paper-repro-2026-10-22`。引用时请注明仓库地址、该标签及访问日期。论文图1、图2为另外绘制的流程示意，不由本数据绘图入口生成。代码遵循仓库根目录MIT许可证；运行COMSOL需要独立许可，仓库不包含COMSOL软件或许可文件。
