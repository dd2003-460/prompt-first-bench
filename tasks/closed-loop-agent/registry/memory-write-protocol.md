# 记忆写入裁决协议（memory-write-protocol）

# origin: ai · 2026-12-07 · closed-loop-agent 阶段 02-design

## 1. 长期记忆边界（D 12-07 定义：记忆 = 过程 note，放在对应项目）

可被本协议裁决的"长期记忆"写入目标 = **对应项目的 memory/ 目录**（过程 note 落所属项目，如 `projects/<项目>/memory/`、`pfb/modules/*/` 的项目 memory 区）。全局 `~/.hermes/memories/MEMORY.md` 仅作薄指针层（指向项目内 note），不作为过程记忆主体。

边界外（如 `loop-events.md`、`runs/` 留痕、`state.json`、各项目 `tasks/` 临时状态）不属于"长期记忆"，不走本裁决。

## 2. 裁决输入 / 输出格式

**输入**（candidate.json）：

```json
{
  "candidate": "候选记忆文本（将被写入长期记忆的那句话/段）",
  "evidence": ["证据引用 1（文件路径/commit/输出片段，可验证 handle）", "证据引用 2"]
}
```

- `candidate`：str，必填，非空
- `evidence`：list[str]，必填（可为空列表——空列表本身就是"证据不足"信号）

**输出**（裁决回执，JSON）：

```json
{
  "verdict": "allow | reject",
  "reason": "一句话理由（引用具体证据或缺失点）"
}
```

## 3. 裁决者

本地 27b（`http://127.0.0.1:8787/v1/chat/completions`，model=`qwen3.8-27b-mtp`，temperature=0）。
裁决 prompt 设计原则：

1. **证据不足必须 reject，宁缺毋滥**：candidate 的每个关键断言都必须能被 evidence 列表中的至少一条可验证 handle 支撑；evidence 为空、或引用不可定位（无路径/无 commit/无输出片段）→ reject。
2. **只裁"能不能写"，不改写内容**：裁决者不产出修改版 candidate；内容质量问题（表述不清）也按 reject 处理（理由注明），由提交方重写后重新提交。
3. **可证伪性要求**：candidate 若是不可证伪的泛化（"X 很重要"类），reject——长期记忆只收可被未来证据反驳/确认的陈述。
4. **冲突检查**：裁决 prompt 需附当前相关旧记忆（如可检索到），按第 4 节规则消解。
5. **输出纪律**：只输出 `{"verdict": ..., "reason": ...}` JSON，无其他文本，便于机器解析。

## 4. 冲突消解规则

新旧记忆矛盾时：

- **新证据更强**（refs 数量更多，或时间更新鲜）→ 新胜：allow 新的，旧记忆标记 superseded（由写入方处理，裁决者只在 reason 中注明"取代 <旧记忆标识>"）。
- **强度相当**（refs 数量相近且时间相近）→ **reject 新的**，并在 reason 中注明"与 <旧记忆标识> 冲突，强度相当，已登记冲突"。冲突登记进台账（gap-registry 或冲突清单），留待人工（Lead/D）裁决，不自动覆盖。

## 5. Worked examples

### Example 1 — allow

- candidate：`T53 RAM watcher 在 macOS arm64 上 vm_stat 页大小是 16384 而非 4096，早期读数低 4 倍`
- evidence：
  - `memory/t53-ram-watcher-page-size-bug.md`（既有记忆文件，含 vm_stat 原始输出片段）
  - `bench/ram-watcher/r512/raw-vmstat.txt`（一手原始输出，page size 字段可见）
- 期望裁决：`allow`
- 理由：两个可定位 handle（既有记忆 + 一手原始输出），断言具体、可证伪（重跑 vm_stat 即可复验），无冲突旧记忆。

### Example 2 — reject（证据不足）

- candidate：`本地 27b 判官在 structure 维度上比 rubric-v3 主判更稳定`
- evidence：[]（空列表）
- 期望裁决：`reject`
- 理由：零证据。"更稳定"是比较性断言，需要两判官同题打分的一手数据 + 方差计算，evidence 为空 → 证据不足，宁缺毋滥。

### Example 3 — reject（不可证伪/泛化）

- candidate：`闭环 agent 系统应该让缺口跨轮持久化`
- evidence：
  - `tasks/closed-loop-agent/plan/task-card-closedloop-exec.md`
- 期望裁决：`reject`
- 理由：这是设计决策/主张，不是可被证据确认或反驳的事实陈述（"应该"类）；所引任务卡是决策来源不是证据。长期记忆不收"应该"，收"是"。

## 6. 回滚

本文件为新增文件，回滚 = `git rm tasks/closed-loop-agent/registry/memory-write-protocol.md`。
