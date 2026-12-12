# Arena / Gemini 裸分解对照 gold（T0 题）

# origin: ai · 2026-12-13

## 实验设置
- 题目：T0 原题（q0-deploy-27b.txt），逐字粘贴，**不加任何额外提示词、不给候选硬件列表、不给权重精度**
- 通道：ego-lite 已登录会话（ego-browser）
- 两个被测：
  1. **LMArena agent mode**（匿名混合模型，Model 选择器显示 Coming soon，无法指定具体模型）— 6m9s，产出 194K 字符思考 + 最终中文报告 + cost_model_27b.py
  2. **Gemini 4 Hydrogen**（AI Studio，thinking=High，开了 Google Search grounding）— 1m52s，4726 token 中文报告
- 对照 gold：`pfb/bench/gold/tree.json`（56 节点，最深 5 层）

## gold 树结构（对照基准）
根 N-0 `c_pass = c_hour / (u × λ_raw × G_pass)`，五大分支：
- N-1 每小时持有成本（资本摊销+故障+电费，第七刀：残值/损坏/波动差）
- N-2 有效利用率 u（占空比×调度效率）
- N-3 原始产出速率 λ_raw（prefill 时间 + decode 时间，decode 下钻到 gather 读模式/M=1 瘦 GEMM/batch trade-off，最深 5 层）
- N-4 任务通过率 G_pass（stopped 叶）
- N-5 可行域（显存门槛/带宽下限/缓存命中/热节流）

## Gemini 4 Hydrogen 覆盖
**命中 gold 主干**：
- ✅ c_hour = 资本摊销 + 电费（N-1/N-1.1/N-1.2）
- ✅ prefill 计算量 + decode 带宽 bound（N-3.1/N-3.2 主干）
- ✅ 显存容量门槛（N-5.1）：32GB 生死线论证
- ✅ 缓存命中/前缀共享（N-5.3）：RadixAttention 57.6K 只存一份
- ✅ 通过率 p 作为成本放大器（N-4）：cost/p 公式
- ✅ 量化对通过率的杀伤（4-bit vs 8-bit 通过率差）
- ✅ 重试白嫖前缀缓存（策略 A/B）

**未达 gold 深度**（gold 5 层 vs Gemini 约 2-3 层）：
- ❌ N-1.1.2 价值衰减三机制（残值/损坏/波动差）— 只说"2 年折旧"，没拆
- ❌ N-3.2.6 KV gather stride 读模式 — 未触及
- ❌ N-3.2.8 M=1 瘦 GEMM 路由 — 未触及
- ❌ N-3.2.9 batch 放大 trade-off — 提到并发但没拆双向 trade-off
- ❌ N-5.2 带宽准入下限 BW_floor(quant) — 隐含在淘汰逻辑里但没显式建模
- ❌ N-5.4 热节流 — 未触及

**Gemini 独有（gold 没有的）**：
- 具体硬件型号枚举（Strix Halo/DGX Spark/Arc Pro B60/PRO 6000）+ 2026 市场价
- 量化-通过率敏感性判断规则（掉点≤2% 买 5090，必须 FP8 买双卡）
- 云租 200 条验证样本的前置建议

**结论**：Gemini 裸跑 ≈ gold 主干全覆盖（5 大分支都在），深度到 2-3 层，缺 4-5 层的过程级细节。且自带搜索让它有 gold 没有的市场价数据。

## LMArena agent 覆盖
**命中 gold 主干**（同上五项全中）+ **更深**：
- ✅ 显式建模了 batch/并发 trade-off（"加并发几乎不提吞吐，聚合吞吐≈带宽/单流 KV"）— 接近 N-3.2.9
- ✅ 单流带宽约束显式化（20 tok/s 需 710 GB/s/流）— 对应 N-5.2
- ✅ 两种 regime（满载吞吐 vs 低载延迟下限）— gold 的 N-2 占空比思想的自发推导
- ✅ 温度=0 重试陷阱（同错答案成本翻倍）— 比 gold 更细
- ✅ 前缀 token 级一致性（时间戳杀命中率）— 工程级细节
- ✅ 写了可重跑的 cost_model_27b.py（HW/KV 参数表）

**未达 gold**：
- ❌ 价值衰减三机制（残值/损坏/波动差）— 同样只说折旧
- ❌ KV gather 读模式 / M=1 瘦 GEMM — 未触及

**与 Gemini 分歧**（可交叉验证的点）：
- Gemini：单卡 5090 4-bit 场景最优（32GB 装下 15.5GB 权重+KV）
- Arena：单卡 5090 FP8 装不下（27.5+8+1.5=37>32），推荐 MI300X（$/GB/s 最低）
- 分歧根源：量化精度假设不同（4-bit vs FP8）→ 这正是 gold 的 N-4 通过率/量化耦合点

## 对路线质疑的回答（小模型+分解 vs 大模型 scaling）
1. **大模型裸跑已覆盖 gold 主干**：Gemini 一次推理（1m52s）拿到了 27b+状态机跑 2.5 小时、400 节点才覆盖的主干。在"主干覆盖"这个维度上，大模型单次 > 小模型+机械门禁多轮。
2. **大模型缺的恰是小模型系统的强项**：4-5 层过程级细节（gather 读/瘦 GEMM/价值衰减机制）两个大模型都没到，而这正是机械门禁+搜索循环能逼出来的。
3. **所以路线的正确定位**：不是"打败大模型"，而是"大模型给主干（快、广、带搜索），小模型+门禁给深度（可验证、可审计、逼出过程级细节）"。分层用，不是替代。
4. **最便宜的下一步**：把 Gemini 的 4726 token 答案喂给状态机当 L1 种子（而不是让 27b 从零分解），看 27b+门禁能否在 Gemini 主干上补出 4-5 层细节。如果能，"大模型主干+小模型深挖"混合路线成立。

## 产物
- `gemini-4-hydrogen-raw.txt` — Gemini 完整输出（8334 字符）
- `arena-agent-raw.txt` — Arena agent 完整输出（194242 字符，含思考过程）
- 本文件
