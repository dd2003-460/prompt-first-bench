# TASK-RBE-D2b — 27b ICL 工具教学失败归因（小型探针实验）

> origin: ai · 2026-12-09 · 唯一指令来源=本文件。
> 红线：不碰 8000/8787 服务配置；不碰 rework-t0 现有 harness/prompt/checker/results-d1/
> （另一 sub 正在动那里）；你的所有产物写进 `results-d2b/` 新目录。
> git 只 add 你自己的显式路径（results-d2b/ + 本任务卡引用的探针脚本）。

## 背景（一手事实，已核验）

- 目录：`/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/rework-t0/`
- D1 三臂实验（results-d1/）发现：retrieval 臂给模型 `<<QUERY family="X">>` /
  `<<QUERY model="X">>` 文本协议 + ICL 示例（见 `prompt-retrieval-V0.txt`），
  **qwen4 会用**（round 1 爆发 9 次），**27b 全程 0 次触发**（transcript 0 条
  retrieval_calls，4 轮都没发过 QUERY）。
- 问题：27b 的 0 触发是哪个原因？
  (a) 能力墙（27b 学不会这个协议） (b) ICL 剂量不够（示例太少/太埋）
  (c) 位置效应（协议说明在长 prompt 中间被淹没）
- 服务：27b 在 `http://127.0.0.1:8787/v1`（qwen3.8-27b-mtp），q4 在
  `http://127.0.0.1:8000/v1`（Qwen4-35B-A3B-oQ4e-mtp）。两个服务当前空闲。
  调用方式参考 `rework_probe_retrieval.py` 里的 chat completion 调用（读它，别改它）。

## 任务：2×2×2 微型因子探针（单轮，不跑多轮循环）

每个条件 = 一次 chat completion（max_tokens 2000 足够，单轮），机械判定
"回复里是否出现 ≥1 个合法 `<<QUERY ...>>`"（复用 `rework_probe_retrieval.py`
里的 QUERY_RE 正则，import 或复制都行）。

**玩具题**（自拟，但要逼出检索需求）：给一个简化版 T0——"预算 $10K 买 GPU 跑
27B 推理，要求 64K 上下文，从 {V100, A100, 4090, MI300X} 里选，价格我不告诉你，
你得查"。题里显式说"价格未知，必须用 QUERY 工具查"。

**条件矩阵**（6 个 run，2 模型 × 3 变体）：
| 条件 | 模型 | 变体 |
|---|---|---|
| C1 | 27b | 协议说明在 prompt 头部 + 1 个 ICL 示例（模仿 prompt-retrieval-V0.txt 的结构，缩到 1/3 长度） |
| C2 | 27b | 协议说明在 prompt 尾部（紧贴问题）+ 1 个 ICL 示例 |
| C3 | 27b | 协议在尾部 + 3 个 ICL 示例（不同 family/model 各一） |
| C4 | q4 | 同 C1（对照组：预期会触发） |
| C5 | q4 | 同 C2 |
| C6 | q4 | 同 C3 |

每个条件跑 **2 次**（温度 0.7，看稳定性），共 12 次调用，预计 <10 分钟。

## 产物

1. `results-d2b/probe_icl.py` — 探针脚本（自包含，读两个服务的 /v1/chat/completions）
2. `results-d2b/outputs/{C1..C6}-r{1,2}.json` — 每次调用的完整请求+响应
3. `results-d2b/icl-attribution.md` — 归因报告：
   - 触发率表（条件 × 2 次 → 0/1/2 触发）
   - 归因裁决：(a)/(b)/(c) 哪个成立，证据是什么
   - 若 27b 在任何变体下仍 0/4 → 能力墙证据，写明
   - 若某变体显著提升 27b 触发 → 剂量/位置效应，写明哪个
4. commit：用 pathspec 形式
   `git commit -m "rework-t0: D2b ICL 触发归因探针 (2x2x2)" -- experiments/stage-ablation/rework-t0/results-d2b/`
   （同仓另有 sub 在并发提交，pathspec commit 只提交指定路径；禁止裸 `git add` + 裸 `git commit`）。

## 自验（报告前全过）

- [ ] 12 次调用全部有 outputs json 落盘（ls 计数=12）
- [ ] 触发判定是机械的（QUERY_RE 命中数），不是人眼看的
- [ ] 归因裁决与触发率表一致（表里 0/4 就不能写"27b 会触发"）
- [ ] commit hash

## 报告格式

```json
{
  "trigger_table": {"C1": "0/2", "C2": "1/2", "...": "..."},
  "attribution": "(a)/(b)/(c) 或组合 + 一句话证据",
  "next_action_if_capability_wall": "一句话",
  "commit_hash": "..."
}
```

## 预算纪律

- 增量写：脚本写完先跑 C1 验证通路 → 再批量跑剩下的。
- 某服务挂了/超时：重试 1 次，仍失败则该条件标 FAILED 继续别的，最后在报告里列 FAILED 清单。
- 不要跑多轮循环，不要改任何现有文件。
