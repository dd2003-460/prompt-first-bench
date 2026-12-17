# T0 过夜链最终汇报（骨架，CHAIN COMPLETE 后填数）
# origin: ai (2026-12-17 round 36 预搭)
# 填数来源: python3 collect_chain_results.py + 各 verdict 文件
# 结构依据: chain-decision-framework.md §4（6 项目标达成表 + 诚实边界）

## 一句话结论（待填）
> [Q8 8-union 结果] + [(a′)/(a′+h) 单 run 天花板结果] → [general 声明的最终强度]

## 1. Q8 跨域同规模盲测（"general" 的头号证据）【已出数】
- Q8 8-run union: **29/42 = 0.6905**（JE=0；gold = bench/personal/gold/q8/tree.md，
  判分前修复了 wait_final.sh 漏传 --gold 的 bug——否则会用 T0 56 节点 gold 判手机域节点）
- 对照曲线：单 run 0.500 → 3-run 0.667 → 8-run 0.6905（+5 run 只 +0.024，边际递减）
- **判定（预注册三档，不临时改）：<0.7 档 → ensemble 增益有域特化嫌疑，
  T0 0.9643 的 general 声明必须降级**（离 0.7 仅差 0.0095，但预注册阈值优先）
- miss 归因（13 节点）：N-2.* 簇 8/13（耐用年限/长期持有成本子域）+ N-1.x 5/13 ——
  手机域域特化盲区，8 次多样采样仍够不到
- 机制解读：ensemble 增益跨域**部分成立**（0.50→0.69 有增益）但幅度远小于 T0
  （0.64→0.9643）。T0 0.9643 真实无泄漏，但**不可外推为"任意域都能 0.9+"**
- lost 3 定性：8-union vs 3-union 的 N-2/N-2.3.3/N-2.4.1 翻转来自分块判分 chunk 组成
  变化（565/4块 vs 1525/11块）的非确定性判方差，非真覆盖回归（解读，非证明）

## 2. 单状态机能力（命题 B：修改状态机能否把单 run 抬过 0.65）
- **(a′) r1 臂 8-union: 51/56 = 0.9107**（baseline 0.9643）
  - gained=['N-2']（★ 结构性修改命中了最难节点 N-2 复合系数——机制验证成功）
  - lost=['N-1.1.2','N-1.1.2.3','N-1.1.2.4','N-1.2.1']（全是 cluster A 资本寿命家族）
  - N-2 hit=Y / 止损=N（框架止损线=N-2 miss 且 lost≥2；此处 N-2 hit 未触发）
  - **net=-3**（54→51）：N-2 命中但 4 个 cluster A 回归——与 mech patch(d) 的
    cluster A 回归模式同构（结构性修改耗散 cluster A 分解深度）
- **(a′+h) r2 臂 8-union: [__/56]**（ar2 运行中），D_crit=N-1.1.2.2.3 hit [Y/N]
- **per-run Pass@1 分布（fresh8 实测，同族 27b temp=0）**：
  0.7857/0.6964/0.6250/0.4107/0.6607/0.8214/0.7857/0.7500
  **mean=0.6920 std=0.1322 min=0.4107 max=0.8214**
  → 单 run 天花板实际 0.69±0.13（此前"0.63-0.65"是 deep/mech 单臂值，偏低）
- **8-run 命中频率**：stable(≥5/8)=37 节点；stochastic(1-4/8)=14；
  **blind(0/8 系统性盲区)=['N-1.1.2','N-1.1.2.2.3','N-1.1.2.3']（全 cluster A）**
  → (h) 的 D_crit=N-1.1.2.2.3 正是 0/8 盲区之一；ar2 命中它 = 首次结构性打穿系统性盲区
- 结论：[待 ar2 结果]

## 3. 目标达成状态表（用户 6 项停止条件）
| 条件 | 状态 | 证据 |
|---|---|---|
| 无泄漏 | ✅ | leak-audit.md（独立 subagent 四环节审计，文件:行号） |
| 标准原题 | ✅ | q-t0.txt（C9-plain 开放版，全程未改） |
| ≥0.9 | [名义 0.9643（8-run union）；单 run [__]] | pernode-fresh8-union.json |
| 非 hack | [见 general-vs-hack.md 三指控裁决 + 本轮新证据] | consensus800 0.8929 / Q8 盲测 |
| 双 LLM 确认 | ✅ | Gemini 3 轮 + ChatGPT 独立第二源（结论一致） |
| arena 确认 | ⏳ 待用户登录 | arena-review-t0 分支 7 文件证据包就绪 |

## 4. 诚实边界（强证据 / 先验 / 被止损否定）
- 强证据：[__]
- 先验（未完全坐实）：[__]
- 被止损否定：[__]（若 r1/r2 触发止损）

## 5. 遗留与后续
- arena 审查：用户登录 arena.ai 后挂载 dd2003-460/prompt-first-bench 的 arena-review-t0 分支派活（arena-handoff.md 一键步骤）
- 若单 run 天花板未破：诚实结论 = 0.9+ 需要 ensemble 预算（≥8 run），是机制结论不是 hack
- 若 (a′+h) 补上 D_crit + N-2：56/56 全命中 + 单 run 抬升 → 命题 B 部分达成
