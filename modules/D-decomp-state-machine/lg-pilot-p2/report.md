# origin: ai
# lg-pilot-p2 单元 · report（补写 2026-12-08，抽自 receipts/ 各回执头部）

## 结论
1. **02 搜索子图上图为图**（graph02.py 189 行，plan→search→verify→gate 带环）：
   真 rg 扫 fixtures、确定性 verify、gate 全 covered→PASS / pending→回 plan（MAX_REWORKS=6 + 零进展 2 轮强停）/
   external 缺口→interrupt。→ `receipts/p6a-graph02-20261203.md`（conf 0.85）
2. **唯象因子分支**：搜索穷尽（zpc≥2）不再硬停，pending local 缺口标 `phenomenological` 走 PASS；
   02-E 确定性 3 轮轨迹与任务书预期逐行一致，全量 15 场景 600s 回归全 PASS。
   → `receipts/p6a2-phenom-20261203.md`（5 条验收全过，conf 0.85）
3. **gap_retrieve 幽灵功能激活**：01-F PASS（trace 含 `gap_retrieve:did=['gl']`、hits 非零、1 轮收敛），
   01-A/B/C/D 回归全 PASS；改动仅 2 处（worker 补三字段 + run.py 加场景）。
   → `receipts/p9a-gap-retrieve-20261203.md`（conf 0.85）
4. **coverage 机械层落地**：goal 维度词必须被因素覆盖或显式 OOS；graph01_helpers 160→192 行
   （≤200 约束内）；接口冻结（build_graph 签名未动）。
   → `receipts/p10-coverage-check-20261203.md`（conf 0.8）
5. **⚠️ 并发写事故（P9b 重构期间）**：另一 actor（疑似 d-room worker）在 sub 写文件后又改了
   graph01_helpers/nodes，塞入 4 列缺口格式 + info-interrupt 特性（不在 git HEAD、不在任务书范围）。
   → `receipts/p9-refactor-20261203.md` §5（一手 mtime+md5 证据；本单元代码状态以 git 为准，conf 0.9 事故属实）

## 数据
本单元原位：`graph01*.py`/`graph02.py`/`graph03.py`、`run.py`/`worker.py`、`fixtures/`、`receipts/`、
`journal-*.jsonl`（轨迹）、`result-*.json`、`ckpt*.sqlite`。

## 素材缺口
- 03 行动分解（graph03）场景结果：receipts/ 内未见 graph03 专项回执，跑通与否无落盘证据，未编。
