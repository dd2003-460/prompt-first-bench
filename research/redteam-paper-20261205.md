# 论文环外红队核验（out-of-loop red team）— 2026-12-05

## 目的
论文收口的最后一项环外校验：让异族模型（非本地 27b 同族）对抗性攻击论文的因果主张，
找同族自指环抓不到的盲点。按红线 1 走 ≥2 异族 LLM 交叉。

## 通道
ego-browser 已登录态（Gemini ✅ / ChatGPT ✅ / DeepSeek ✅，12-05 15:40 探明）。
此前"ego-browser 损坏 + 登录态丢失 + 唯一 D 依赖=扫码"三连判断是误判：
agent 侧没坏（正确恢复路径是 claimTaskSpace 现有空间，不是建新空间），登录态从未丢。

## 攻击面（red-team prompt 核心）
对论文因果链的 5 个攻击点：
(a) truncation control 是否真 isolate 了 "length artifact" 机制
(b) 跨族 judge "零截断效应" (12/42→12/42) 是否统计上成立
(c) per-node 重测是否等价于"无质量提升"
(d) n=3 + MDE 0.13 下"cost knob not quality knob"是否过度声称
(e) "budget=300 操作点"的 2.0-3.4× 坍缩比是否有精度支撑

## 双源判定（一致）

| 项 | ChatGPT | Gemini | 共识缺陷 |
|----|---------|--------|----------|
| (a) truncation isolate length artifact | BROKEN | BROKEN | 截断混淆长度/信息量/内容位置三变量；"截断的300节点"≠"原生50节点" |
| (b) 跨族零效应 | BROKEN | BROKEN | 12/42 分辨率 0.024/步，n=3 配对检验几乎零功效；且跨族 judge 在 49k 上是 OOD 崩溃态 vs 6.6k 是 in-distribution，比较无效 |
| (c) per-node = 无质量提升 | WEAK | WEAK | Q_total ≠ ΣQ_node：per-node 只测局部质量，测不到跨节点整合/涌现质量；50 节点近零=地板效应 |
| (d) n=3 下 cost-knob 声称 | WEAK | BROKEN | MDE 0.13 对 0.05-0.12 的真效应全盲；absence of evidence ≠ evidence of absence |
| (e) budget=300 推荐 | BROKEN | BROKEN | 噪声有限差分之比 → Cauchy 型分布方差近无穷；SE≈0.06-0.07 > 观测增量 0.064 |

## Gemini 独有发现（ChatGPT 没抓到）
**论文自己的数字反驳纯 length-artifact 假设**：若 judge 线性奖励长度，
砍掉 86.6% 文本应使 coverage 崩向 0；但 71% 的分数（0.476/0.667）存活在前 13.4% 文本里，
剩余 42,735 字符只买了 +0.191 coverage —— 数据实际显示**语义内容的严重递减收益**，
不是纯粹的幻觉长度偏置。这把"length artifact"机制解释也削弱了。

## 双源一致的底线（strongest defensible claim）
> 在单任务、固定 27B 模型、4×V100 的评估中，50→300 节点提升了同族 full-report judge
> 的测量 coverage，但该趋势对截断敏感、且未被跨族 judge（在其上下文限制内）或独立
> per-node 评估复现。这些分歧表明测量程序依赖性强，无法将 full-report coverage 上升
> 无歧义归因于底层研究质量改善。n=3 功效不足，既不能建立也不能排除实质质量改善。
> 结果支持：节点预算可靠地增加产出量（volume），其对独立验证的研究质量的影响未解决。

**两源共同判决：Major revision**
- 保留：测量效度发现（评估预算受控研究 agent 时，表观质量 scaling 依赖
  输出长度 × 信息选择 × judge 架构的交互）——这是合法的 systems-evaluation 贡献
- 删除/降级：标题级因果论断 "compute budget is a cost knob, not a quality knob"
  （未被实验识别）
- 撤回：budget=300 操作点推荐（边际质量曲线及其不确定性均未建立）

## 对论文的具体修改建议（待 D 裁定是否采纳）
1. **标题**：从因果论断降级为测量发现，例如
   "Budget Scaling in Research Agents Is a Measurement Problem:
   Length, Selection, and Judge Architecture Interact to Produce Apparent Quality Trends"
   （方向示意，措辞待 D 定）
2. **Abstract**：conclusion 段改为"measurement-procedure dependence + volume 可靠 +
   quality 未解决"，删 "cost knob, not quality knob" 的断言式表述
3. **§4 (exp2)**：补 Gemini 发现的自我反驳——0.476/0.667 的存活率与纯 length artifact
   不一致，承认机制解释（length artifact）本身也只部分成立，更准确的表述是
   "measurement sensitivity to report structure"
4. **§6 (analysis)**：budget=300 推荐降级为 descriptive observation，
   加"operating-point 选择需要显式目标函数 + 功效足够的边际曲线"
5. **§8 (limitations)**：已声明 power 问题（好），需补：truncation control 的混淆变量
   声明 + 跨族 judge OOD 比较无效声明
6. **新增控制（未来工作/或补实验）**：
   - 等效性检验（equivalence test）替代"未能拒绝差异=无差异"
   - 信息量恒定 × 长度变化的控制（paraphrase/padding）真 isolate 长度偏置
   - graph-level 评分（跨节点关系/依赖/整合）作为第三评估条件
   - 300 以上预算层 + replicate-level bootstrap + Fieller's method 比值 CI

## 置信度
双源一致（ChatGPT + Gemini，独立作答无互见）→ 对"因果论断过度"的判定 conf 高。
Gemini 的自我反驳发现（0.476/0.667）是基于论文自身数字的算术，可独立复核。
