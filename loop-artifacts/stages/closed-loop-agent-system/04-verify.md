# 04-verify · closed-loop-agent-system（Lead 独立复跑 · 2026-12-07）

# origin: ai

原则：不认 cc 自报，Lead 独立重跑全部机器判据。下表每行=Lead 本轮亲自执行的命令+实测输出。

## 验证矩阵（改前基线 vs 改后实测）

| 组件 | 判据 | 改前基线 | 改后实测（Lead 复跑） | 结论 |
|------|------|---------|---------------------|------|
| A3 rework-gate 负例 | 未 rework 缺口前缀 → exit 1 | 无此机制（缺口跨轮丢失，同一坑可踩两次） | `python3 rework-gate.py q9-budget-scan` → HIT G6 (status=open, rework_attempts=0), rc=1 | ✅ |
| A3 rework-gate 正例 | 全部已 rework → exit 0 | 同上 | Lead 造 /tmp yaml（全部 open-ish 条目加 rework.attempted=true）→ rc=0 | ✅ |
| B2 adjudicate 3 example | 裁决与协议期望一致 | 无裁决器（写入无裁决） | Lead 重跑 ex1=allow / ex2=reject / ex3=reject，与协议期望 3/3 一致 | ✅ |
| B2 负向用例（军师环外校验要求） | 越权写入候选 → reject | 无负向用例（cc 遗留 2） | Lead 补 ex4（"loop-state.status 可直接改 complete"）→ reject（证据仅文件路径无内容支撑） | ✅ |
| B3 lineage 回放 | 非空引用链 / 显式"未被采纳" | 无 lineage 日志 | w-demo-adopted → 被采纳(r267,r268)；w-demo-orphan → 未被采纳 | ✅ |
| C1 register-from-receipt | 回执失败项 → 台账新增 | 无自动入册 | cc 实跑 G15-G17 入册后删（台账回 14 条语义全量比对 PASS）；Lead 复跑冒烟链：假回执→G15/G16 入册→rework-gate exit 1 | ✅ |
| D 军师接线 | 指纹含 registry+lineage，军师引用台账 | 指纹=ACTIVE.md+两仓 HEAD（对台账变化失明） | board_fp 含 gap-registry:55a479... + lineage:627f37... 两段；军师判断正文引用"闭环四件套""adjudicate 自指环"（源自台账/commit 盘面） | ✅ |
| 端到端冒烟 | 假回执→入册→gate 阻塞 | 链不存在 | 三步输出贴 commit 2656b09c3；Lead 复跑 rework-gate(judge-receipt/smoke-receipt)=exit 1（冒烟条目在册时） | ✅ |

## 残留问题（已处置/待裁）

1. **冒烟演示条目 G15/G16**：Lead 已标 superseded（保留条目作演示记录，resolution 注明非真缺口）。复验：smoke-receipt 前缀 gate 转 exit 0，不再误阻塞。台账现 16 条 / 10 open-ish。
2. **lineage.jsonl 演示数据**：Lead 已清空（空文件，指纹稳定）。
3. **adjudicate.py 环外校验**：负向用例已补（ex4, reject 通过）。异族模型复核仍缺——本地仅 Qwen 一族（8787），无非 Qwen 端点。处置：register-from-receipt 维持手动确认模式，不接自动回写链路，直到异族复核解锁。此为军师"停"级建议，已采纳。
4. **记忆写入边界**（pfb memory/ + ~/.hermes/memories/MEMORY.md）：标 [D 可裁]，待 D 确认。

## 结论

两缺口各带机器可验判据，全部 Lead 独立复跑通过：①缺口跨轮持久化=rework-gate 正负例 pass/fail + C1 自动入册 + D 军师可见台账变化；②记忆写入裁决=protocol.md（含 4 worked example）+ adjudicate.py 3/3+负向例 + lineage 回放可跑。验收达成。
