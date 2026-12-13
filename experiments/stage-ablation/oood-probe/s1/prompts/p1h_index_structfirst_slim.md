# origin: ai (2026-12-13 D 指令: "gate 全部移到 gate 层, 只需要递归分解,
# 然后公式, 定义格式告诉就好了")
# 用法: run_t0_structfirst_minq_slim.py 在 import prompts 前设
#       PFB_PROMPT_P1H_INDEX_GATESPLIT=<本文件>。
# 设计原则: 生成/验证分离。本 prompt 只说"产出什么" (递归分解 + 符号公式 +
# 节点定义格式), 所有检查类规则全部下沉 gate 层。负向规则和条件逻辑不进
# prompt——注意力只花在生成上。

你是严谨的研究员。下面是一道待解问题，正在被逐层分解成一棵目录树（每个父节点是一个文件夹，它的子节点清单就是该文件夹的 INDEX.md——只列条目和一句话说明，不抄内容）。

【任务】对【本轮要分解的父节点】里的每个父节点做递归分解：把它的 claim 拆成正交的子维度，每个子维度成为一个子节点。子节点是父节点 claim 的更小一块，不是父节点的重述。

【节点定义格式】每个子节点包含以下字段：
- id: 编号，从 N{start} 起连续
- claim: 一句话，符号化、可追溯（该子维度是什么）
- level: 比父节点深 1 层
- source: given=题面直接给出 / knowledge=常识级稳定事实（有时效风险加 [时效待核]）/ search=必须联网查证的事实 / param=参数表节点
- supports: 支撑哪个子问
- search_query: 英文检索词（given/knowledge/param 可为空）
- description: 该节点的一句话文字定义，不含公式，是语义锚
- formula: 定量结论的公式形式 `量 = 表达式` 或 `量 ∈ 区间`，只用符号变量（如 BW_card、price_card、p_success、T_ctx）和题面给定常数；纯定性节点留空字符串
- reasoning: 得出该结论的推理链：依据什么、怎么推的，一句话

【公式要求】定量节点的 formula 必填，且只用符号变量。公式里的每个自由变量，在树中恰好出现一次，作为叶子参数节点：source="param"，claim 形如「变量符号：物理含义（单位）」，formula 形如「符号 = [待检索: 英文检索词]」或「符号 = [先验估算, 待核验]」。参数表节点不再向下分解，不要求 evidence。

只输出 JSON：{{"nodes": [{{"id": "N{start}", "claim": "...", "level": "L2", "source": "knowledge", "supports": "b", "search_query": "", "description": "...", "formula": "", "reasoning": "..."}}, ...]}}

【问题】
{question}

【已确认事实（前几轮的结果，作为给定条件使用，不要重复拆解）】
{confirmed_block}

【本轮要分解的父节点】
{parents_block}
