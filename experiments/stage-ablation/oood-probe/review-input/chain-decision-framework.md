# 全自动链完成后的决策框架（预注册，防临场偏袒）
# origin: ai (2026-12-17 round 23)
# 用途: CHAIN COMPLETE 通知到达时，lead 照此执行判定与汇报，不临场发明标准。

## 输入（链完成后应存在的文件）
| 文件 | 含义 |
|---|---|
| pernode-q8-8union.json | Q8 跨域 8-run union 判分（同规模盲测，56 节点） |
| pernode-aprime-8union.json + aprime-arm-verdict.txt | r1 臂 (a′) 8-run union |
| pernode-ar2-8union.json + ar2-arm-verdict.txt | r2 臂 (a′)+(h) 8-run union |
| pass1-distribution.txt | fresh8 单 run Pass@1 分布 + 每 gold 节点命中频率 |
| smoke-aprime-check.txt | (a′) smoke 门禁结果 |
| monitor-final.log | 链全程日志（含三组最终分数行） |

## 判定规则（预注册）
### 1. Q8 跨域同规模盲测（Gemini 条件② / ChatGPT 缺证据②）
- Q8 8-union ≥ 0.9 → **ensemble 机制域无关坐实**（T0 0.9643 + Q8 ≥0.9 双域同规模）。
- 0.7 ≤ Q8 < 0.9 → 机制部分域无关，报告差距节点归因（哪些 gold 节点是域特化盲区）。
- Q8 < 0.7 → **ensemble 增益域特化嫌疑**，0.9643 的 general 声明降级，必须如实汇报。
- 对照基线：Q8 单 run r1 判分（pernode-q8-holdout-r1.json）= 单 run 天花板参照。

### 2. r1 臂 (a′) 单变量（N-2 复合系数）
- N-2 hit + lost=0 → (a′) 净正收益，采纳。
- N-2 hit + lost 1-2 → 净收益边际，报告 gained/lost 明细后人工裁决。
- 止损线触发（N-2 miss 且 lost≥2）→ **回滚 (a′)**（overlay 还原 .bak-pre-aprime-real），r2 臂结果单独评估 (h)。
- 节点数膨胀检查：sm-t0-aprime-8union.json n_nodes vs fresh8 的 2726，膨胀 >30% 需在汇报中标注稀释风险。

### 3. r2 臂 (a′)+(h) 组合（D_crit 真盲区）
- D_crit(N-1.1.2.2.3) hit → (h) 有效，56/56 全命中达成（若同时 N-2 hit）。
- (h) 净贡献 = r2 命中集 − r1 命中集（单变量归因）。
- 止损线触发 → 回滚 (h)，保留 r1 结果。

### 4. 最终目标判定（用户停止条件：无泄漏 + 标准原题 + ≥0.9 + 非 hack + 双 LLM 确认）
- **已达成（维持）**：无泄漏（leak-audit.md 四环节证据）+ 标准原题（q0-deploy-27b.txt 逐字节）+ 0.9643（fresh8 union）+ 双 LLM（Gemini/ChatGPT 裁决一致）。
- **强化证据（本轮链产出）**：Q8 同规模盲测（条件②）+ Pass@1 分布（条件③口径）+ 单 run 天花板提升尝试（r1/r2）。
- **未决**：arena 确认（用户登录阻塞）+ 收敛 Precision/F1 完整曲线（Gemini 条件④，pass1-distribution.txt 部分覆盖）。
- 若 r1/r2 任一臂把单 run 天花板从 ~0.64 提到 ≥0.75 → "general" 声明大幅强化（单树也能高覆盖，不依赖 ensemble）。
- 若全部臂止损 → 诚实结论：单 run 天花板 0.63-0.65 是 27b 模型能力边界，0.9+ 需要 ensemble 预算（≥8 run），这是机制结论不是 hack。

## 汇报模板（CHAIN COMPLETE 后给用户）
1. 三组最终分数（T0 / Q8 / 单 run 分布）一行表。
2. r1/r2 臂 gained/lost 明细 + 止损判定结果。
3. 目标达成状态表（6 项：无泄漏/标准原题/≥0.9/非hack/双LLM/arena）。
4. 诚实边界声明：哪些是强证据、哪些是先验、哪些被止损否定。
5. arena 登录指引（arena-handoff.md）。

## 红线
- 止损线触发必须执行回滚，不许"再试一次"拖延（军师预注册，防 Goodhart）。
- Q8 < 0.7 时禁止把 0.9643 表述为"域无关"，只许表述为"T0 域 8-run union"。
- 任何判分文件 JUDGE_ERROR > 5% → 该组分数标"判分质量存疑"，不计入达成判定。
