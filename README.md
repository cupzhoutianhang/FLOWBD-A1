# FLOWBD-A1论文配套材料与COMSOL自动化代码

本仓库整理铁铬液流电池自动建模研究的配套数据、图表复现代码、参考COMSOL模型及历史自动化脚本。

## 论文复现入口

中文稿《FLOWBD-A1辅助的铁铬液流电池自动建模与批量仿真》的图3—图7、统计指标和示例集中在 [paper/](paper/README.md)。

```bash
git clone https://github.com/cupzhoutianhang/comsol-automation-skill.git
cd comsol-automation-skill
python -m pip install -r paper/requirements.txt
python paper/reproduce.py
python -m unittest discover -s paper/tests -v
```

支持Python 3.10及以上版本。输出默认位于 `paper/output/`。CSV统计与图表复算不需要COMSOL或LLM账号。完整说明、文件索引和运行范围见 [论文配套目录](paper/README.md)。

## 内容

| 目录 | 用途 |
|---|---|
| `paper/data/` | 论文统计、配对输出、批次、成本及375点响应表 |
| `paper/scripts/` | 数据检查、指标复算和图3—图7绘制 |
| `paper/models/` | 作者提供的COMSOL 6.3参考MPH |
| `paper/examples/` | 三工况任务定义和外部文献对照空表 |
| `paper/preview/` | 此次复现生成的图表及数值结果 |
| `skills/comsol-automated-modeling/` | 历史COMSOL模型操作脚本及相关说明 |
| `docs/LEGACY_README.md` | 原版使用文档，供查阅旧流程 |

本次发布验证的是CSV统计、绘图与任务清单示例。参考MPH的实际求解需要COMSOL及相关模块许可；历史自动化脚本未在本次发布中做COMSOL集成测试。完整FLOWBD-A1宿主和MCP服务实现不在本次公开材料中；Search对照表尚无外部文献配对结果。请按各目录说明区分统计复算、配置示例与真实求解。

## 固定版本与许可

论文配套材料的固定标签为 `paper-repro-2026-10-22`。文件校验清单见 [paper/manifest.json](paper/manifest.json)，数据口径见 [数据说明](paper/data/README.md)。代码采用根目录MIT许可证；COMSOL软件与许可文件不属于仓库内容。
