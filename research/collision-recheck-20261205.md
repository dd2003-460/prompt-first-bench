# collision re-check 2026-12-05（投稿前滚动复查 · 部分兑现 limitations §8 TODO）

# origin: ai
**触发**：论文 §8 limitations 登记"collision check should be re-run before submission"（12-03 快照）；12-05 自主复查（arXiv API 免费通道，不依赖 ego-browser）。

**方法**：复用 12-03 五组 query 的 L2 核心组 + 补 2 组针对性 query（cost/quality/budget 组合、research agent+budget），arXiv export API sortBy=submittedDate desc，筛 ≥2026-12-03 的新论文。

**结果**：
| query 组 | ≥12-03 新论文 |
|---|---|
| L2-core: "compute budget" + "LLM agent" | 0（组内最新 = 2026-12-02 TURF，早于基线） |
| L2-cost-knob: cost+quality+LLM+budget | 0 |
| L2-research-agent: research agent+budget+LLM | 0 |
| L1-verbosity: LLM-as-a-judge+verbosity | 0 |

**Sanity check（防假阴性）**：L2-core 组 API 实返 8 条、最新 2026-12-02 → "0 篇新"是真阴性，非查询失败。

**结论**：自 12-03 基线以来 L2 novelty（budget=成本旋钮 in research agent + 截断因果 + 长度免疫测量）**无新增威胁**；12-03 的 collision 结论（🟡 combination gap, conf 0.6, Stackelberg 镜像命题已区分于 §7）维持有效。

**残余 blind spot（不变）**：arXiv 快照对 under-review 论文不可见；投稿前最后一刻仍需 rolling re-check + OpenReview 交叉（§8 已登记，未变）。
