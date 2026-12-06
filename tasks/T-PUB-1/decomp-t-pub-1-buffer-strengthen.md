# T-PUB-1 Buffer 强化 — 00-decomp
# origin: ai · goal: t-pub-1-buffer-strengthen · 2026-12-06 · r4(S4 红队回灌)

> r2 修正(D 质疑"decomp 做好了吗"后重验根基):
> ① S1 域分布框错 — 现有 10 题 = GPU 系统 7 + 数学 1 + 物理 1(main tex 第 61 行, ①类)。
> ② S2 本地异族路径不存在 — 本机 8787/8888 均 qwen3.8-27b-mtp(Qwen 一族)(①类 curl 实测)。S2 改 battle 通道。
> ③ S1→S2 有数据依赖, 非正交, 改串行。
>
> r4 修正(S4 红队 2 源结果回灌, 2026-12-06):
> ① 最致命攻击=构念效度: 论文把"与机械参考一致"当"正确", 机械 oracle 只在 spec 完整+正确时才 exact。S6 从"防御性补充"升为"不堵就 reject"主战场。
> ② 新增 S7 统计防御: per-task 聚类 CI + cluster-bootstrap + Cohen's kappa (比扩题更省的防御, Perplexity 建议)。
> ③ S1a 选题改优先复用现成 benchmark 题(MATH/GSM-Symbolic 带官方 gold), 比全自造更省且更防"单一 benchmark 家族"攻击。
> ④ novelty 不够(2 源一致): 需锐化 positioning(输出格式可靠性+anti-guess bound+机制归因是 delta), 主动引用 Zheng 2023 说清区别。
> ⑤ ChatGPT 引用的 Zheng 2023/Judging the Judges 2025/Survey 2026 三篇文献 [待核验], 进 S5 核验。

## 分解树

```
t-pub-1-buffer-strengthen (ICML 1/14 前, 39 天 buffer)
├─ 执行层
│  ├── S1: 扩题 10→≥13 道 (串行第一步)
│  │   现状(①类): GPU 系统 7 / 数学 1 / 物理 1, 47 checkpoints, n=10
│  │   攻击面: n 小(统计功效) + 70% 硬件集中(外推性)
│  │   ├── S1a: 选题形状设计(新增 ≥3 道: 数学/物理/统计各 1, 硬件占比降至 ≤54%)
│  │   ├── S1b: 每题 gold 推导链(数值不凑整, 抗 memorization)
│  │   ├── S1c: gold 核验(Lead 独立核 + arena 交叉; 降级=Lead 独立核×2)
│  │   └── S1d: 判分字段补全(calc/bool/spec 驱动, formula_judge 冒烟)
│  ├── S2: 异家族 judge 配对 (串行第二步, 依赖 S1 新题)
│  │   载体(①类已定): lmarena battle 通道(本地无第二模型家族, 已排除)
│  │   ├── S2a: 盲打材料准备(exact core checkpoints 打包, 去身份化)
│  │   ├── S2b: battle 复算(≥2 轮×2 模型=≥4 家族样本, 投票揭晓模型名, 一致率落盘)
│  │   └── S2c: 自指环声明更新(limitations 加"环外校验已做"句)
│  └── S3: 表述修正(独立, 可并行)
│      └── S3a: "600+ papers"→"1,000+"(1 行, 待 D 拍板, 不阻塞)
└─ 调研层 (复杂调研, D 12-06 指令加入)
   ├── S4: 审稿人红队 (ROI: 高/中 — 直接决定 reject 风险, 多 LLM 交叉)
   │   ├── S4a: 多 LLM 红队(≥2 家族网页 LLM 盲审: 最弱 claim / 最可能 reject 理由 / 与现有
   │   │        literature 的 delta 是否够 novelty; ego-browser 通道, 矛盾落盘)
   │   ├── S4b: 攻击面清单(汇总各 LLM 攻击点, 按杀伤力排序, 去重)
   │   └── S4c: 防御设计(对 top-3 攻击点: 补实验/补论证/主动降级 claim, 回灌 S1-S3 任务)
   ├── S5: 题集设计方法论对标 (ROI: 高/低 — S1 的前置调研, 先对标再扩题)
   │   ├── S5a: 现有 agent-eval/formal 题集设计方法调研(SWE-bench/MATH/GSM-Symbolic/
   │   │        LiveCodeBench: 题域分布策略/anti-memorization 设计/gold 构造流程)
   │   │        [本地先查: pfb/experiments/stage-ablation/competitor-survey.md 是否已覆盖]
   │   └── S5b: 方法论提炼→扩题设计规范(我们的 13 题设计要能说出"借鉴了什么/为什么这样选域")
   └── S6: claim 边界压力测试 (ROI: 高/中 — r4 升级: 红队最致命攻击=构念效度, 不堵就 reject)
       ├── S6a: 定义崩溃条件调研("exact reference" 在什么条件下不 exact: tolerance 选取/
       │        浮点精度/多解/单位歧义; 文献+构造反例)
       ├── S6b: 反例构造(≥3 个"看似 formalizable 实则 mechanical judge 失准"的案例,
       │        验证我们 10 题是否踩边界)
       └── S6c: 边界声明(论文里把 core 的适用边界写成可检验的判据 + "机械 oracle exact 的条件"显式声明)
   └── S7: 统计防御 (ROI: 高/低 — r4 新增, 比扩题更省, Perplexity 建议)
       ├── S7a: per-task 聚类分析(报 per-task 一致率/方差/leave-one-task-out)
       ├── S7b: cluster-bootstrap / mixed-effects CI(随机截距 task/checkpoint/prompt)
       └── S7c: Cohen's kappa / chance-corrected agreement(不只裸一致率)
```

依赖: S5→S1(先对标方法论再扩题); S1→S2 串行; S4 独立(用现有稿, 最先做, 结果回灌 S1-S3, **已完成 r4**); S6 独立(用现有 10 题, **最高优先**); S7 独立(用现有数据, 与 S1 并行); S3 独立。
正交性: S4(claim 攻防) / S5(题集设计方法) / S6(概念边界) / S7(统计口径) 四块调研主题互斥; S1-S3 执行层与调研层靠"回灌"衔接而非数据依赖。
完备性: 审稿人攻击面 = novelty(S4) + 统计功效/外推性(S1+S7) + 自指环(S2) + 概念边界/构念效度(S6) + 措辞(S3), 全覆盖。

## 缺口清单

| # | 子项 | 缺什么 | 来源 | 阻塞? |
|---|------|--------|------|-------|
| 1 | ~~S2 本地异族~~ | 已消解(①类): 本地仅 Qwen 27b 一族, S2 走 battle | curl 实测 12-06 | 否 |
| 2 | S2b | battle 登录态 + ego-browser 通道 | [待核验] 派发时探 | 是(S2 前提, 降级=D 半手动) |
| 3 | S1a | 新增 3 题具体选题 | S5b 产出(方法论) + Lead 定 | 否 |
| 4 | S3a | D 是否同意 600+→1,000+ | [待 D 决定] | 否(1 行) |
| 5 | S1c | arena 交叉核验通道 | [待核验] 派发时探 | 否(降级=Lead 核×2) |
| 6 | S4a | 红队用哪 ≥2 个 LLM 家族(ego-browser 已登录站点可用性) | [待核验] 派发时探 | 否(≥2 家可达即可) |
| 7 | S5a | competitor-survey.md 是否已覆盖 SWE-bench/MATH 等题集设计方法 | [待核验] 本地先查 | 否(未覆盖则外查) |
| 8 | S6a | "exact reference" 边界条件的文献基础 | 外查(arXiv: tolerance/numerical judging 相关工作) | 否(构造反例为主, 文献为辅) |

## ROI 排序 (r4 更新, S4 红队回灌后)

| 子项 | 期望价值 | 成本 | ROI | 处置 |
|------|---------|------|-----|------|
| S6 边界压测 | **高**(红队最致命攻击=构念效度, 不堵就 reject) | 中(2 轮) | **高** | **最高优先, 最先做** |
| S4 红队 | 高 | 中 | 高 | **已完成(2 源, 结果回灌 r4)** |
| S7 统计防御 | 高(比扩题更省, 堵统计独立性攻击) | 低(1 轮, 用现有数据) | 高 | 与 S1 并行 |
| S5 方法论对标 | 高(S1 的地基) + 核验红队引用文献 | 低-中(1 轮) | 高 | S1 前置 |
| S1 扩题 | 高(堵统计功效+外推性) | 高(3-4 轮) | 高 | 关键路径, 优先复用现成 benchmark 题 |
| S2 异族 judge | 高(破自指环) | 中(2-3 轮 battle) | 中高 | S1 后 |
| S3 表述 | 低 | 极低(1 行) | 低 | 顺手做 |

## 执行顺序 (r4)

S6a-c(边界压测, 2 轮, **最高优先**) ∥ S7a-c(统计防御, 1 轮) ∥ S5a-b(方法论对标+文献核验, 1 轮)
→ S1a-d(扩题, 3-4 轮, 吃 S5 产出, 优先复用现成 benchmark 题) → S2a-c(battle 复算, 2-3 轮) → S3a(顺手)
总估: 12-15 轮, 3 周内完成, 1/14 前 1 周 buffer。
关键路径: S6→S1→S2; S4 已完成; 调研层(S6/S7/S5)可并行, 用 subagent/ego-browser 分发不占 Lead 关键路径。
