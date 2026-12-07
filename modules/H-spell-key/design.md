# design · H-spell-key（三臂对照控制变量矩阵 + 操作化）
# origin: ai · 2026-12-08 补写（自 INDEX.md + compare/design.md + 各 RESULT 文件头抽取）

## 三臂控制变量矩阵（stage01 原型，27B 硬件选型题）
| 变量 | 咒语臂 arms/arm-spell/ | 底座臂 arms/arm-baseline/ | 裸跑臂 arms/arm-bare/ |
|---|---|---|---|
| 题面核心段 | 逐字相同（sha 3de1538698f55fe6） | 同左 | 同左 |
| 脚手架 | 4 句咒语 + "—— 题目 ——" | V0-baseline 完整 prompt（sha cf2f82cf9ad9c5cf，字节级一致，正源 bench/rubric-v3/ablation/formal-matrix/prompt-V0-baseline.txt） | 仅一句"请把拆解过程和最终判断都写出来" |
| 模型/通道 | qwen3.8-27b-mtp @ 127.0.0.1:8787，thinking 全开，temp 0.7，max 16000 | 同左（底座臂现成 run 跑于 11-02，跑前须确认同模型同通道，否则对照无效） | 同左 |
| 每臂 run 数 | 3（后续扩 5） | 3 | 3 |
| 角色 | 被测对象 | PFB 基准 | 下界（无脚手架） |

唯一变量 = 脚手架 prompt。题面三臂逐字相同是对照公平性的硬约束。

## 判据操作化（两轴，compare/design.md）
- **轴 1 机械自洽（确定性，零 LLM）**：`experiments/stage-ablation/oood-probe/idea53-scorer.py`
  对分解树做正交/完备/量纲/饱和四检查 → 结构得分。判"承重结构塌没塌"，绕开 CoT
  "看着对其实没在算"的坑。注意 scorer 当前口径是 GPU 瓶颈因子树，27B 选型题恰在该域；
  若咒语臂产出树与该域不符，先登记再判，不强行套。
- **轴 2 离散精确匹配（确定性，零 LLM）**：`compare/extract_signals*.py` 逐 run 抽承重项
  （retry_factor/cost_two_terms/bandwidth_bottleneck/has_tree/orthogonal_check/contradiction 等
  boolean 信号）→ `compare/signals-result*.json`。
- **闸门**：`compare/validity_gate.py` + `apply_gate.py`（v3 起）——把"判定条件其实是确定的"
  规则从 prompt 散文抽成独立机械节点（ValidityGate 模式）。
- **禁止**：LLM 自评判据（CoT 看着对其实没在算的坑）；拿配对一致率直接下结论
  （0.238 假信号教训：底座臂 JSON 没字段装批判性分析 = 格式假象，见 RESULT-025.md）。

## 测试床演化（近封闭 → 开放）
- stage01/02.5/03 原型：27B 硬件选型（近封闭，idea53 域）。
- N16（nodes/n16-opopt/）：真实 4×V100 SXM2 @ 180W decode 掉速（175 tok/s @ 并发 6，
  带实测 ground truth）——真开放算子优化题。锚点 anchors.py（确定性零 LLM），
  最硬承重锚点 F3 = KV 天花板（ctx 32K → 单序列 KV ≈ 6.44 GB → 最大并发 ≈ 6.7 ≈ 实测拐点 6）。
- stage02.5 节点序列：N07（MI300X 5.3TB/s）→ N12（H100 3.35TB/s）→ N13（A100 2039GB/s 单位换算）
  → N14（过易弃）→ N15（相关当因果）→ N16V（版本混淆）。

## 臂配置演进
- 原型：spell/baseline/bare 各 3 run。
- N16：spell n=5 / baseline n=3 / bare n=3（每阶段独立，共 33 runs）。
- 咒语校准：stage03 rule4 从"拒绝给结论"校成"区间处理不确定性"（spell_calibrated.txt）；
  stage02.5 加反幻觉条款（n12-newspell）。
