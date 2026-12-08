# defgate-mechanization · 任务卡批次 2（03-dispatch 第二轮）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过

## 范围（批次 2：K4+K5 一个 sub / K6 一个 sub；K3 规则接入=Lead 自己做；K7 环外判定=待 arena 通道）

**K4 标注树**（owner: sub-A）
- 源：`pfb/bench/defgate/tests/control.json`（6 节点）+ V2 探针树转换产物（35 节点，`python3 bench/defgate/md2tree.py <V2.md> <out.json>` 生成，V2.md 路径见 knowledgebase/hardware/research/posterior-derivation-probe-20261208.md）
- 产出 `pfb/bench/defgate/calibration/annotated-tree.json`：节点 ≥10，每节点加 `label` 字段 ∈ {valid_leaf, tautology, missing_def, algebra_expansion}
- 标注判据（机械可查）：tautology=definition 只是重述节点名或拆成无定义的子词；algebra_expansion=definition 是纯代数展开（拆细但未引入新约束/新测量）；missing_def=definition 空；valid_leaf=带操作性定义（怎么测量/查哪个表）
- 每节点附 `label_reason` 一句话

**K5 精度测量**（owner: sub-A，依赖 K4）
- 跑 `decomp-gate-counter.py` 于标注树，对照 label 算 4×(TP/FP/FN) 矩阵
- 产出 `calibration/precision-receipt.json`：按类 precision/recall；硬门禁=missing_def 类 recall=1.0（计数器对该类是空值检查，理论必 1.0，实测确认）
- 注意：计数器目前只有 3 判据（缺定义/自指/断锚点），无 tautology/algebra_expansion 判据——这两类的"检出"记为 FN（当前能力边界），receipt 里显式区分"判据缺失导致的 FN"vs"判据失效导致的 FN"

**K6 三层探针**（owner: sub-B，大推理任务，增量落盘防输出上限）
- 载体=T0 原题逐字（`pfb/bench/rubric-v3/tasks/T0-local-27b/` 题面，不新增测量载体）
- 后验推导三层，每层一个 JSON 落 `pfb/bench/defgate/probe/`：
  - L1 性价比→分子(有效 decode 吞吐)/分母(TCO)，每节点带 definition（怎么测量/查哪表）
  - L2 分子→BW 因子（工艺/位宽/引脚/协议），definition=测量接口或公式
  - L3 终止判定：每个叶子的 definition 必须是测量协议（"用 X 工具查 Y 字段"级别），写出 measurement_protocol 字段
- 每层写完即落盘+commit（分 3 次，不攒最后一次性写）
- 跑 counter 于每层 JSON，三层计数落 `probe/layer-counts.json`

## 验收（批次 2）
- K4: annotated-tree.json 存在+节点≥10+label 四类分布非空（至少 valid_leaf 和 missing_def 各≥2）
- K5: precision-receipt.json 存在+missing_def recall=1.0+FN 两分类型标注
- K6: 三层 JSON 存在+每层 counter 计数非空+L3 终止节点 measurement_protocol 字段齐全
- commit hash 回报（pfb 仓，显式路径 add，禁 -A，禁 push）

## 降级
- sub 撞输出上限 → 分小节增量落盘（K6 已内置 3 次 commit）
- 标注分歧 → sub 标 `disputed: true`，Lead 抽 3 节点复核裁决
- arena 不可用（K7 环外）→ 本卡不含 K7，K7 待通道恢复另派

## 地基复核记录
- 引用：#66 三预测（②IDEA-INDEX 在档，L81）/ V2 探针（②文件在档，35 节点 Lead 已复现）/ 计数器能力边界（①本回合 Lead 重跑确认：3 判据无 tautology 检测）
- 存活缺口：标注判据本身未经环外校准（K5 只测计数器对标注的精度，标注自身的效度=待 K7 环外）——若标注错，K5 数字作废但计数器代码不废
