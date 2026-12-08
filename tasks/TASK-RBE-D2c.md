# TASK-RBE-D2c — 真实 T0 长 prompt 上的 framing 单变量对照（27b 触发救援验证）

> origin: ai · 2026-12-09 · 唯一指令来源=本文件。
> 红线：不碰 8000/8787 服务配置；不碰 rework-t0 现有 harness/prompt/checker/results-d1/
> results-d2b/；你的所有产物写进 `results-d2c/` 新目录。
> git 只 add 你自己的显式路径（results-d2c/）。

## 背景（一手事实，已核验）

- 目录：`/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/rework-t0/`
- D1（results-d1/）：retrieval 臂给 27b 发 `prompt-retrieval-V0.txt`（真实 T0 长 prompt，
  85 行，检索协议段在 prompt **尾部**，措辞"可以在分解过程中随时检索"），
  27b 全程 0 触发 QUERY；q4 触发 9 次。
- D2b（results-d2b/icl-attribution.md）：玩具题上 27b 三个 ICL 变体全 2/2 触发 →
  **能力墙被否定**；归因为**显著性/框架效应**：真实 T0 把协议埋在长 prompt 深处且
  定位为可选辅助，27b 视其为可选项。
- 本任务 = 在**真实 T0 长 prompt**（不是玩具题）上量化 framing 的贡献：
  协议位置（尾→头）和措辞强度（可选→强制）各自能把 27b 的首轮触发率从 0 拉到多少。
- 服务：27b 在 `http://127.0.0.1:8787/v1`（qwen3.8-27b-mtp），当前空闲。
  调用方式参考 `rework_probe_retrieval.py` 的 chat completion 调用（读它，别改它）。
  只测 27b（q4 已知会触发，不需要对照）。

## 任务：3 条件 × 2 次，单轮触发检测

**基线 prompt**：`prompt-retrieval-V0.txt`（逐字读入，不改一字作为 F0 条件）。

**条件矩阵**（3 个 prompt 变体，你自建于 results-d2c/prompts/，其余部分逐字保留）：

| 条件 | 变体 | 构造方式 |
|---|---|---|
| F0 | 基线（= D1 原 prompt） | 逐字复制 prompt-retrieval-V0.txt |
| F1 | 位置前移 | 把"## 族枚举协议（检索增强模式）"整段（含协议步骤+示范，从该标题到文件末尾）剪切，**粘贴到文件最顶部**（任务正文之前），其余文字逐字不动 |
| F2 | 强制措辞 | 保持位置不变，把协议段里的可选措辞改成强制：`可以在分解过程中随时检索` → `**必须**在分解开始前先执行第 1 步族枚举（5 个 family QUERY 必须在你的第一段回复里全部发出，之后再开始拆解）`；`按下面的顺序来` 保留；示范段逐字不动 |

**每个条件跑 2 次**（温度 0.7，max_tokens 8192，**只跑第 1 轮**——检测首轮是否触发，
不跑多轮循环、不回填检索结果、不调 gpu_tool）。共 6 次调用。

**机械判定**：复用 `rework_probe_retrieval.py` 的 QUERY_RE（import 或复制），
对首轮回复统计：① QUERY 总数 ② 其中 family 查询数 ③ 是否 ≥5 个 family 查询
（= 完整族枚举）。触发定义 = QUERY 总数 ≥1。

## 产物

1. `results-d2c/prompts/F{0,1,2}.txt` — 三个 prompt 变体
2. `results-d2c/probe_framing.py` — 探针脚本（自包含）
3. `results-d2c/outputs/F{0,1,2}-r{1,2}.json` — 每次调用的完整请求+响应（6 个）
4. `results-d2c/framing-effect.md` — 报告：
   - 触发表（条件 × 2 次：QUERY 总数 / family 数 / 是否完整族枚举）
   - 裁决：位置效应（F1 vs F0）和措辞效应（F2 vs F0）各自是否显著
     （N=2 只能看方向，报告里必须写"N=2，方向性证据，非统计结论"）
   - 若 F1/F2 任一出现 2/2 触发 → framing 可救 27b，写明哪个因素
   - 若全 0 → 显著性效应之外还有别的抑制因素（如 prompt 总长/任务复杂度），写明
5. commit：pathspec 形式
   `git commit -m "rework-t0: D2c framing 单变量对照 (位置/措辞 × 27b)" -- experiments/stage-ablation/rework-t0/results-d2c/`
   （同仓可能有并发提交；禁止裸 `git add` + 裸 `git commit`）

## 自验（报告前全过）

- [ ] 6 个 outputs json 落盘（ls 计数=6）
- [ ] F0 与 prompt-retrieval-V0.txt 逐字一致（diff 为空）
- [ ] F1/F2 与 F0 的差异仅限协议段移动/措辞替换（diff 展示在报告里）
- [ ] 触发判定是机械的（QUERY_RE 命中数）
- [ ] commit hash

## 报告格式

```json
{
  "trigger_table": {"F0": "0/2", "F1": "...", "F2": "..."},
  "family_enum_table": {"F0": "0/2", "F1": "...", "F2": "..."},
  "verdict": "位置/措辞/两者/皆无 + 一句话证据（N=2 方向性）",
  "commit_hash": "..."
}
```

## 预算纪律

- 增量写：脚本写完先跑 F0-r1 验证通路 → 再批量跑剩下 5 次。
- 服务挂了/超时：重试 1 次，仍失败该条件标 FAILED 继续，报告里列 FAILED 清单。
- 不要跑多轮循环，不要改任何现有文件，不要调 8000 端口。
