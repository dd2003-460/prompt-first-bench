# report · think-mechanism-paper
# origin: ai · 2026-12-08 补写（结论摘自 design.md 任务表 + pilot/results.md，未新增实验）

## 进度（截至 2026-11-26，design.md 任务表状态）
| 任务 | 状态 | 证据 |
|---|---|---|
| T1 起草 LaTeX | DONE | paper.tex 476 行 / 8pp / 0 err，Lead 独立复验（重编译/红线词 0/7-7 全限定） |
| T2 引用核验 | DONE | 6 条实查全有 URL；抓到 1 条记忆伪造风险（Everitt 1811.07861 实为硬件仿真论文）已换 |
| T3 arena review | DONE | 回执核验 3 项全过；判决=需修改后投（conf 0.7） |
| T4b 最小 pilot | DONE（本文件补录） | 结果见下 |
| T4a 文本修订 | 待派发（design.md 状态） | — |
| T5 时间戳锁 | 等 D"投" | — |

## T4b pilot 结果（pilot/results.md，2026-11-26，27b @8787，n=1/cell，temp 0.7）
- 5 prompt × 2 条件（A=helpful baseline / B=T1-T5 模板注入），0/1 机械 rubric：
  **A 3/5 vs B 5/5**——注入后 T1(cost_model+premises+special_case)、P5(ground_truth_gap) 两类
  从 0 翻 1；标志词"最便宜的探针"B 臂 1 次 vs A 0 次。
- 置信度：⚠️ n=1/cell，单次采样，无重复；B−A 方向与 idea 预言一致但统计效力为零。
  这是"worked example + 最小 pilot"（arena 修改项③）的交付物，不是有效性证明。

## arena 判决要点（data/arena-review-report-raw-20261126.md，经回执核验）
top-3 修改：①Def1 加非平凡性约束 + 全文 ≈id ②derivations 降级 ③worked example+最小 pilot；
另 Q3c 两处越界表述、Q1 必引 Chaitin 2006、Q5b LLM 套壳观感风险。
③ 已由 T4b 交付；①②④⑤⑥ 待 T4a 落地。

## 缺口
素材缺口：T4a 修订稿与 T5 时间戳锁无落盘产物（design.md 标"待派发/等 D"），
论文是否最终投递无记录。
