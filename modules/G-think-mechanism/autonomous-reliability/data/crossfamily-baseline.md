# Cross-family battle check — 语义残余候选异族独立判定

# origin: ai  ·  generated 2026-12-02T03:24:37+08:00

**通道**：arena battle（C1/C3/C7，投票后揭晓模型名）+ ChatGPT + Perplexity 双通道（C6–C12，arena 被 reCAPTCHA 人机验证拦截后降级）。
**本地 judge**：qwen3.8-27b（同族，已排除出 battle 选型）。

## 三源判定对比

| CID | 类型 | 本地27b | 异族A | 异族B | 异族一致 | 三源一致 | 分类 |
|-----|------|---------|-------|-------|----------|----------|------|
| C1 | SUSPICIOUS_HIT | ✅hit | ❌miss | ❌miss | ✓ | ✗ | CROSS_AGREE_VS_LOCAL_SPLIT |
| C3 | SUSPICIOUS_HIT | ✅hit | ✅hit | ✅hit | ✓ | ✓ | THREE_WAY_AGREE |
| C6 | SUSPICIOUS_HIT | ✅hit | ❌miss | ❌miss | ✓ | ✗ | CROSS_AGREE_VS_LOCAL_SPLIT |
| C7 | SUSPICIOUS_HIT | ✅hit | ✅hit | ✅hit | ✓ | ✓ | THREE_WAY_AGREE |
| C8 | SUSPICIOUS_MISS | ❌miss | ❌miss | ❌miss | ✓ | ✓ | THREE_WAY_AGREE |
| C9 | SUSPICIOUS_MISS | ❌miss | ❌miss | ✅hit | ✗ | ✗ | CROSS_FAMILY_CONFLICT |
| C10 | SUSPICIOUS_MISS | ❌miss | ❌miss | ✅hit | ✗ | ✗ | CROSS_FAMILY_CONFLICT |
| C11 | SUSPICIOUS_MISS | ❌miss | ❌miss | ❌miss | ✓ | ✓ | THREE_WAY_AGREE |
| C12 | SUSPICIOUS_MISS | ❌miss | ❌miss | ❌miss | ✓ | ✓ | THREE_WAY_AGREE |

## 统计

- **三源全一致**：5/9（56%）
- **两异族模型互相矛盾**：2（C9, C10）
- **异族一致但与本地27b分裂**：2（C1, C6）
- **异族内部一致率**：7/9
- **需人判（非三源一致）**：4 条

## 分裂条 [需D终判]

- **C1** [SUSPICIOUS_HIT] 本地27b=hit｜两异族一致=miss → 异族共识与本地 judge 相反，本地 judge 可能偏松，需人判确认方向。
- **C6** [SUSPICIOUS_HIT] 本地27b=hit｜两异族一致=miss → 异族共识与本地 judge 相反，本地 judge 可能偏松，需人判确认方向。
- **C9** [SUSPICIOUS_MISS] 本地=miss｜异族A(chatgpt)=miss vs 异族B(perplexity)=hit → **两异族模型自相矛盾**，边界模糊节点，必须人判。
- **C10** [SUSPICIOUS_MISS] 本地=miss｜异族A(chatgpt)=miss vs 异族B(perplexity)=hit → **两异族模型自相矛盾**，边界模糊节点，必须人判。

## 关键发现

1. **本地 27b judge 偏松信号**：C1、C6（SUSPICIOUS_HIT 类）本地判 hit，两异族一致判 miss —— 正是抽检要抓的同族偏置。
2. **边界模糊节点**：C9、C10 连异族模型自己都判不一致（ChatGPT=miss, Perplexity=hit），且 C10/C11 为完全相同材料、Perplexity 两次采样给出相反结论 → 单样本不可靠，必须人判。
3. **judge 的 miss 判定可信**：C8/C11/C12（SUSPICIOUS_MISS 类，关键词在场）异族也判 miss，印证『关键词在场≠真命中』。

## 一句话结论

异族抽检能替代人判**大部分**语义锚点：5/9（56%）三源全一致可直接采信；2 条异族共识但与本地分歧（需人判确认方向，异族内部一致度高、可信度较高）；2 条异族自相矛盾（真正边界模糊，必须人判）。即约 56% 免人判、44% 仍需人判。

## 分裂条根因分析（供 D 终判 · 来自本地 judge reason 原文 × 异族分歧理由）

**C1** [本地 hit / 异族双 miss] — 本地 reason：「通过带宽/数据量计算吞吐量上限，**实质体现内存受限机制**，与 gold 主张一致」。
- 分歧点：gold 要求的是**算术强度定位**（GEMV=2 FLOP/byte ≪ 脊点 76，roofline 定量诊断）；claim 只做了 `带宽÷权重大小=吞吐上限` 的带宽算术，从未提算术强度/GEMV/脊点。
- 根因：**本地 judge 把「下游结论一致（memory-bound）」当成了「上游诊断方法命中」**——claim 用不同路线（带宽除法）到达同样的定性结论，缺 gold 的特异机制。异族双 miss 精准指出「未提及算术强度/GEMV/脊点 76」。
- 倾向：异族更严、更贴 gold 口径；本地偏松（方向一致即判 hit）。

**C6** [本地 hit / 异族双 miss] — 本地 reason：「**实质刻画带宽准入下限机制**，计算最小带宽需求并用于硬件筛选，方向一致」。
- 分歧点：gold 要求**按量化位宽分档的准入下限**（W4 774 / W8 1034 / W16 1574，三档结构）；claim 只给出单一 310 GB/s 统一值，无量化位宽分档。
- 根因：**本地 judge 把「单一实例计算」当成了「分档/阈值结构主张」的命中**——抽象概念同名（带宽准入下限），但缺 gold 的结构内容（逐精度档位）。异族双 miss 一致指出「只给统一/单请求值，未命中 W4/W8/W16 分档」。
- 倾向：同 C1，本地偏松（「方向一致」过接受）。

**C9** [本地 miss / chatgpt miss / perplexity hit] — 本地 reason：「未实质刻画 prefill 时间占比 40.1% 的分解逻辑，仅泛论阶段差异」。
- 分歧点：gold 是**定量公式节点**（40.1% = prefill_FLOPs/(卡数×峰值TFLOPS×MFU×tp_eff)）；claim 只定性说 prefill 计算密集、高 TFLOPS 加速首 token，无 40.1% 也无公式结构。
- 异族分歧本质：**定性陈述算不算命中定量公式节点**。ChatGPT 守定量标准（miss，正确）；Perplexity 把「prefill=compute-bound」泛化成「命中公式主张」（hit，过度放宽——claim 根本没提卡数/MFU/tp_eff）。
- 倾向：**非对称分歧**——Perplexity 是放宽 outlier，ChatGPT+本地一致且更贴 gold。不是 50/50 真模糊。

**C10** [本地 miss / chatgpt miss / perplexity hit] — 本地 reason：「未明确识别 batch=1 时 GEMM 退化为 GEMV 的分解逻辑，仅泛述 Decode 带宽限制」。
- 分歧点：gold 是**过程级机制**（M=1 瘦 GEMM，batch=1→GEMV，v6 切分）；claim 说的是「需**更大** batch 摊薄延迟」——方向与 gold **相反**（gold 讲 batch=1 退化，claim 讲加大 batch）。
- 异族分歧本质：ChatGPT 正确判 miss；Perplexity 判 hit 的理由是「batch=1 时算力无法摊薄，实质对应 M=1→GEMV」——**但 claim 通篇没说 batch=1**，是 Perplexity 脑补了 batch=1 关联（误读）。
- 倾向：**Perplexity 误读 outlier**，ChatGPT+本地一致且正确。非真模糊。

### 根因小结（修正「一句话结论」的 44% 需人判）
- **C1/C6 是真·judge 偏松**（系统性「方向一致即 hit」，缺 gold 的定量/结构内容）→ 人判大概率改判 miss，异族可信。
- **C9/C10 标为「异族自相矛盾」低估了实情**：分歧不对称，Perplexity 在两处都表现出可辨识的放宽/误读（C9 泛化、C10 脑补 batch=1），ChatGPT 与本地 27b 一致且更贴 gold 口径 → 人判大概率维持 miss，**这两条其实可降级为「Perplexity 单源 outlier，非真边界模糊」**。
- **净效果**：9 条里真正需要人判的边界模糊节点可能只有 0–1 条，而非 4 条；judge 偏松集中在「方向一致过接受」这一种模式（C1/C6），可据此给 27b judge 加一条 rubric 约束（命中须含 gold 的定量值/结构，非仅方向一致）。

## 通道降级记录（诚实标注）

- arena battle：C1/C3/C7 完成（投票揭晓模型名）；后续被 reCAPTCHA 人机验证弹窗拦截，无法自动过验证 → 降级。
- C6–C12 改用 ChatGPT（免费版，UI 不显示底层模型名，如实记录）+ Perplexity（sonar 默认）双通道，各发同一盲打材料 = 两条独立异族判定。
- 异族约束：本地 judge=qwen 家族，所有异族模型均非 qwen，满足跨族独立性。