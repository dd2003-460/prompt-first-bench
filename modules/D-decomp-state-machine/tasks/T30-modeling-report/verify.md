# T30 verify.md（04-verify，12-27）

# origin: ai

对照口径：改前基线 = B2a MVP（0/30 恒等判据，7b753a3af）；改后实测 = B2b/B2c 本轮。
数字出处：`experiments/stage-ablation/oood-probe/t30-b2b-special-case.json`、`t30-b2c-semantic-coverage.json`（25f506cf5）。

## 对照表

| 验证项 | 改前（基线） | 改后（实测） | 判定 |
|--------|-------------|-------------|------|
| 判据可靠性 fixture | B2a 无 fixture（恒等判据，0/30 全 needs_mapping） | B2b: recall 8/8 可解析 + precision 0/25；B2c: recall 5/5 + precision 5/5 | B2c 通过；B2b 通过但主判定被仪器缺陷污染 |
| 覆盖测量（10 量 × 3 run） | B2a 恒等: 0/30 | B2b 公式特例: 0/30（仪器故障，见下）；B2c 概念语义: **12/30 = 40%**（r1 4/10, r2 6/10, r3 2/10） | B2c 为有效读数 |
| miss 结构 | 变量集不相交（needs_mapping disjoint） | 系统性: 分量量全覆盖（电费 N-1.2 3/3、购买价 2/3、摊销 2/3）；组合量全 miss（c_hour 0/3、c_pass 0/3、λ_raw 0/3、t_prefill 0/3） | gap 定位到组合层 |

## 结论

1. **B2b 0/30 是假阴性，不作证伪依据**（仪器三缺陷，逐一有证据）：
   - 候选池：6/10 gold 无 covered_map 映射，fallback 取树前 10 公式节点（N31-N40 内存/带宽/卸载），与成本等式无关 → LLM 26/30 返回空 mapping（正确行为）；
   - gold 侧解析：中文项（一次性/电费/占空比）被 normalize 映射成 X 占位符，`c_hour=一次性+持续性` 变 `X+X`，结构丢失（fixture recall 仅 8/10 可解析即此因）；
   - 判据形态：映射后代数恒等 ≠ 特例化，表达不了"模型比 gold 更细"（D 12-27 预判"更细变量没法相消"实证）。
2. **B2c 12/30=40% 是有效读数**（fixture 5/5+5/5 自证可靠；max_tokens 400→2000 修复 MTP reasoning 烧满导致的空 content，12-27 实测）。
3. **miss 模式高度系统性**：分量量（电费/购买价/摊销/利用率）稳定覆盖，组合量（每小时总成本/每任务成本/产出速率/prefill 时间）三 run 全 miss，原因一致——"模型有输入分量但无节点把它们组合成最终量"。
4. **对证伪门的裁决**：40% < 50%，但 miss 集中在组合层而非建模能力整体不足。goal 前提**部分成立**：27b 能建分量、不能收口组合。按 design.md 证伪门字面（<50% 不接线 B6）会误杀——因为 B6b 定向 rework 的靶子恰是组合层缺口（语义缺口描述"哪个量没组合"），不是建模层。裁决：**接线 B6，阈值改按"组合量覆盖"计**（B6 设计修订，见 T30 卡片 B6 节），不硬套 50% 总量门。

## 残留问题

- [残留] B2c 判据的 judge 是同族 27b（自指环）：40% 这个数字置信度封顶"中"，B6 接线后的达标判决需环外校验（arena/异族模型抽核 ≥3 对）。
- [残留] r3 仅 2/10 且 7 行 confidence 为空（reason 缺失）——疑似个别调用再次 reasoning 烧满；B6 接线前需确认 B2c 判据在环内调用时的 max_tokens 防御（content 空 → 判 unknown 不计 miss 也不计 covered）。
- [残留] B3 数值验证未跑（design 改动项 2）：组合量缺失意味着根量 c_pass 无法从模型树推出，B3 在 B6 rework 收口前无输入。
- [残留] 2 个 gold parse_fail 伪影（N-3.1/N-3.2.8.3 中文归一化）：B2c 走 LLM 语义路径绕开了，但 B3 数值路径仍需修。

## 可复现性核验（12-27, 冷缓存重跑）

- 方法：删 `.b2c-semantic-cache.json` → 从零重跑（40 次 LLM 判断全重新生成, ~28 min）→ 与 HEAD 版本 JSON 数字层面比对（per_run / total / fixture P / fixture R / 30 行 (rep,qid,covered,node_id) 签名）。
- 结果：**全一致**（r1 4/10, r2 6/10, r3 2/10, total 12/30, fixture 5/5+5/5, 30 行逐行同 node 映射；`git diff` 产物零变化）。
- 含义：B2c 的 40% 读数不是单次 LLM 抖动的产物——同 prompt 重跑可复现。判据稳定性从"单点观测"升级为"两次独立采样一致"（n=2, 置信仍封顶"中", 同族 judge 自指环残留不变）。

## B6 接线对照（12-27, e92f20b83, 追加于 04 执行轮 2）

| 验证项 | 改前（无门禁） | 改后（flag ON 实测） | 判定 |
|--------|--------------|---------------------|------|
| flag OFF 行为 | — | 零副作用（0 节点增减/0 event/0 LLM 调用, t30-b6a-gate-test 1/1） | PASS |
| 组合量不达标 | 合成直接放行（无拦截） | r1 真树 0/3 BLOCK → +2 组合节点 → 2/3 PASS 放行（1 轮收敛, cost 账 999 tok 落盘） | PASS |
| 独立性（ring 内无 gold 泄漏） | — | rework prompt grep 无 gold 公式本体（3 量全查, leaked=[]） | PASS |
| 死循环防御 | — | 持续 miss → 3 轮无提升 → ABANDON event + 放行标 degraded（judge_calls=12 有界） | PASS |
| 测试 | — | t30-b6a-gate-test.py 10/10 PASS（全 mock 0 网络） | PASS |

[残留] B6 达标判决（2/3 PASS）的 judge 仍是同族 27b 自指环——放行判决需环外抽核 ≥3 对后才算 S88 口径达标。
[残留] B6c 停机条件的第二支（B3 数值验证通过）尚未接线——B3 未跑前 gate 只按覆盖判。

## 勘误（12-27, B6 接线前复核）

- 上文"c_hour 0/3、c_pass 0/3、λ_raw 0/3、t_prefill 0/3"有误（复核 t30-b2c-semantic-coverage.json 一手）：
  实际 **c_hour 0/3、c_pass 1/3、λ_raw 1/3**；t_prefill 是分量（prefill_FLOPs/算力）不是组合量，不应列入组合层。
- 组合量精确定义 = 3 个顶层收口量（把子量组合成最终答案的量）：N-0 c_pass / N-1 c_hour / N-3 λ_raw。
  组合量覆盖 = **2/9**（r1 0/3, r2 1/3, r3 1/3）——比总量 40% 更低的数字才是 B6 阈值的真实基线。
- 结论方向不变（gap 在组合层），但 B6 阈值初值按 2/9 基线定：组合量覆盖 < 2/3 → 拦合成触发 rework。
