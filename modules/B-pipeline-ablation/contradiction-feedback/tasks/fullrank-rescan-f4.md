# TASK: F4 推广——题卡全量满秩重扫 + SOP 回灌

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push（pfb 仓，只 add 本任务产出文件）

## 背景（自包含）

矛盾检测器 v1.2（decomp 仓 e6367dc）已实现因子级唯一性：对数域因子-方程矩阵 → 秩 r、自由度 d=因子数−r，三态判定（唯一解 rc0 / 无解 rc1 / 多解 rc2+自由方向）。V100 实证：乘积守恒盲区（3072×2.34 vs 4096×1.752 都≈900）从"判 clean"翻成"rc1，因子错 25%/34% 曝光"。13-case 回归 Lead 已独立复跑通过。

本任务是最后一轨：把这个判据从"一个实例"推广到"全部题卡 + SOP 机械判据"。

## 任务

**F4.1 题卡全量满秩重扫**（范围：下面 10 张卡，来自 design.md 2026-12-08 实测清单，187 张中 grep GB/s|TFLOPS|TDP|Watt 命中）：
1. pfb/modules/00-ops/data/cards/outreach/candidates.md
2. pfb/modules/A-eval-infra/mechanical-judgment/data/cards/TASK-A12-judge-dual-pilot-selfcontained.md
3. pfb/modules/B-pipeline-ablation/contradiction-feedback/data/cards/task-card-t0-35-cold-variant.md（V100 盲区实例）
4. pfb/modules/B-pipeline-ablation/contradiction-feedback/data/cards/task-card-t0-35-nominal-gap.md
5. pfb/modules/B-pipeline-ablation/stage-ablation/data/cards/stage-ablation/pipeline-checklist.md
6. pfb/modules/B-pipeline-ablation/stage-ablation/data/cards/stage-ablation/repair-loop-diff-prep-20261124.md
7. pfb/modules/D-decomp-state-machine/T53-bus/data/cards/TASK-D06-t53-file-bus/lead-to-cc.md
8. pfb/modules/E-sota-benchmark/drb-bench/data/cards/TASK-B13-t53c-bench-dispatch.md
9. pfb/modules/E-sota-benchmark/drb-bench/data/cards/TASK-E01-t53c-dr-sota-research.md
10. pfb/modules/G-think-mechanism/think-trigger/data/cards/think-trigger/decomposition.md

逐卡处理：
- 判断该卡是否真有"宏观量=因子乘积"结构（#1/#5/#6/#10 疑似间接提及，无结构的跳过并注明原因，不硬凑）
- 有结构的：列出因子-方程矩阵，算 r 和 d，标出 d>0 的自由方向（哪些因子无独立锚点=合成值嫌疑）
- 只标注，不改题卡数值（数值修改是另一条线，本任务只出诊断）

**F4.2 SOP 回灌**：`pfb/modules/B-pipeline-ablation/contradiction-feedback/contradiction-sop.md` §4 的"乘积守恒盲区检查"目前是人工判据（"回头查每个因子各自有没有独立锚点"）。升级为机械判据：
- 写成可执行步骤：①列出宏观量的全部因子 ②对每个因子列独立核验方程（不经宏观乘积）③对数域算矩阵秩 r ④d=因子数−r，d=0 唯一确定 / d>0 输出自由方向=盲区 ⑤d>0 的卡标"合成值嫌疑"待补锚
- 保留原有人工判据作为兜底（机械判据只覆盖乘积式，非乘积结构仍走人工）
- SOP 改动最小化：只动 §4 那一条 bullet + 末尾三态声明，不动其他节

## 产出

- `pfb/modules/B-pipeline-ablation/contradiction-feedback/research/fullrank-rescan-20261208.md`：10 卡逐卡结果表（卡号/有无乘积结构/因子数/r/d/自由方向/合成值嫌疑标注/跳过原因）
- `contradiction-sop.md` §4 升级（git diff 应只含 §4 一处）
- pfb 仓 commit + push

## 验收（Lead 独立核）

1. 10 卡全覆盖：每张卡要么有满秩状态块，要么有跳过原因，无遗漏
2. V100 实例卡（#3）必须复现 d=1→补锚后 d=0（与 F1/F2 数字一致，不一致=错误）
3. SOP diff 只动 §4，其他节零改动
4. 矩阵秩数字可复算（Lead 抽 2 卡手算核对）

## 失败降级

- 卡内宏数量无法解析成乘积式 → 标"非乘积结构，走人工判据"，不算失败
- 输出超限 → 分卡增量写盘（每 3 卡落盘一次），truncated 先核磁盘
- SOP 改动波及 §4 以外 → 回滚，只重试 §4 单点
