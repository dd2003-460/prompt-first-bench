# origin: ai
# idea53 LLM judge 纯噪声底预注册（2026-12-01，Lead 验收设计）

## 为什么做这个（服务于哪个验收项）

D 原问："机械 judge 确认没问题吗，和人工以及 llm 一致吗，可以加速吗。"
- "和 llm 一致"的分母 = **LLM judge 自己稳不稳**。judge 每次都抖 0.2，
  那"机械分 vs judge 一致"无从谈起。
- 现有 8 对 r1/r2 是**两次不同模型输出**各自判一次（混合方差，Δ 0.000–0.208），
  分不开 judge 的纯贡献。**纯 judge 噪声底 = 0 数据**（没有任何输出被判过两次）。
- 本探针补这个洞。直接服务阶段状态机子项③"judge 整合"的验收前置。

## 方法（机械层执行，worker 跑）

对现有 16 个 `*goldcov*.json` 引用的模型输出，**同一输出再判一次**（judge=qwen3.8-27b-mtp，
与被评模型同族），得到每个输出的 (原判, 复判) 对。

- 输入：`oood-probe/*-r?.json`（模型输出本体）+ 对应 gold 树
- **调用签名已确认（2026-12-01 Lead 一手核过脚本）**：
  `python3 score_gold_coverage.py --run <模型输出.json> --gold <gold树.md> --qid <q2|q3> --out noisefloor/<run>-rejudge.json`
  （自定义模式用 `--qid-label` + 显式 `--to-gold-n`，按原 goldcov 文件的口径传）
  脚本**无缓存**，重判直接生效；`--out` 指定新路径不覆盖原 goldcov。零改造。
- 产出：`oood-probe/noisefloor/<run>-rejudge.json`（结构与 goldcov 一致）

## 指标（每个输出算，16 个取中位数）

| 指标 | 定义 |
|---|---|
| node Jaccard | 两次判定的 covered gold_id 集合 Jaccard = \|A∩B\|/\|A∪B\| |
| coverage Δ | 两次 coverage 之差的绝对值 |
| landmark flip | 4 个布尔 landmark 中翻转个数（0–4） |

## 判据（预注册，先定死，看到数字不改）

- **judge 稳定**：median Jaccard ≥ 0.90 且 median coverage Δ ≤ 0.05 且 median landmark flip ≤ 1
  → 现有 coverage 数字（0.84 等）可信；"一致性"前提成立，G4 树级路线虽塌但
  硬件级机制 + 稳定 judge 的组合仍有加速空间（边界 case 才送 judge）。
- **judge 不稳定**：median Jaccard < 0.80 或 median coverage Δ > 0.10
  → judge 自身是噪声源，子项③"judge 整合"要先解决 judge 稳定性（judge 已是
  temp=0，温度无调节空间；出路 = 收紧 judge prompt 的判分边界 / 多 judge 投票/
  换 judge 族），机械替代的讨论推迟。
- **中间带**：按实测数字判，Lead 决策，不预设。
- **解读注记（temp=0 的含义）**：judge 调用是 temperature=0（max_tokens=8000，
  timeout 600s 带重试）。所以本探针测的不是采样噪声，而是**解码 + prompt 边界
  的残余抖动**。若 temp=0 下 Jaccard 仍 <0.90，说明不稳定是系统性的
  （judge prompt 的判分边界模糊），调温度修不了，出路在 prompt 边界收紧
  或多 judge 投票；若 temp=0 下稳定（≥0.90），则 judge 可直接用于边界路由。

## 成本

13 min 串行（16 输出 × 双判，judge 单次 median 21s）。占共享 27b 推理，
**排在 worker 跨域验证子步之后**（避免推理争抢）。

## 与 G4 / 子项③ 的关系

- 本探针**不**验证"机械分替代 judge"（树级机械分=深度计数器，该路线已塌，
  见 idea53-tree-score-validity-20261201.md）。
- 本探针量化的是**被替代对象（LLM judge）自身的可靠性**，独立于 G4。
- 结果决定子项③"judge 整合"走哪条路：judge 稳→整合边界路由；judge 不稳→先稳 judge。

## 结果与判决（2026-12-01 执行完毕，Lead 直跑 — worker 幻影锁，确定性批处理降级 Lead）

**执行**：`noisefloor-run.py` 串行重判 16 输出，13 完成 / 3 因 ClashX 代理层
挂起被 kill 跳过（r5c-r1 及后续 2 个；8787 直连健康 0.016s，卡点在代理非 vLLM）。
产出：`oood-probe/noisefloor/*-rejudge.json` + `noisefloor/summary.json`。

**中位数（n=13）**：J=0.8519 / dC=0.054 / flip=0
**判决：中间带**（稳定线 J≥0.90 未达；不稳定线 J<0.80 ∨ dC>0.10 未触发）。
**稳健性**：3 个缺失样本取极端值，median J ∈ [0.841, 0.864]、median dC ∈
[0.034, 0.081]——判决不翻转，无需补判。

**分布特征（比中位数更有信息）**：双峰。6/13 行 J∈[0.90,0.96] 且 dC≤0.027
（几乎零抖动）；7/13 行 J∈[0.60,0.88] 且 dC 最大 0.24。不是均匀抖动，是
**部分输出落在 judge 判分边界模糊区**。flip 全低（median 0，最大 2/4）说明
landmark 层比 node 层稳——landmark 是粗粒度布尔，node 级 covered 集合
才是抖的地方。

**Lead 决策（预注册授权中间带按实测判）**：
1. judge **不能**直接用于边界路由（稳定线未达，"一致性"前提不成立）。
2. 但也不是"judge 整体不可用"：稳定臂（6/13）说明 judge prompt 对明确
   输出是可靠的；模糊臂集中在 node 级细粒度判定。
3. 子项③"judge 整合"路线修正：不是"先整体稳 judge 再整合"，而是
   **landmark 层可直接用（flip 稳），node/coverage 层走多 judge 投票或
   收紧 prompt 判分边界**——两层的噪声结构不同，分开处理。
4. 同族 judge 注记不变：judge 与被评模型同族（qwen3.8-27b），本结果
   置信度封顶"中"，环外校验（异族 judge 复判稳定臂+模糊臂各 2 个）
   列为下一步最便宜探针。

## 出处

- 一手测量 2026-12-01 Lead 会话：16 goldcov 结构、8 对 r1/r2 混合方差
  （Δ 0.000–0.208）、judge=qwen3.8-27b-mtp、judge_wall_sec median 21s、
  同输出多次判定=0。conf HIGH。
- 执行回执 2026-12-01：`oood-probe/noisefloor/summary.json`（n=13 逐行
  J/dC/flip + 中位数 + 判据原文）。
