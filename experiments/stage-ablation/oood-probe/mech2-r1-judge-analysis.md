# origin: ai
# mech2-r1 judge 分析（RSI Phase 0 探针闭合 · 第 1 步：机械判分出分数）
# 判分口径声明（scoring-calib 规则）：
# - judge = qwen3.8-27b-mtp @8787, rubric-v6（含 12-02 追加定量锚条款）, temp=0, per-node 独立判
# - 三臂同日同 judge 版本同 gold（52 节点, gold_fingerprint 见各 pernode json）→ 臂间比较合法
# - 同族 judge（27b 判 27b 输出）→ 分数仅相对有效
# - 各臂单 rep → delta 未过显著性检验（k·σ 需 reps 标定 σ），本表是 RSI 的 R1 数据点，不是裁决

## 总分（coverage = hit/52）

| 臂 | 分数 | 备注 |
|---|---|---|
| deep-r1 | 35/52 = 0.6731 | 基线（deep prompt 臂） |
| mech-r1 | 35/52 = 0.6731 | 补丁 (d) 单条 |
| mech2-r1 | 37/52 = 0.7115 | 补丁 (d)+(e)+(f) |

**mech2 vs mech：net +2（+0.0384），6 修复 / 4 回归。单 rep，未过显著性检验。**

## 翻转明细（mech → mech2）

修复（+6）：N-1, N-1.1.2.2, N-1.1.2.3, N-2.2, N-3.1.5.2, N-3.2.9.3
回归（-4）：N-3, N-3.1.4.1, N-3.1.4.2, N-3.2.8.3
⚠️ 回归里 N-3.1.4.1 是**方向矛盾**（模型判 Decode memory-bound，gold 主张 compute-bound）——比 miss 严重，04.5 反方复核应重点看这条。

## Cell 级 miss 分布（= 第一份真实 IG 估计，按 top-2 子树聚合）

| Cell | Hit/Total | Miss | Miss 节点 |
|---|---|---|---|
| N-3.2 | 10/18 | 8 | N-3.2.5, N-3.2.6, N-3.2.6.1, N-3.2.6.2, N-3.2.7, N-3.2.8, N-3.2.8.1, N-3.2.8.3 |
| N-3.1 | 7/11 | 4 | N-3.1.4.1, N-3.1.4.2, N-3.1.5, N-3.1.6 |
| N-1.1 | 8/9 | 1 | N-1.1 |
| N-2.1 | 0/1 | 1 | N-2.1 |
| N-3(root) | 0/1 | 1 | λ_raw 独立因子 |
| 其余（N-1.2/N-2.2/N-5.x/根节点） | 全 hit | 0 | — |

**IG 排序（下一轮 propose 应去的 cell）**：N-3.2（8 miss，访问模式微观机制链：gather stride 读 / L2 失效 / GEMV 退化 / roofline 恒等式）> N-3.1（4 miss，其中含 1 个方向矛盾）> 其余。

## 对 mech2 补丁 (d)(e)(f) 的裁决（R1 数据）

- 目标簇（deep-r1 的 N-3.2.4~3.2.8.x 九节点簇）**部分命中**：N-3.2.4（η_bw 并发折损）修好了（hit N101），N-3.2.9.x 全 hit；
- **未修好**：gather 访问模式（3.2.6.x 三连 miss）、L2 命中率≈0 失效机制（3.2.7）、GEMM→GEMV 退化（3.2.8/3.2.8.1）——补丁 (d) 的"标称值强制展开"对 η_bw 有效，对访问模式粒度的机制链无效（机制链需要的是"访问模式→粒度失配→折损因子"的二级展开，不是一级展开）。
- 结论（供 merge-gate 输入）：delta=+0.0384 单 rep 不足以裁决合入；但 cell 级信号清晰——N-3.2 仍是最高 IG cell，且给出了补丁失效的具体原因（一级展开不够）。这正是 RSI 循环要的：delta 写回后验 + 失效归因进下一轮 propose。

## 产物
- pernode-v6-mech2-r1.json（52 判定全文 + reason）
- judge-mech2-r1.log（632.6s 跑完，0 判分错误）

## merge-gate 真实裁决（12-10 02:12 补跑，Phase 0 第 3 步）

输入经 pernode_to_mergegate.py 适配（52 节点按 gold_id 排序 idx%5==0 → holdout 11，regression 41；
两版本同 gold 同池 → 配对合法）。反方裁决 = PENDING 占位（04.5 未跑，门 e 按 FAIL 计，诚实状态）。

```
pass: false
gates: a=T  b=F  c=F  d=T  e=F
delta_mean=0.0488 (n=41 配对)  sigma=0.4976  k=1.0
worst_regression_drop=1.0 @ N-3 (root, λ_raw 独立因子)
```

解读：
- 门 b FAIL 是**结构性**的：二值 per-node 判定的配对差 σ≈0.5（每个 flip 贡献 ±1），delta 0.049 < 1σ。
  单 rep 下 k=1 的门 b 对二值 judge 几乎不可能过——这不是 mech2 的问题，是**判分粒度问题**：
  二值 52 节点的分辨率撑不起 delta>k·σ。→ Phase 1 的 k 标定必须基于多 rep，或判分改连续分
  （judge 输出 0-1 置信度加权），否则门 b 永远 FAIL，RSI 循环第一步就死锁。
- 门 c FAIL @ N-3：mech→mech2 的 4 个回归之一是 root 节点 N-3（λ_raw 独立因子），drop=1.0 字面退化。
- 门 e：04.5 反方未跑。
- **裁决 = NO-MERGE**。mech2 不合入。这与"单 rep 未过显著性"的分析一致，但现在有了机械裁决落盘。

## 门禁链诚实审计（D 12-10 质疑后补核）

D 问"门禁和验收真的达到了吗"——答案：没有。逐门核完的缺口：
1. ~~merge-gate 从未用真实数据跑过~~ → 已补（本次，FAIL 落盘）。此前只有 4/4 mock。
2. pernode JSON 与 merge-gate 输入格式不兼容（{verdicts} vs {section:{qid:score}}）→ 适配器已写。
3. 04.5 反方复核未跑（门 e 无输入）→ 待 DSH goal 或 arena。
4. 判官间 σ 缺：2:00 DSH goal 重跑了同数据 judge（pernode-v6-mech2-r1.run1.json 已存第一份）→ 第二份完成后即可算 judge 间翻转率。
5. qwen4 异族 judge 文件（pernode-qwen4-deep-r1.json）judge 字段写的是 qwen3.8-27b-mtp（脚本 bug：写死 MODEL 常量而非实际注入的 judge_model）→ 该文件的"异族"身份不可信，需重跑或改脚本。
6. 单 rep 无 k·σ 标定 → 门 b 结构性死锁（见上），Phase 1 前置条件不成立。

## 判官间噪声实测（12-10 02:12，决定性发现）

DSH goal 02:00 自行醒来后对同一数据（sm-t0-mech2-r1.json）重跑了 judge（temp=0，同 judge 版本，
同 gold 指纹 b9c06bade03afa12）。两份判分对比（pernode-v6-mech2-r1.run1.json vs run2）：

- run1 = 37/52 = 0.7115，run2 = 32/52 = 0.6154
- **逐节点一致 45/52，翻转 7 个（13.5%）**：N-1.1.2, N-3.1.2, N-3.1.5.1, N-3.2.4, N-3.2.5, N-3.2.8.2, N-3.2.9.1
- coverage 差 = 0.0962

**含义**：judge 噪声（0.096）> mech2 对 mech 的"提升"（0.0384）。三臂排名
（mech2 37 > deep 35 = mech 35）整体落在判官噪声带内，**R1 数据点不支持任何臂间优劣结论**。
temp=0 仍翻转 13.5% 说明噪声源不是采样温度，是 judge 推理路径的不确定性
（长上下文 per-node 独立判，reason 链稍有不同 → 边界节点翻转）。

**对 RSI 循环的直接影响**：
1. 门 b (delta>k·σ) 的死锁比"二值+单 rep"更严重——即使多 rep，judge 噪声 0.096 也会主导 σ，
   真实 prompt 效应 0.04 量级永远埋在里面。→ 判分连续化（0-1 置信度）从"倾向"升级为**前置条件**。
2. 三臂比较要升级为"同臂双判分"配对设计：先量 judge 噪声底，效应必须 > 噪声底才谈臂间比较。
3. 04.5 反方复核的优先级上升：它现在不只是门 e 的输入，是"judge 判得对不对"的环外校验
   （自指环：27b 跑实验 + 27b 判分，环外校验缺席中）。

## DSH goal 状态（12-10 02:29 解码 session 日志）
- 02:00 自行醒来（我 01:47 提交的 judge 文件被它删除重跑 = 它认为要自己判）
- 02:12 判分完成（32/52），02:06 起又启动了 **mech3-r1**（pid 87763，补丁 (e) 硬化版，
  预计 ~30min，02:29 日志 64KB 仍在写 = 活着）
- 它把 D 发的 "062524"（解锁密码）当心跳处理了，无害
- 悬置：DSH 重启（qwen4 路由+军师配置）仍等 D Cmd+Q
