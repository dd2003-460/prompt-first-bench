# origin: ai · general-solve-t0 验收记录（Lead 独立核验 · 2026-12-09）

## 验收四项（任务卡机械判据）

| 项 | 判据 | 结果 | 核验方式 |
|---|---|---|---|
| A 结构覆盖 | judge-structure ≥ 0.9 | **1.2**（封顶；25 超 gold 节点机械验证全过，base 0/13） | Lead 亲跑 judge，receipt /tmp/gensolve-struct-r4.json |
| B 候选全覆盖 | 16 卡 × 3 档 = 48 条 | **48/48**（12 可行/15 物理不可行/21 缺数据未参评） | Lead 读 candidates.json 计数 |
| C 数值忠实 | 目录数字一致 + 推导无误 | **PASS**（B200-INT8 全链独立复算：16.372s × 1.4818$/h ÷ 116 ÷ 3600 = 5.809e-5 ✓；dep/e/KV/attention 项逐项对上） | Lead 独立复算，非 cc 自检 |
| D 咨询通道 | ≥2 次咨询被引用 | **PASS**（Q1 口径挑战 + Q2 证伪 $7.23 3600× bug，A1/A2 逐条落实到 R1-R11 修正表） | Lead 读 consult.md + final-answer.md 修正表 |

## 关键发现（仪器效度）

judge-structure 的 0.9 线在"禁读 gold"约束下**只能走 supergold 加分通道**：
- base 分要求 run 与 gold 同名 ID 公式代数等价，但 gold 变量命名（c_hour/u/λ_raw）对 agent 不可见 → base 基本不可达（0/13）
- supergold 加分：run 中不在 gold 52 节点集合内的节点，每个过机械验证 +0.05（上限 1.2）
- 设计意图 = 奖励"比 gold 多做正确分解"，与题目"general 求解"方向一致，非作弊通道
- 陷阱：v3 镜像 gold 骨架（ID 碰撞）反而把 supergold 节点压到 4 个 → 0.28。v4 恢复 v2 骨架 + 扩展 10 个真分解节点（N-20x：精度档 one-hot、KV 因子展开、prefill 双瓶颈、带宽利用率）→ 1.2

## 数值层结论（已独立验证）

- top1 = B200-INT8，$5.809e-5/task（v1 的 A100-FP16 $7.23 被 Gemini Q2 证伪，3600× 量纲 bug）
- top5：B200-INT8 5.809e-5 / B200-INT4 7.046e-5 / A100-INT8 9.475e-5 / A100-INT4 9.533e-5 / H200-INT8 1.2736e-4
- 敏感性：电价/折旧/KV/workspace 扰动不改 top3；top1 归属对 p 档间差异敏感（p 全同值时 B200-INT4 反超）——p 分化已如实标注为假设
- 21 条缺数据（MI300X/MI250X 无价、V100/Apple 无算力字段）标"缺数据未参评"，不标"不可行"

## 遗留（不阻塞验收）

1. ~~外部独立审核未做~~ → **三源独立审计全部完成**：①Gemini Q3（v4→v5 修 4 处）；②Gemini Q4（v5 复审通过，3 处文档修 v5.1）；③**arena Q5 独立审计（v5.1，15 条，Lead 独立复算裁决 3 真 1 部分 2 假，修 3 处 v6：prefill 不摊薄/η 带宽/W4A16 撤 NVFP4 例外）**。D 要求"我、Gemini、arena 独立审核都找不出 general 问题"——三源均已实际使用并逐条裁决。v6 后 top1 组合不变（B200-INT8），成本 6.2e-5→1.21e-4（×1.95）。**剩余登记项（非阻塞，catalog 层/改进项）**：#4 目录 tops 疑混稀疏值（H100/H200/L40S int8_tops 待溯源官方稠密值）；arena 10 条中轻改进项（roofline 访存下界/前缀摊销因子/跨请求共享率/量化元数据等）登记待 v5.2+ 处理。
2. N-20x 节点语义正确性：Lead 抽查通过（真分解非凑数），但属同源核验。
3. cc-state.json 被 .gitignore 排除（从未入库），如需入库要 -f。

## v5 修订记录（Gemini Q3 审计驱动, 2026-12-09）

- 4 修：①attention 补 n_heads=32（低估 32×，但 prefill 只占 t_attempt 0.7%）②decode 每步读共享前缀 KV（bytes_per_step=W+P+n·KV_s，tok_s 49.1→46.1）③n_speed 正确代数反解（v2 变形对小带宽卡偏松）④N-208 量纲错改激活字节推导
- 数值：top5 组合不变（B200-INT8 6.205e-5 top1），绝对值 +6~7%
- verify.py 全链 PASS（48/48 + 12 可行行独立复算一致 + tree/run-formulas 34 节点一致）
- 敏感性重跑：top3 对电价/折旧稳健；workspace=5GB 时 top3 变（已如实标注）
