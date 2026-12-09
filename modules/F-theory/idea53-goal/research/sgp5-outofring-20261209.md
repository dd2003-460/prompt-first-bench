# SGP-5 环外校验报告（Gemini 4 Hydrogen 红队）

- 日期：2026-12-09
- 环外源：Google AI Studio → Gemini 4 Hydrogen（已登录 yinxianggao1@gmail.com，ego-browser 走登录态，非本地 27b 同族）
- 原始回答落盘：~/.hermes/cache/scratch/sgp5-gemini4-full-20261209.txt
- 质询 prompt：~/.hermes/cache/scratch/sgp5-outofring-question.txt

## 结论（先说人话）

**我上一轮"混杂排除了、delta +0.1389 归因路由内容"的结论太强了，环外红队打穿了它。**
混杂确实排除了（filler 同长度不涨分），但 delta 的 **80% 来自模型学会给"精确度类别标签"打对分（route_score），只有 20% 来自数值算对（num_score）**。而 ROUTER 臂恰好把这套自定义标签体系的映射规则 + 闭式公式直接塞进了 prompt。所以现在的证据支持的是"**路由规则让模型更会贴对 exactness 标签**"，**不支持**"路由规则提升了模型的数值可靠性"。后者是循环论证（规则定义了被测的评分口径）。

## 独立核验（Lead 不轻信 Gemini，自己重算）

Gemini 用两行代数反推 num_score（2·mean_total − route_frac），我没喂它 route/num 分解，只喂了 route 正确率。我从 judge JSON 独立重算三臂 route/num：

| 臂 | route_sum(/18) | num_sum(/18) | mean_total |
|----|----|----|----|
| BLIND  | 12.00 | 7.50 | 0.5417 |
| FILLER | 12.00 | 6.50 | 0.5139 |
| ROUTER | 16.00 | 8.50 | 0.6806 |

Δ(ROUTER−BLIND)：route +4/18，num +1/18。
Δtotal = 0.5·(4/18) + 0.5·(1/18) = 0.1111 + 0.0278 = **0.1389** ✓
→ route 占 **80%**，num 占 **20%**。与 Gemini 表完全一致（它独立推出 num 7.5/6.5/8.5，我也独立复算吻合）。

Δ(FILLER−BLIND)：route 0，num −1/18 → −0.0278 全是 num 掉（7.5→6.5），route 持平。

## Gemini 五点红队（摘要，全文见 raw）

1. **FILLER 不是有效对照**：同字符数 ≠ 同 token 数/同 reasoning 长度/同显著性；通用数值建议是"主动扰动"非惰性安慰剂（它让 num 掉了 1 维）。真正缺的是 TAXONOMY-ONLY 和 FORMULAS-ONLY 两个中间对照臂——否则无法把增益归因到"路由"而非"给标签定义/给公式"。
2. **统计不可防御**：真实 n=6（不是 18，同函数的 E[f]/E[logf]/CDF 强耦合=伪重复）；temp=0 单种子无采样方差；net +1 维在任何配对检验下 p>0.5 不可区分噪声。最便宜修法：扩到 30–50 道 held-out 题 + 题目聚类 CI + 至少第二个模型家族。
3. **judge 0.5/0.5 加权偏向 ROUTER**：自定义 taxonomy 被 ROUTER 直接喂了映射规则，BLIND/FILLER 只能猜边界；给 50% 分奖励"贴对标签"把 +0.0556 的数值微增放大成 +0.1389 的头条。还有未披露的部分给分档位（7.5/6.5/8.5 半整数）+ 机械 parser 对格式差异可能造假数值增益。
4. **自指环**：同一团队/同族模型写了规则、定了 taxonomy、生成了 ground truth、写了 parser——三重循环陷阱（rule-to-test 过拟合 / taxonomy 循环 / 共享数值 bug）。破环需：符号独立验证所有闭式（SymPy）+ 独立高精度 MC 数值验证（SE<1e-9）+ 外部/盲测 held-out 集（含规则外分布）+ 盲法人工审计 judge 输出算 Cohen's κ。"换个 LLM 审"基本是橡皮图章。
5. **最大威胁**：构念混淆被指标加权掩盖——证明了模型能复读 prompt 给的标签，没证明它数值上更可靠（num 仍有 9.5/18 维错，52.8% 错误率，只比 BLIND 好 1 维）。**当前证据过不了同行评审（Reject）**。

## 对主线的裁决影响

- **降级 claim**："路由规则提升数值可靠性" → 暂不可用。可用的是弱版："路由规则提升 exactness 标签分类准确率（12/18→16/18），但该增益 80% 计入 route 分，数值准确性仅 +1 维。"
- **下一步 top-1（若继续此 idea）**：不是再加臂，而是 ① 把 route/num 拆成两个主终点分别报 ② 扩 held-out 题到 30+（含规则外分布）③ 加 TAXONOMY-ONLY 对照臂 ④ 符号+独立MC 验证 ground truth。这四件任一缺失，delta 都不 publishable。
- **自指环未破**：本 SGP-5 是"换 LLM 审"，按 Gemini 自己说法只是橡皮图章级别；真正的环外校验（独立数值验证 + 外部题集 + 人工盲审）尚未做。
