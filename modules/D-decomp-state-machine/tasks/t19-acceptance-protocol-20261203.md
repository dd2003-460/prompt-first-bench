# origin: ai
# T19 Lead 验收协议（不信 sub 自报，Lead 独立核验）· 2026-12-03

## 核验清单（sub 回来后逐项跑）
1. **改动面**：`git diff` 只动 prompts.py 的 contradiction_rework_prompt 函数体（+可能的下游解析白名单），无其他文件改动；prompts.py 其他函数逐行未动。
2. **schema 向后兼容**：下游 _rework_contradiction 解析对新增 role 字段兼容（grep 解析代码确认，sub 若改了白名单需看 diff）。
3. **r2 产物真实性**：sm-t0-r5e-conv-r2.json 存在 + wall_sec 合理（r1=608s，±50% 内）+ 日志有 rework 触发行。
4. **3 浅层逐个核 judge reason 原文**（不只看 hit/miss 布尔）：N-2/N-3.2.4/N-3.2.4.2 的 r2 verdict reason 是否真的出现"机制/角色"刻画（对照 r1 的"点名未覆盖"原话），防 judge 措辞方差误判翻转（T14 先例：gate 判决曾被同族 judge 方差骗过）。
5. **回归**：r2 goldcov 总数 ≥25/37（sub 报的数字 Lead 复算 goldcov json 的 hit 计数，不复用 sub 的汇总）。
6. **并发写**：prompts.py mtime/md5 与 sub 执行窗口对照（sub 回执应含基线记录）。

## 判决线（与任务书一致）
- 3 浅层翻转 ≥2 且 reason 真有机制刻画 = 有效 → 下一步触发覆盖（9 缺失因子，维度源调查另立）。
- 翻转 0-1 或 reason 仍是点名 = 负结果 → 响应质量非瓶颈，归因回触发覆盖/判官口径，登记 T17 归因更新。
- 两种判决都 commit 留痕（负结果也是结果）。

## 已知风险
- 同族 judge（27b 评 27b）翻转判定有措辞方差风险 → 核验 4 是承重项。
- r2 与 r1 的 LLM 采样差异可能独立于 prompt 改动影响节点数 → 对照时注明 r2 节点数 vs r1 54。
