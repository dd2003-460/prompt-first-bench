# 任务：M5 改写进 gold —— 受控测量天花板抬升 vs 压缩惩罚偏置

## 你要做什么
把 gold-rewrite.md 的 ① 档 numeric 锚改写落到测量规则里，**同时测两个变体**，量化"天花板抬升"和"压缩惩罚偏置"的取舍，落盘 JSON + 一段结论。不要拍脑袋选变体——两个都跑，让数字说话。

## 背景（为什么这么测，务必读懂再动手）
- 当前 v3 经验天花板 419/440 = 95.2%，卡在 21 条 numeric-absent inconclusive，分布在 3 节点：N-3.2.8.2×6 / N-3.2.8.3×5 / N-5.2×10。
- M5 的 ① 档只改写其中 **N-3.2.8.2**（加 numeric 锚 [2, 76]）。N-3.2.8.3 / N-5.2 不在 M5 清单里，它们的 15 条 inconclusive 不受 M5 影响。
- 关键机制：verdict() 里，一个特征是否 decisive 由 `decisive_absence[name]` 决定（**默认 True=decisive**）。
  - 新锚标 **decisive**（默认）：输出缺该数值 → 判 miss。把 inconclusive 转成可判的 miss → 天花板可能涨（上限 6/440=1.4%）。
  - 新锚标 **non-decisive**（decisive_absence[name]=False）：输出缺该数值 → 仍 inconclusive → 天花板不动。
- **压缩惩罚偏置**：decisive 变体会惩罚"说了机制（memory-bound）但没报数字（2/76）"的压缩型回答——判成 miss。这与另一条线（understanding-d OOS v0）发现的"rubric 奖励显式枚举、与 D 压缩签名冲突"是同一个测量伪影。所以 decisive 变体的天花板涨幅里有多少是"真信号"、多少是"惩罚压缩"，必须分开看清。

## 复用（不要重写逻辑，照抄/扩展）
- **测量函数**：`verify_v3.py` 里的 `measure(use_expanded, use_gate)` + `verdict()` + `feat_present()` + `_deser()`（同目录）。它已能确定性复算 v3 基线（419/227/6/92）。你要做的是**扩展它支持新的规则字典 + decisive 开关**，不是重写谓词。
- **当前规则字典**：`v3_rules.json`（同目录），含 D(v2 基础) / D3(v3 扩展) / EXPANSIONS。schema：每个节点 = {features:[[kind,name,rule]...], combinator, semantic_residual, decisive_absence:{name:bool}}。
- **M5 改写内容**：`gold-rewrite.md`（同目录）① 档 4 节点（N-3.2.5/N-3.2.6.2/N-3.2.7/N-3.2.8.2）的 numeric 锚定义。本任务**只需落 N-3.2.8.2 的 [2,76]**（因为只有它在那 21 条里）；其余 ① 档节点可选落但不影响那 21 条，落不落都行，落了要在输出里注明。
- **runs + judges 数据**：`verify_v3.py` 顶部已从 `{BASE}/sm-t0-*-r?.json` 和 `sm-t0-*-pernode-v5.json` 载入（BASE=/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe）。直接复用，别重新捞。

## 具体步骤
1. 读 `v3_rules.json` 里 N-3.2.8.2 的现有 features + decisive_absence，搞清楚它现在为什么是 inconclusive（哪个特征 non-decisive 且缺席）。
2. 构造两个变体规则字典（基于 D3）：
   - **var_decisive**：给 N-3.2.8.2 加 numeric 特征 name="arith_anchors" values=[2,76]，decisive_absence 不设（=默认 decisive）。
   - **var_nondecisive**：同上，但 decisive_absence["arith_anchors"]=False。
3. 用扩展的 measure() 跑两个变体 + v3 基线，各得到 covered/hit/miss/partial/inconc/disagree。
4. **关键拆解**（decisive 变体相对基线，N-3.2.8.2 那 6 条从 inconc 变成了什么）：逐条列出这 6 个 (run, 新判定)，并标出其中"输出含 memory-bound 等机制字面但缺 2/76 数值"的有几条——这些就是被压缩惩罚偏置误伤的候选。
5. 落盘 + 汇报。

## 输出
`m5-landed-measure.json`（同目录）：
```json
{
  "baseline_v3": {"covered":419,"hit":227,"miss":186,"partial":6,"inconc":21,"disagree":92,"ceiling_pct":95.2},
  "var_decisive":  {"covered":...,"hit":...,"miss":...,"partial":...,"inconc":...,"disagree":...,"ceiling_pct":...},
  "var_nondecisive":{"covered":...,...},
  "n3282_flip_detail": [{"run":"...","was":"inconclusive","now":"miss","has_mech_literal":true,"has_numeric_anchor":false}, ...],
  "compression_bias_candidates": <int>,
  "ceiling_delta_decisive_pp": <float>,
  "one_line_verdict": "..."
}
```
+ 终端打印同内容摘要。

## 硬约束
- 只写本目录（modules/A-eval-infra/mechanical-judgment/）的 `m5-landed-measure.json` 和一个测量脚本（如 `m5_land_measure.py`）；**不碰** v3_rules.json / verify_v3.py / gold tree.md 本体（变体字典在内存里构造，不改原文件）。
- 确定性，零 LLM，无网络（纯本地读 json + 正则）。
- 不 git commit（Lead 验收后统一 commit）。
- 若 N-3.2.8.2 加锚后两个变体天花板都纹丝不动，那也是有效结果——如实报"天花板不动，M5 对该节点无机械收益"，别硬凑涨幅。
