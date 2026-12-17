# Arena 审查任务卡（T0 0.9643 结论）
# origin: ai

## 你的任务（只做这一件事）
你是独立第三方审查者。审查下方材料，回答 4 个问题，把答案写入 `experiments/stage-ablation/oood-probe/review-input/ARENA-VERDICT.md` 并 commit + push。

1. **泄漏审查**：fresh8 8-run union 协议（8 次 i.i.d. 状态机 run → 节点并集 → 逐 gold 节点 LLM 判分）是否存在隐藏泄漏？（题面/合并/判分任一环节引用 gold？）
2. **口径审查**："0.9643 达标"作为"无泄漏+标准原题下状态机递归分解达 gold 0.9"的证据，是否成立？什么口径下成立、什么口径下不成立？
3. **通用性审查**：军师提出的两条修改（(a′) 标量系数展开律、(h) 统计参数机制生成律，见 strategist-miss2-strategy.md）是否通用无泄漏？有没有更好的替代？
4. **反方**：找出会推翻"该结果 general 而非 hack"结论的最强攻击点。
5. **单 run 天花板**：跨臂盲区分析（cross-arm-blindspot.md）显示单 run 失血集中在 N-1.1 子树（7 全盲节点 6 个在此区），而 8-run union 覆盖了其中 5 个（低频随机 miss）。你认为"单 run 0.63-0.65 + 8-run union 0.9643"这个组合，作为"状态机递归分解能力"的证据，其说服力如何？ensemble 预算在这里是能力的一部分还是掩盖缺陷的手段？

## 材料
- `external-review-packet.md`：完整结论包 + 双 LLM（Gemini/ChatGPT）已有裁决 + 诚实边界
- `strategist-miss2-strategy.md`：军师对 2 个 miss 节点的诊断 + 修改策略
- `evidence-condensed.txt`：关键数字
- `leak-audit.md`：★ 独立无泄漏审计报告（四环节逐一带 文件:行号 证据，结论=无泄漏成立）
- `cross-arm-blindspot.md`：★ 跨臂单 run 盲区分析（5 臂 × 56 节点命中矩阵，单 run 天花板归因）
- `chain-decision-framework.md`：★ 预注册决策框架（Q8 同规模盲测三档判定 + 止损规则 + 红线，防临场偏袒）

## 纪律
- 每写完一节立刻 commit + push（GH_TOKEN 会过期，不要攒到最后）。
- 不确定就写"不确定+理由"，禁止空话填充。
- 你的判决可以是：支持/有条件支持/反对，各附理由。
