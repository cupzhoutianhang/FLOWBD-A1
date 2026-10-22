# 参考模型配置

`models/iron_chromium_interdigitated_reference.mph`按作者提供文件原样公开，保存版本为COMSOL Multiphysics 6.3.0.290。仓库不包含COMSOL安装程序、授权文件、API密钥或账号配置。

| 项目 | 参考设置 |
|---|---|
| 维度与构型 | 三维铁铬液流电池、叉指流道 |
| 流动接口 | br、br2；不可压；忽略惯性项；未启用重力 |
| 电化学 | tcd负极、tcd3正极、tcd2膜；Nernst–Planck与电荷守恒 |
| 反应 | Nernst平衡电位、Butler–Volmer、质量作用定律交换电流 |
| 基准几何 | 深度W_ch=1.4 mm、宽度K_ch=2 mm、肋间距W_rib=2 mm |
| 基准条件 | U=25 mL/min、SOC=0.5、平均电流密度140 mA/cm²、T=338.15 K |
| 电极与膜厚度 | 0.5、0.05 mm |
| 膜固定电荷 | 初始c_fix=0；stat2辅助扫描目标为-cHm，cHm=1.99 mol/L |
| 研究步骤 | 电流分布初始化及多个稳态步骤；stat2、stat3、stat4的研究步相对容差为10^-4 |

物性、反应参数和方程作用域应结合模型文件与论文表1核对；参数在模型中有值不等于已完成独立测定或验证。不能用标准电位直接代替所有工况的电极电位，也不能把膜参数的初始值当作所有收敛解中的值。

参考文件提供可检查的模型配置，不是375个工况的运行档案。若数据使用该固定物性、忽略惯性的配置，固定几何下的压降—流量缩放关系需要与原始解核对；如存在非线性阻力、不同求解配置或不同压力定义，应记录实际设置。此仓库未把任何缺失的设置补写为既成事实。

外部说明：[COMSOL Brinkman接口](https://doc.comsol.com/6.3/doc/com.comsol.help.porous/porous_ug_fluidflow_porous.07.095.html)、[Brinkman理论及非线性阻力](https://doc.comsol.com/6.3/doc/com.comsol.help.edecm/edecm_ug_fluidflow.09.122.html)、[MPh模型API](https://mph.readthedocs.io/en/stable/api/mph.Model.html)。
