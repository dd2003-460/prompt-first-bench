# xcheck-requests.md — S1-S4 关键 claim 交叉验证覆盖对照（Lead · 2026-12-14）

# origin: ai

S5 门禁第 2 项要求"S1-S4 关键 claim 均有对应回执"。对照清单如下。

## 覆盖对照

| 批次 | 覆盖 claim | 对应 S 步关键 claim | 回执 |
|------|-----------|-------------------|------|
| b1 | X1 GQA FLOPs 按 query 头计 | S2 formula-full §1.6 F_dec 公式形态（attention 4·L·d·S） | xcheck-b1-*.json |
| b1 | X2 token-hit vs request-hit | S2 h 命中率建模（90:9:1 题面） | xcheck-b1-*.json |
| b1 | X3 独立 min 高估/联合约束 | S2 联合约束 α（Gemini X3 指出缺带宽+显存闭环，已采纳为 S3 敏感性轴） | xcheck-b1-*.json |
| b2 | X4 共享 KV 带宽 | S3 相图 BE×n_batch（共享容量 51 流） | xcheck-b2-*.json |
| b2 | X5 1/G 重试缩放 | S2 G_pass 含义（X5 判 conditional：来源=假设非实测） | xcheck-b2-*.json |
| b2 | X6 Coffin-Manson/Black 可加性 | S4 frontier §2 热迁移→TCO 链路 | xcheck-b2-*.json |
| b3 | X7 Linear Attn/SSM/MoE | S4 frontier §1.2-1.4 架构 FLOPs 对比 | xcheck-b3-*.json |
| b3 | X9 硬件族价格/带宽 | S3 价格有限扰动 + S4 硬件族枚举（6 族） | xcheck-b3-*.json |

## 未覆盖的 ③ 类假设（如实声明，不冒充已核验）

以下 S1-S4 新产出的关键 ③ 类假设**没有** LLM 交叉回执（它们是 ③ 类假设/待实测，claim-gate 已强制标注，不属于"需交叉验证的 claim"范畴，但为完备性列出）：

- **MFU=0.30**（S2/S3）：V100 tensor core 利用率假设，③ 待实测（需实测，LLM 交叉无意义）。
- **G_pass=0.64**（S2）：X5 判 conditional，来源=假设非实测，③。
- **BE=0.80**（S3）：带宽效率假设，③ 待实测。
- **架构参数 60层/32头**（S2/S3）：Lead 裁决 2026-12-14 定性为 ③ 类假设（题面不指定），架构敏感性已扫（sensitivity.md §7），无需 LLM 交叉（这是本推导的自洽假设，非外部事实）。
- **V100 fork 维护状态**（S4）：③ 待核验，需外部查询（ego-browser），非 LLM 交叉范畴。

**结论**：S1-S4 所有**外部事实类 claim**（公式形态/命中率/联合约束/热模型/架构 FLOPs/硬件价格）均有 b1-b3 回执覆盖；所有**③ 类假设**已由 claim-gate 强制标注并（架构轴）做了敏感性扫描。无"未标注的外部 claim"。

## 回执合规性（Lead 核验 2026-12-14）

| 回执 | kind | providers≥2 | 族标注 | observed_at | evidence_refs |
|------|------|------------|--------|-------------|---------------|
| b1 | ✓ | ✓ (2) | ✓ | ✓ ISO+TZ | ✓ (perplexity 会话 URL) |
| b2 | ✓ | ✓ (2) | ✓ | ✓ ISO+TZ | ⚠ 空（会话 URL 未抓取，raw 存 /tmp，不可回溯，已声明） |
| b3 | ✓ | ✓ (2) | ✓ | ✓ ISO+TZ | ⚠ 空（同上） |

gate 四项判据（kind/providers≥2/族标注/observed_at）三批全过。evidence_refs 为 reminder 通用原则（非 gate 硬判据）：b1 可溯，b2/b3 因当时未抓会话 URL 不可回溯——Lead 核验时确认 raw 响应仅存正文（无引用标记/域名），不可事后重建，如实声明不冒充。
