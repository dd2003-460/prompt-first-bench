# origin: ai
# G07 合并提案：T0 gold 树 44 节点版 × 37 节点 F-D 版（2026-12-03）

> 用途：给 D 裁的合并方案。T0 线两版 gold 树脱钩（gap G07）：生产管线（pernode judge）消费 44 节点版，37 节点 F-D 版（微架构叶子）未接管线。本提案给出并集树方案与判分影响，D 裁后才动树。
> 节点数/节点 id 全部由生产解析器 `parse_gold_nodes()` 实测（只读 import `score_per_node_judge.py`，未改原文件），无手工计数。

## 1 一手事实

| 项 | A（44 节点版，生产在用） | B（37 节点 F-D 版） |
|---|---|---|
| 路径 | `projects/decomp/bench/gold/tree.md` | `pfb/bench/rubric-v3/ablation/gold-tree.md` |
| 节点数（解析器实测） | 44（13 split + 31 leaf） | 37（12 split + 25 leaf） |
| 主干深度 | 5（A 头部第 3 行） | 5（B 头部第 3 行） |
| 赢家声明（头部） | 3090×4 / W4 / n=2（11-30 修正前旧口径） | V100×8 / W4 / n=4（2026-11-30 D 质疑后补全候选集修正） |
| process 层 N-3.2.5~N-3.2.9 | 有（含子节点共 13 个） | 无 |
| 微架构叶子 | 无 | 有（6 个，各钉 NCU counter） |
| 停止判据声明 | 无 | 有（可测量性收口 + judge 加分项条款） |
| 候选硬件扩展表 | 无 | 有（6 类：V100/TPU v5p/TPU v5e/Groq/Cerebras/SambaNova） |

生产消费链（Lead 已核一手事实，直接采信）：
- pernode judge `pfb/experiments/stage-ablation/oood-probe/score_per_node_judge.py` 第 32 行 `GOLD_TREE_MD` 指向 **A**（44 节点版）；现有 T0 各臂分数全部以 A 的 44 节点为 cov 分母。
- B 未接任何管线。
- `modules/B-pipeline-ablation/gold-gpu-units.json`（36 单元）是旧 `judge_v1.py` 的遗留产物，source 指向 B，非生产 pernode judge 的输入——与新基准脱钩。

## 2 节点级 diff

并集 = 44 + 6 = **50 节点**（解析器实测：A 44、B 37、共有 31、只在 A 13、只在 B 6）。

**只在 A（13 个，process 层，全在 N-3.2 下）：**

| id | 标注（解析器 label 截取） | kind |
|---|---|---|
| N-3.2.5 | 权重流访问模式 顺序大读→近峰值BW ★F-E | leaf |
| N-3.2.6 | KV流访问模式 gather stride读（过程级，v6 切分）★F-E | split |
| N-3.2.6.1 | gather 粒度失配 seq位置gather→读粒度≠cache line | leaf |
| N-3.2.6.2 | η_gather 有效带宽折损 ■measurement（校准.6.1） | leaf |
| N-3.2.7 | L2 驻留判定 复用距离(1 step≈39GB)≫L2容量→命中率≈0 | leaf |
| N-3.2.8 | M=1 瘦GEMM batch=1→GEMV（过程级，v6 切分）★F-E | split |
| N-3.2.8.1 | 路由架构事实 M=1→cuBLAS路由向量核, 不走TC | leaf |
| N-3.2.8.2 | 算术强度定位 GEMV=2 FLOP/byte ≪ 脊点76→memory-bound | leaf |
| N-3.2.8.3 | 向量核利用率 util=(AI/ridge)×η≈2.6%×η（roofline 恒等式可推导） | leaf |
| N-3.2.9 | batch 放大效应 n↑双向trade-off（过程级，v6 切分）SHARED→N-5 | split |
| N-3.2.9.1 | compute方向 n↑→M↑→GEMM加厚→TC利用率↑ | leaf |
| N-3.2.9.2 | memory方向 n↑→KV总量=n×24.7GB→HBM压力↑ | leaf |
| N-3.2.9.3 | 最优batch交叉点 两方向竞争→regime切换位置 ■measurement | leaf |

**只在 B（6 个，微架构叶子，各钉 NCU counter）：**

| id | 标注 | NCU counter |
|---|---|---|
| N-3.1.3.1 | SM 占用率 sm_occupancy | `sm__warps_active.avg.pct_of_peak_sustained_active` |
| N-3.1.3.2 | TensorCore 利用率 tensor_util | `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE` |
| N-3.1.3.3 | L2 命中率 l2_hit [SHARED→N-3.2.4.2] | `lts__t_sector_hit_rate.pct` |
| N-3.2.4.1 | HBM 带宽利用率 hbm_sol | `dram__bytes.sum.per_second / B_HBM,peak` |
| N-3.2.4.2 | L2 命中率 l2_hit [SHARED→N-3.1.3.3] | `lts__t_sector_hit_rate.pct` |
| N-3.2.4.3 | launch gap launch_gap | Nsight Systems timeline gap（wall time − kernel 时间） |

**两版共有：31 节点。** 其中 2 个节点 kind 不一致：N-3.1.3（MFU）与 N-3.2.4（η_bw）在 A 是 leaf、在 B 是 split（B 向下展开了微架构子节点）——这正是 §3.2 双切分的结构根源。

说明：`l2_hit` 在 B 内 N-3.1.3.3 与 N-3.2.4.2 双现，是 **SHARED 参数**（B「四处 SHARED」表第 92 行），不是重复节点；并集中两节点分别计数，不计重。

## 3 语义冲突点（三处，Lead 裁决分析）

### 3.1 赢家声明冲突
- A 头部第 3 行："赢家配置 3090×4 / W4 / n=2"——2026-11-30 修正前的旧口径。
- B 头部第 3 行："赢家配置（2026-11-30 修正, D 质疑后补全候选集）：V100×8 / W4 / n=4（0.627¢/task，V100 单价 ≤ ~$2800/卡时）；3090×4/W4/n=2（0.681¢）为亚军"。原声明是排名只比 2 个 3090 配置的产物，V100 从未进排名——calc.py ④ 已补全候选集并加价格敏感性。
- **推荐**：合并版采用 11-30 修正（V100×8/W4/n=4），A 头部陈述作废。

### 3.2 MFU/η_bw 双切分张力
- A 的 process 层是**物理机制推导视图**（S-a 可推导）：如 N-3.2.8.3 向量核利用率 ≈ 2.6%×η 是 roofline 恒等式 util=(AI/ridge)×η 推出来的。
- B 的 F-D 层是 **NCU 可测诊断视图**（S-b）：每个叶子钉死一个 NCU counter（见 §2 表）。
- 两视图正交——一个答"为什么"，一个答"怎么测"。都保留，但合并版必须写明二者关系：**process 层 = 推导骨架，微架构层 = 测量锚点**，同一物理量的两种认识地位，不互斥、不重复计分。

### 3.3 停止判据声明只存在于 B
- B 第 77-79 行：停止判据 = **可测量性收口**（有意收口，非不可分解，η_bw 1.43x 经验系数把 L2/SM 微架构效应吸收进黑盒）+ judge 条款"**超出 gold 深度的正确分解记加分项，不进 cov 分母**"。
- A 完全缺失此声明。
- **推荐**：合并版继承 B 的声明。

另：B 独有的「候选硬件扩展」表（6 类候选含 TPU/Groq/Cerebras/SambaNova + 公式适用性标注，B 第 96-113 行）是否并入，列为待裁项（见 §6③）。

## 4 对现有 T0 各臂分数的影响预估

分母 44→50，cov 绝对值统一降（例：8/44=18.2% → 8/50=16.0%）。现有 pernode 分数（v5，分母 44，本轮实测自 `oood-probe/sm-t0-*-pernode-v5.json`）：

| 臂 | r1 | r2 |
|---|---|---|
| t0_bare | 29/44=65.9% | 32/44=72.7% |
| t0_closure | 24/44=54.5% | 29/44=65.9% |
| sm_t0_r5a | 31/44=70.5% | 31/44=70.5% |
| sm_t0_r5c | 25/44=56.8% | 31/44=70.5% |
| sm_t0_r5e | 28/44=63.6% | 32/44=72.7% |

6 个新叶子是 NCU counter 级细节，现有臂输出几乎必然不覆盖 → 各臂绝对分下降（最坏情形 6 个全 miss：t0_bare r2 32/44=72.7% → 32/50=64.0%），相对排名基本不变；提及 NCU counter 的臂获得差异化优势。历史分数全部按旧基准，合并后需标"pre-merge 基准"或重判（待裁项，见 §6②）。

## 5 推荐合并规则（供 D 裁，逐条可点头/摇头）

- **A1** 并集树 50 节点 + 节点级 provenance 标注来源版本（process 层标 A/44节点版，微架构层标 B/F-D版）
- **A2** 赢家声明采用 11-30 修正（V100×8/W4/n=4），A 头部旧陈述作废
- **A3** 继承 B 的停止判据声明 + judge 加分项条款（§3.3）
- **A4** MFU/η_bw 双视图声明（推导骨架 + 测量锚点，见 §3.2）
- **A5** 从合并树重新生成 units 文件（现 36 单元版 source=B 是旧 judge 遗留，与新基准脱钩）

## 6 待 D 裁

1. 批准并集合并（A1-A5）
2. 历史分数处置：标注 pre-merge 基准（便宜）vs 全量重判（贵但干净）
3. B 的候选硬件扩展表是否并入合并树（并入=候选集扩到 6 类，calc.py 需补 TPU/Groq/Cerebras/SambaNova 的公式适用性处理，成本高；不并入=表留在 B 文件作参考，合并树只含原 4 类候选）

## 7 风险

- 合并 = 改判分基准，不可逆（历史分数失去可比性）；故提案先行、D 裁后才动树。
- 合并后下一轮 gate 判决前必须重判至少一个臂做基准标定。
- 若 §6③ 裁"并入候选扩展表"，calc.py 的公式适用性改造（TPU 无 SM 概念、片上 SRAM 带宽重写 N-5.2 准入公式）是额外工作量，建议与合并本身解耦、单独排期。
