# sm-balanced-frontier 方法记录

> origin: ai（D 2026-12-20 指示"这个质量值得记录"）
> 记录对象：balanced-frontier 这次分解 run 用到的方法栈 + 两个核心开关 + 对照臂设计 + 一手结果。
> 所有代码位置为本轮 read_file 核实的一手指针，非记忆复述。

## 一句话

在既有 s5 状态机分解底座上，**只改两个开关**（balanced_frontier + gain_depth_gate），其余与 anti-r4 对照臂完全同题面同预算——用来验证"分支均衡选择 + 深度墙关闭由增益裁决"能否同时治好"厚分支正反馈饿死薄分支"和"深层机制推理被深度墙拦停"两个病。

## 方法栈（从底座到本 run 特有）

底座 = s5 状态机（`oood-probe/s1/s5_state_machine.py`），循环：
recon（一次性粗理解 + 域弹药注入）→ decompose（逐层 INDEX 分解）→ verify（LLM 自指核验）→ 事后矛盾扫描。

底座上常驻的防膨胀/防冗余机制（本 run 与对照臂都开，非本 run 特有）：
- **Q2 正交性**：LLM 判同轮新节点里的冗余项丢弃（`s5_state_machine.py:880`）。
- **Q4 可压缩复杂度判据**：`marginal_gain(子claims, [父claim]) < 0.3` → 该父的全部子节点判"膨胀"丢弃（`s5_state_machine.py:886-909`）。这是"子集相对父几乎无新信息就不留"的机械判据。
- **T20 实例化层分离 + 工作点叶子化**：SKU 名+规格值双命中的 INST 节点、"SKU+计算结果"工作点节点作叶子不进 frontier，把"每卡一个子树"的 O(a×b) 乘积展开压成叶子（`s5_state_machine.py:656-679`）。
- **域弹药注入**（`ammo_provider.py`）：题面含硬件关键词 → 注入本地 KB 卡片清单 + 标准工程分解轴方法论（含可靠性浴缸曲线三段 + λ₀ + D_crit 悬崖，`ammo_provider.py:76-102`）。确定性弹药，非检索。
- **结构化契约**：节点带 `formula`（量=表达式）/`param_table`（常数+来源）/`op_relation`（与兄弟如何运算得父）三字段，机械层零 NLP 直接判闭合（`s5_core.py:1050-1064`）。

## 本 run 的两个核心开关（与 anti-r4 的唯一差异）

### 开关 1：balanced_frontier（分支均衡选择）
`use_balanced_frontier=True, balanced_frontier_k=12, balanced_gap_weight=0.5`
实现 `s5_core.py:971-1033`，替代默认的"最大层全展开"：
- 候选 = 所有未展开叶子（不限最大层——薄分支的开放叶子常在浅层，默认法永远够不到）。
- 每个候选 `score = 分支deficit + 0.5 × 公式自由变量缺口`。
  - **分支deficit** = 该 L1 主分支的 `ref_depth − 本分支平均深度`（ref_depth = 全树最深分支的深度）。分支越浅 deficit 越大，越优先被喂。单节点分支 deficit=0。
  - **公式变量缺口** = 该节点公式 RHS 的自由符号 − 树内已定义符号 − 散文词（`_bal_formula_gap`，`s5_core.py:961`）。缺口大 = 这个节点引出了还没被定义的量，优先展开去补。
- 取 top-12 进本轮 frontier。
- **治的病**：anti-r4 的厚分支正反馈（N1 独大 258 节点、N4 饿死 9 节点）。deficit 项保证浅分支持续被喂到追平。

### 开关 2：gain_depth_gate（深度墙关闭，由增益裁决）
`use_gain_depth_gate=True`，`max_depth=8` 但墙不 break（`s5_state_machine.py:626-637`）。
- 越过 max_depth 后不再硬停，深层节点去留交给三个内生机制裁决：
  - Q4 压缩判据（gain<0.3 丢子）——增益低的自然退出；
  - `no_ness_streak`（连续低增益轮计数，`s5_state_machine.py:1108/1227`）——连续没新信息才停；
  - saturation（无新节点）。
- **治的病**：anti-r4 深层机制推理被 max_depth 墙拦停（KV 系数→MQA→PagedAttention 这类纯机制链挖不下去）。增益高的机制链可以继续深挖。

## 对照臂设计

- 对照臂 = anti-r4（`oood-probe/s1/checkpoints/sm-t0-anti-r4.mid.json`，744 节点 / 4 轮 / 2h）。
- 同题面（run.py 从 anti 产物取 question，防漂移，`run.py:27`）、同节点预算 800、同模型 qwen3.8-27b-mtp。
- 唯一差异 = 上述两个开关。manifest `fixed` 块固化了全部参数（`manifest.json`），grid 单格 `t0-bal/t0/r1`。
- 判据：分支均衡度（各 L1 主分支节点数方差）+ 深层机制/场景比 + gold 覆盖率（同 judge 版本）。

## 一手结果（本 run，`result/t0-bal-t0-r1.json`）

- 842 节点 / 6.3h / state=incomplete（800 预算用完时 115 pending 未验完）。
- 分支均衡达成：5 个 L1 主分支各 130-200 节点（N1 内存 130 / N2 算力能效 136 / N3 推理特性 170 / N4 吞吐建模 200 / N5 成本 156），均深 8-10，最深 15-17。对比 anti-r4：N1=258 独大、N4=9 饿死。
- 深层是机制不是枚举：路径深 ≥10 的末端节点里 86% 机制/公式/修正，14% SKU+场景绑定。最深链（路径深 17）全程机制推理（KV 系数 2 含义 → MQA 变体 → 数值修正 → PagedAttention 块表元数据）。

## 已知缺陷（记录在案，非遗漏）

1. **state=incomplete**：800 节点预算耗尽时还有 115 pending 未 verify。final-verify-drain 只消化一部分。覆盖率判分须按"已验节点"口径算。
2. **L2 子分支粒度复发饥饿**（2026-12-20 实测）：balanced_frontier 的 deficit 只在 L1 主分支粒度工作（治了 N1/N4 饿死），但在成本分支内部，可靠性子分支输给 PUE/电价/价格波动。实测：可靠性/磨损链 anti-r4 有 43 节点（浴缸三段 + 干预杠杆层全在），本 run 只剩 6 个真命中。**同一个饥饿病细一层又犯**——deficit 分需要下沉到子分支粒度，并叠加可干预性权重（见 objfunc-signal-log 2026-12-20 条目）。

## 代码位置索引

| 机制 | 文件:行 |
|------|---------|
| balanced_frontier_select | `oood-probe/s1/s5_core.py:971` |
| 公式变量缺口 _bal_formula_gap | `oood-probe/s1/s5_core.py:961` |
| frontier 选择分支（开关接入点） | `oood-probe/s1/s5_state_machine.py:640-654` |
| 深度墙关闭（gain_depth_gate） | `oood-probe/s1/s5_state_machine.py:626-637` |
| Q4 压缩判据 | `oood-probe/s1/s5_state_machine.py:886-909` |
| T20 实例化层分离 | `oood-probe/s1/s5_state_machine.py:656-679` |
| 域弹药 + 分解轴方法论 | `oood-probe/s1/ammo_provider.py:76-102` |
| 节点结构化契约字段 | `oood-probe/s1/s5_core.py:1050-1064` |
| run 脚本 + manifest | `data/sm-balanced-frontier/scripts/run.py`, `manifest.json` |
