# 数据字段与统计范围

数据和模型由作者原始论文材料复制，数值未改动；复制文件的SHA256列于上一级 `manifest.json`。`failure_categories.csv`的源文件名为 `fig4_failure_categories.csv`，此处按内容改名，数值及字节内容保持原样。

| 文件 | 行数与含义 | 字段 |
|---|---|---|
| task_outcomes_v4.csv | 1440条最终状态；三种方法分别480条，40个任务编号各12轮 | method, task_type, round, task, valid |
| paired_outputs_v4.csv | 72组内部配对输出 | case_id, reference_voltage_V, agent_voltage_V, reference_pressure_kPa, agent_pressure_kPa |
| batch_rounds_v4.csv | 五种规模各10轮，共50行 | submitted, round, generated, configured, solved, valid |
| time_assumptions_v4.csv | 三种方法的给定时间参数，单位min | method, preparation_min, active_min_per_case, review_min_per_case, solver_min_per_case |
| battery_response_v4.csv | 15个深度×25个流量，共375行 | depth_mm, flow_mL_min, voltage_V, pressure_kPa, single_loop_hydraulic_W, illustrative_score |
| failure_categories.csv | 六类错误，共93项单独汇总计数 | category, count |

状态记录不区分首次完成、自动重试和人工接管，不能当作无人干预成功率。40个任务的重复轮次也不等于480个独立新任务。

配对输出用于评价内部数值一致性，不是公开文献或实验对照。相对差以参考值为分母；均值±1.96倍样本标准差用于报告描述性界限，不是该界限的置信区间。

批次阶段表含3240项提交和320项最终无效记录；93项错误分类没有逐任务映射，不能与320项合并或互相替代。人员时间来自情景参数，不能当作本次实测耗时。

作者将375点确认并用于论文的COMSOL仿真结果后处理；本次仓库发布只验证了文件复制一致性、数值复算与绘图，没有重新运行375个工况。逐工况的模型、研究步、求解日志和CSV行之间的完整对应关系仍需作者补充。响应表达式与CSV逐点一致本身不构成仿真来源或模型正确性的独立证明。

单侧水力功率按 `Q[mL/min] * delta_p[kPa] / 60000` 换算为W；未包括泵效率或另一侧回路。复合指标为 `(V-0.98)/0.08 - 0.22*ln(1+delta_p)`，其中V和压降分别取V和kPa表示的数值。它是预设评分，不是电池效率或净功率。绘图数据始终从CSV读取，复现入口不使用响应表达式生成替代数据。
