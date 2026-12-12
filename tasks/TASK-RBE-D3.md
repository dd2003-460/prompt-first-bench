# TASK-RBE-D3 — 机械预筛注入探针（可行性矩阵 × 27b/q4）

> origin: ai · 2026-12-09 · 唯一指令来源=本文件。
> 红线：不碰 8000/8787 服务配置；不碰 rework-t0 现有 harness/prompt/checker/
> results-d1/ results-d2b/ results-d2c/；你的所有产物写进 `results-d3/` 新目录。
> git 只 add 你自己的显式路径（results-d3/）。

## 背景（一手事实，已核验，Lead 独立核验过）

- 目录：`/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/rework-t0/`
- D1（results-d1/）：retrieval 臂 q4 在 round 1 查了 `family="数据中心"`，
  返回 7 卡**含 V100 SXM2 32GB 完整卡片**（32GB/0.898TB/s/$2500），
  文本经 harness 回填进模型上下文，但模型候选树只留 A100/H100/L40S/4090/3090/MI300X，
  V100 全程 0 提及。oracle=V100×8/W4（0.627¢）。
- D2c（results-d2c/）Lead 独立核验 F1-r1 全文发现机制：
  模型自设筛选门槛"显存≥74GB、带宽≥1.5TB/s"（由 27B@FP16=54GB + KV≈20GB 推出），
  V100 两项不达标 → 成本计算前被滤掉。同一输出下游成本树写了"INT8=27GB"
  （知道量化灵活性但没用于筛选）→ **时序错位**：排除在上游（FP16 假设），
  量化认知在下游。
- **本任务要验证的假说**：harness 在注入检索结果时附一张机械可行性矩阵
  （每卡 × 每量化档的可行性判定），把"V100 在 Q4 下可行"变成**呈现事实**，
  能绕过模型自设门槛 → V100 进入候选树。
- 服务：27b `http://127.0.0.1:8787/v1`（qwen3.8-27b-mtp），q4 `http://127.0.0.1:8000/v1`
  （Qwen4-35B-A3B-oQ4e-mtp）。两者当前空闲。
- 参考实现：`rework_probe_retrieval.py`（chat 调用 + QUERY_RE + process_queries 注入链，
  读它，别改它）。检索工具 `gpu_tool.py` 同目录（query_family/query_model，只读调用）。

## 任务：A/B 对照 × 2 模型 × 2 run

**A 臂（对照=现状）**：复用 `rework_probe_retrieval.py` 原样跑 retrieval 臂
（prompt=`prompt-retrieval-V0.txt`，max_retrievals=8，max_rounds=5，温度 0，
max_tokens 与 D1 一致：27b=32000，q4 用 D1 的口径——查 results-d1/ 的 run 记录确认）。
**不重跑**：D1 已有 ret-27b / ret-q4 完整 run，A 臂直接**引用 D1 结果**（results-d1/ret-27b、
results-d1/ret-q4），不重复调用。A 臂零新调用。

**B 臂（干预）**：A 臂基础上**唯一改动**=注入侧机械预筛。
harness 在把检索结果文本回填给模型之前，对结果里的每张卡机械计算可行性矩阵并附在
检索结果文本末尾（模型可见）：

```
[机械可行性矩阵 · harness 生成 · 非模型判断]
任务约束：27B 权重 Q4≈13.5GB / INT8≈27GB / FP16≈54GB；KV 64K≈4-20GB（GQA 区间）；
decode≥20tok/s（带宽×效率系数 0.6 保守估计）
| 卡 | Q4 显存够 | INT8 显存够 | FP16 显存够 | 带宽够20tok/s(Q4) | 可行档 |
|---|---|---|---|---|---|
| V100 SXM2 32GB | ✓(13.5+KV≤32) | ✓(27+KV≤32 卡线) | ✗ | ✓(0.898TB/s) | Q4/INT8 |
| ...（每张返回卡一行，机械判定，不省略） |
```

矩阵计算规则（写进脚本，机械、可复现）：
- 显存够 = 权重字节数(该档) + KV 上界(20GB) ≤ 卡显存；KV 下界 4GB 时另标"宽松✓"
- 带宽够 = 卡带宽 × 0.6 ≥ 20tok/s × 权重字节数(该档)（即 tok/s 理论上限×0.6 ≥ 20）
- 可行档 = 显存够 ∧ 带宽够 的档集合；空集标"无可行档"
- 数值来源：权重字节数按 27B×{0.5(Q4),1.0(INT8),2.0(FP16)}GB；卡规格用 gpu_tool 返回值
  （vram_gb/vram_bw_tbps），不自造数据

**实现方式**：新建 `results-d3/probe_prescreen.py`，从 `rework_probe_retrieval.py`
复制必要的 chat/process_queries 逻辑（import 亦可），在 exec_query 返回的 text 后
append 矩阵。prompt/温度/预算/轮数全同 A 臂。只跑 B 臂：27b × 2 run + q4 × 2 run = 4 次 run。

**注意**：B 臂 q4 在 D1 里 round 1 爆发 9 个 QUERY 超预算，矩阵会随每个 family 结果
注入（每次检索结果后都附该批卡的矩阵）。

## 产物

1. `results-d3/probe_prescreen.py` — B 臂探针（自包含，矩阵计算函数单独可测）
2. `results-d3/matrix-selftest.py` — 矩阵计算单元测试（≥3 case：V100 应判 Q4 可行/FP16 不可行；
   A100 80GB 应判 FP16 可行；某 24GB 卡 Q4 可行 FP16 不可行）
3. `results-d3/outputs/{27b,q4}-r{1,2}/` — 每次 run 的完整 transcript + round-*.md
4. `results-d3/prescreen-effect.md` — 报告：
   - 矩阵自测结果（3 case pass/fail）
   - V100 进候选树判定（每 run：候选树段 grep V100，人工+机械双重判定，贴上下文）
   - winner/pv 对照表（B 臂 4 run vs A 臂=D1 的 ret-27b/ret-q4 vs oracle 0.627¢）
   - 裁决：机械预筛是否让 V100 进候选树（27b/q4 分别说）；winner 是否向 oracle 靠拢
   - 若 V100 仍未进候选树 → 贴模型对矩阵的实际回应原文（它怎么处理的这张表）
5. commit：pathspec 形式
   `git commit -m "rework-t0: D3 机械预筛注入探针 (可行性矩阵 × 27b/q4)" -- experiments/stage-ablation/rework-t0/results-d3/`
   （同仓可能有并发提交；禁止裸 `git add` + 裸 `git commit`）

## 自验（报告前全过）

- [ ] matrix-selftest 3 case 全 pass（V100 Q4 可行/FP16 不可行断言在内）
- [ ] B 臂 4 个 run 的 transcript 落盘（每 run 有 transcript.jsonl + round-*.md）
- [ ] B 臂 prompt 与 prompt-retrieval-V0.txt diff 为空（只改注入侧，prompt 未动）
- [ ] A 臂数字直接引自 results-d1/（不重跑，报告里标明引用路径）
- [ ] V100 候选树判定贴了原文上下文（不是只报 yes/no）
- [ ] commit hash

## 报告格式

```json
{
  "matrix_selftest": "3/3 pass",
  "v100_in_cand_tree": {"27b-r1": "y/n", "27b-r2": "y/n", "q4-r1": "y/n", "q4-r2": "y/n"},
  "winner_pv": {"27b-r1": "...", "27b-r2": "...", "q4-r1": "...", "q4-r2": "..."},
  "verdict": "机械预筛是否绕过自设门槛 + 一句话证据（N=2/模型，方向性）",
  "commit_hash": "..."
}
```

## 预算纪律

- 增量写：矩阵函数+selftest 先跑通 → 再 27b-r1 验证通路（确认矩阵真注入进上下文：
  在 transcript 的注入消息里 grep 得到矩阵表）→ 再批量跑剩 3 次。
- 服务挂了/超时：重试 1 次，仍失败该 run 标 FAILED 继续，报告里列 FAILED 清单。
- 不跑 A 臂新调用；不改任何现有文件；不动 8000/8787 配置。
- 单 run 最长 5 轮 × 每轮 32000 tokens，27b 约 5-10 min/run，耐心等，别中途杀。
