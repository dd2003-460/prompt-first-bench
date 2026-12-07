# origin: ai
# idea2-resume 报告 — 结论 + 证据指针

1. **P1 成立：内容核心零漂移**——B 前 122 节点 claim/corrected_claim/level/parent_ids/source 全部 122/122 逐字一致（3/3 run）；漂移全部集中在 evidence（86-95/122 漂移，LLM 重核验非确定）、edge_type（19-24 节点 cartesian↔quotient 翻转）、status（6-18 节点）。指针：research/idea2-ab-paired-20261124.md §2（置信度：高，逐字段脚本比对）。
2. **P2 不成立（n=3）：B 平均节省 17.4%（+592.3s/3413s）但 paired t=1.121 ≪ 4.303，且 r1 为负**；另有节点规模混杂 + 串行顺序混杂，不能干净归因。指针：同上 §1（置信度：中，方向提示级）。
3. **L1 跨 rep：A-r1 FAIL 5/21（KV 1900× + 4 工作点违反自报下限），A-r2 PASS 13/13（B 类空过），B-r1 cov 0.222（MAGNET 伪影期数据）**——L1 的 B 类（空过）暴露措辞鲁棒性边界。指针：research/idea2-l1-crossrep-20261123.md（置信度：中，n=3 树）。

## 素材缺口
- 并行化/同负载条件下的 wall time 重测未做（P2 的混杂未消除）。
