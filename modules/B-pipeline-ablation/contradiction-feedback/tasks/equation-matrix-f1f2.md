# TASK: 因子-方程矩阵盘点 + 满秩扩充设计（F1+F2）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过

## 背景（自包含）

矛盾检测器对宏观量（如 GPU 带宽）用"双路径冗余锚定"：两条算法路径算同一宏观量，对上判 clean。盲区：底层因子错配但乘积守恒时全盲（V100 实证：题卡 3072bit×2.34 合成值 vs 真值 4096bit×1.752，乘积差 0.33% 但因子错 25%/34%）。
D 定案修法：核验方程数 ≥ 独立因子数且线性无关（满秩），解空间唯一化；矛盾以"多解"暴露。北极星：r=rank(方程矩阵)，d=因子数−r，d>0=残余多解空间。

## 任务

**F1 盘点**（读 `projects/decomp/bench/scripts/contradiction-detector-cold.py`，331 行）：
1. 列出检测器对每个宏观量实际有几条独立核验方程、各依赖哪些因子
2. 建因子-方程矩阵（行=因子，列=方程，1/0），对数域线性化后算秩 r 和自由度 d
3. SVD tolerance 扫描 1e-8~1e-3，选平台区（秩判定不抖动的区间）
4. 盲区清单：d>0 的量全集。验收锚：V100 带宽行必须 d=1（复现 12-08 实证，复算 3072×2.34/8 vs 4096×1.752/8）

**F2 扩充设计**（用 `knowledgebase/hardware/datacenter-cards.json`，自带 source_url 字段）：
1. 每个缺锚点因子找独立一手来源（优先 knowledgebase 的 source_url；没有才外查，外查 URL 必须 curl 可达）
2. 设计新核验方程使 V100 带宽 d=0，每新方程带独立来源
3. 满秩验证：扩充后矩阵 rank=因子数
4. 诚实降级：datasheet 也没单列的因子标 [待核验]，d 不强压 0

## 产出

- `pfb/modules/B-pipeline-ablation/contradiction-feedback/research/equation-audit-20261208.md`（F1：矩阵+tolerance 扫描+盲区清单）
- `pfb/modules/B-pipeline-ablation/contradiction-feedback/research/equation-design-20261208.md`（F2：来源表+新方程+满秩验证）
- commit pfb 仓，push

## 验收（Lead 独立复算）

1. V100 带宽行 d=1（改前）→ d=0（扩充后）
2. 每个新方程有独立一手来源 URL（Lead 抽 ≥1 个 curl 验证）
3. tolerance 平台区有数字（不是"大概稳定"）
4. 零编造：矩阵每个 1/0 对应检测器代码行号

## 失败降级

- 检测器方程结构比预期复杂（非线性耦合）→ 落盘结构描述+卡点，报 Lead，不硬算
- 因子来源全缺 → 标 [待核验] 清单，不虚填
- 输出超限 → 分节增量写盘（F1 写完 commit 再 F2），truncated 先核磁盘
