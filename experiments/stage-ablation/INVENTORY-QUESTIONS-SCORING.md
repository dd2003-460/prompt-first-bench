# origin: ai · 2026-12-01 · 题目 × 判分逻辑 × gold 树 总清单

D 2026-12-01 指令："现在仓库里面所有题目和判分的脚本，逻辑，给我整理一下"。
配套：数据存放盘点见 `DATA-INVENTORY.md`；仪器登记见 `oood-probe/INSTRUMENTS.md`；派发前检查见 `PREFLIGHT.md`。

## 一、题目总表（现存 14 题，Q3 已删）

| 题 | 内容 | 域 | 状态 | 题面位置 |
|---|---|---|---|---|
| Q1 | H100 PCIe vs SXM LLM 推理吞吐差 | 硬件物理 | **可用（D 认定唯一可用原题）**，gold 已树化 2026-12-01 | `stage-ablation/questions/` + `decomp/experiments/autoresearch-r1/run/prompt-minimal.txt` |
| Q2 | 27B 模型部署选型 | 工程/成本 | 有 gold 树，状态机 run 在 | `stage-ablation/questions/` |
| Q4 | RAG vs 长上下文 | 架构 | 有 gold 树 | `stage-ablation/questions/` |
| Q5 | 统计范式 | 方法论 | 有 gold 树 | `stage-ablation/questions/` |
| ~~Q3~~ | ~~3090 推理框架选型~~ | — | **2026-12-01 物理删除**（题面软件域/gold 硬件域不匹配，git 历史留底） | 无 |
| Q6-Q10 | 网络/存储/评测/VLM 架构等 | OOD 域 | rubric-v3 正式矩阵 n=21 已结案 | `pfb/bench/questions/` + `stage-ablation/questions/` |
| Q10-Q15 | 气旋/铝陷阱/费米钢琴/厨房排程/串行链/零先验 QEC | 6 域 OOD 电池 | K4b 判决已落（格1 负资产，核 general） | `stage-ablation/questions/` |

## 二、判分逻辑（当前有效管线，2026-12-01 后）

```
PREFLIGHT 三轴检查（派发前，回执 preflight-*.md）
  → 跑：ablation_harness.py（裸臂/检索臂，纯文本 run）
        或 run_*_sm.py（状态机臂，结构化 nodes run）
  → 判：score_per_node_judge.py（per-node judge v2，当前有效仪器）
        每 gold 节点一次独立小调用，{hit, matched_node_id, reason} 落盘
        口径=分解覆盖（识别因子+刻画角色/机制/位置），不要求数值
        2026-12-01 新增：纯文本 run 兜底（harness 裸臂适配）
  → 汇总：aggregate-n5-hitrates-v2.py（n≥5 时扰动敏感性：
        h=5 STABLE_HIT / h=0 STABLE_MISS / 中间 FLIPPER）
```

**已废弃仪器**（INSTRUMENTS.md 有登记，不删只标废）：批量判分（score_gold_coverage*.py，temp=0 下同输入 4 判 4 果 8/9/13/16）、6 维评分器 score.py（11 月旧布局，judge 依赖性已实锤：同源 CONFIRMED / 异源 REFUTED）、batch judges 系列。

**已知效度缺口**（2026-12-01 登记）：纯文本兜底口径未经重复性验证（同输入双跑比对进行中）；结构化 vs 纯文本分数不可比，跨口径比较前需对照点。

## 三、gold 树总览

| gold | 位置 | 格式 | 状态 |
|---|---|---|---|
| T0（27B 部署成本） | `decomp/bench/gold/tree.md` | 35 节点树 + 黑盒 + SHARED | **参考格式**（所有新树的模板） |
| Q1（H100 PCIe vs SXM） | `decomp/bench/gold-gpu-h100-pcie-sxm/tree.md` | 20 节点树 + 5 黑盒 + F13 正交自检 6 对 PASS | **2026-12-01 树化升级**（原 gold-facts.md 事实表保留为锚点明细） |
| Q2 | `decomp/bench/gold-model-selection/tree.md` | N-x + 黑盒 | 在用 |
| Q4 | `decomp/bench/gold-rag-vs-longctx/tree.md` | N-x | 在用 |
| Q5 | `decomp/bench/gold-methodology/tree.md` | N-x | 在用 |
| Q6-Q10 | `pfb/bench/rubric-v3/ablation/gold-Q*.md` | 黑盒表 | 结案数据用 |

**gold 树格式标准（D 2026-12-01 定）**：树结构，每层分解尽量正交完备（充分条件=无共享底层物理量+可独立变化，F13 全树两两审计），拆不动的标黑盒纳入残余因素（带区间+测法）。禁平铺清单、禁事实表。

## 四、规则防线（Q3 事故后新增，2026-12-01）

| 防线 | 文件 | 拦什么 |
|---|---|---|
| 派发前三轴检查 | `PREFLIGHT.md` | 题面/gold/判官变量轴域不匹配（Q3 类） |
| 仪器登记 | `oood-probe/INSTRUMENTS.md` | 重复造轮子（目的→当前有效版本） |
| 正交性充分条件 | `~/.hermes/rules/proactivity.md` | 命名互斥≠正交（共享物理量/不可独立变化） |
| 题面效度 | 自问清单（proactivity.md） | 题面细节抄自 gold = 泄漏，整组作废 |
