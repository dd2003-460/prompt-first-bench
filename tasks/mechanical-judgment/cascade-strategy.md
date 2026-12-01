# origin: ai
# M3 cascade 设计（L1 机械 → L2 异族 → L3 人判）

## 结论先行

**cascade 切分点**：
- L1 机械层处理 A 类 9 节点（90 判定）+ B 类 24 节点中可完全分解的部分
- L2 异族 LLM 处理 L1 的 inconclusive + **分歧归因**（L1-miss/judge-hit 的分歧分类）
- L3 人判处理 L2 不确定的 C 类节点

**人判比例上界**：
- 最坏 25%（C 类 11 节点全要人判 = 110/440）
- 目标 < 20%（L2 确认一部分 C 类窄残差）
- 乐观 15%（L2 异族对 C 类因果/权衡主张也能给高置信判定）

**关键设计决策**（区别于朴素 cascade）：
L2 不只处理"L1 判不了的"，还处理"L1 判了但和 judge 分歧的"——对后者做**分歧归因**（规则太窄 vs judge 真错）。这是环外校验（ring-check-m1.md）揭示的：89 条 judge-hit/mech-miss 分歧不是单一类别，机械层的"miss"不等于"judge 错"。

## 三层定义

### L1 机械层（确定性代码，零 LLM）

**输入**：output T + gold 特征分解（5 类特征谓词）
**输出**：三态 {hit, miss, inconclusive} + 分歧信号

- **A 类节点**（9 个，semantic_residual 为空）：hit/miss，无 inconclusive
- **B 类节点**（24 个，残差窄）：hit/miss/inconclusive（残差部分 inconclusive）
- **C 类节点**（11 个，残差主导）：inconclusive（语义主导，机械判不了）

**分歧信号**（不计入 coverage，单列）：
- L1 判 miss 但 judge 判 hit → 候选分歧（89 条）
- L1 判 hit 但 judge 判 miss → 反向分歧（25 条）

**实现**：feature-coverage.json 的 gold_decomposition 里每类特征的 rule 字段（literal 的 any_of 正则、numeric 的 values+pred、symbolic 的 aliases）。确定性可复算。

### L2 异族 LLM（语义确认 + 分歧归因）

**输入**：L1 的 inconclusive 判定 + 分歧信号
**两个子任务**：

**子任务 1：语义等价确认**（对 inconclusive）
- B 类 inconclusive：输出是否含 gold 主张的语义等价表述（非字面子串）
- C 类 inconclusive：输出是否实质性回应了 gold 的因果/权衡/机制主张
- 输出：{confirmed_hit, confirmed_miss, uncertain}

**子任务 2：分歧归因**（对 L1-miss/judge-hit 的分歧）— **已完成 2026-12-02（l2-attribution.md）**
- 对每条分歧，判断：
  - **规则太窄**（效度边界）：输出语义在场但字面规则抓不住 → judge 可能没错
  - **judge 真错**（语义混淆）：输出确实没有 gold 主张的信息 → judge 错
  - **部分在场**（实测新增第三类）：输出含 gold 一部分（有关键词缺关键数值/限定）→ judge 过度语义推断
- **实测结果（89 条全量）**：规则太窄 17 (19%) / judge真错 39 (44%) / 部分在场 33 (37%)
  - 原二分估计（30/59）漏掉"部分在场"整类
  - judge 在分歧集上完全正确率仅 19%，FP 集中在"概念相似性过度泛化"
- 输出：
  - 17 条规则太窄 → 反馈 L1 扩规则
  - 39 条 judge 真错 → 排除出 cascade，转 judge 校准信号
  - 33 条部分在场 → 新增"过度推断"校准类别 + L1 设计建议（"关键数值在场"第二道门，未实测）

**为什么 L2 必须做分歧归因**（环外校验的承重结论）：
ring-check-m1.md 实证：N-1.1.2 的"单卡整机市场价格"被机械层规则"整机价"漏掉（规则太窄，judge 可能没错），而 N-1.3 的"LLM 判定失败率"被 judge 混淆成"硬件故障率"（judge 真错）。两者都是 L1-miss/judge-hit，但处置完全不同：
- 规则太窄 → 反馈 L1 扩规则（迭代）
- judge 真错 → 标记为 judge 校准信号（autonomous-reliability 的 L1 层输入）

**异族要求**：L2 必须用与 judge 不同族的 LLM（judge 是本地 27B 同族，L2 用 ChatGPT/Perplexity/Gemini 等异族），打破同族自指环。

### L3 人判（D 在场）

**输入**：L2 的 uncertain + C 类里 L2 也判不了的
**任务**：最终仲裁
**目标**：最小化（< 20% 判定）

## 迭代反馈机制（cascade 自我改进）

```
L1 机械层 ──分歧信号──→ L2 分歧归因
   ↑                        │
   │  规则太窄              │  judge 真错
   │  （扩规则）            ↓
   └──────────────  judge 校准信号（autonomous-reliability）
```

- L2 发现的"规则太窄"→ 反馈 L1 扩规则（加同义词/语义等价表述到 literal 的 any_of）
- 下一轮 L1 覆盖率提升，inconclusive 减少，L2/L3 负担减轻
- 这是 cascade 的**自我改进闭环**，不是静态分流

## 人判比例测算

| 类别 | 节点数 | 判定数 | L1 处理 | L2 处理 | L3 处理 |
|------|--------|--------|---------|---------|---------|
| A 类 | 9 | 90 | 90（直接 hit/miss） | 0 | 0 |
| B 类 | 24 | 240 | ~180（可分解部分） | ~60（inconclusive） | ~10（L2 uncertain） |
| C 类 | 11 | 110 | 0 | ~70（L2 能确认） | ~40（L2 uncertain） |
| **合计** | 44 | 440 | ~270 (61%) | ~130 (30%) | ~50 (11%) |

- L1 处理 61%（确定性，零成本）
- L2 处理 30%（异族 LLM，中等成本）
- L3 人判 11%（< 20% 目标达成）

注：B/C 类的 L1/L2 分割是估计值，实际比例取决于 L2 的确认率。M4 排除/归约后可能调整。

## 给 M4/M5 的接口

**M4 排除/归约**：
- 输入：89 条分歧集 + L2 分歧归因结果
- 任务：
  - "规则太窄"的分歧 → 归约到 L1 扩规则（不增加 L2/L3 负担）
  - "judge 真错"的分歧 → 排除出 cascade（标记为 judge 校准信号）
  - arithmetic/structural 0 激活 → 标注"低覆盖特征类型"（不删，cascade 里降权）

**M5 gold 改写**：
- 输入：C 类 11 节点的 semantic_residual
- 任务：把语义主张规范化成 5 类判别特征（加什么判别特征可升到 B/A）
- 效果：C 类 → B/A，L3 人判比例进一步下降

## Judge 偏松缺陷：三方法独立命中（2026-12-02）

本地 27b judge 存在一种系统性偏松模式：**gold 主张要定量值/结构时，输出只给"方向一致/机制一致"也判 hit**。三个互不依赖的方法各自独立检出同一缺陷：

| 方法 | 证据 | 检出 |
|------|------|------|
| 跨族 battle 抽检（autonomous-reliability T1） | C1/C6：本地 judge=hit，两异族模型独立一致=miss | 2 条 |
| L1 v3 关键数值在场门 | N-3.1：gold 要 40.1%，6 条 claim 全无数值（grep 实测），judge 其中 3 条判 hit（reason 只谈"刻画 prefill 角色"） | 3 条 |
| L2 全量归因 | 33 条"部分在场"：judge 有关键词/机制但缺关键数值或限定就升级成完整命中 | 33 条 |

**意义**：三方法独立收敛 → 缺陷真实性高置信（不是单一方法的假象）；且"关键数值在场门"就是该缺陷的可操作化拦截器（v3 实测：门拦下的 6 条里 judge 原判 hit 的 3 条，judge 自己判 miss 的 3 条理由都明写"未体现 40.1%"——门与 judge 的严判部分一致）。

**行动项**：给 27b judge 加 rubric 约束"命中须含 gold 的定量值/结构内容，非仅方向一致"（落点：autonomous-reliability T1 短名单人判后的 judge 修订）。

注：上节人判比例测算仍用 v2 的 A/B/C（9/24/11）；v3 判据修订后 C 类 11→4，下轮重算测算。

## 效度边界（诚实声明）

1. **L2 异族不是 oracle**：L2 也是 LLM，有自己的偏差。L2 的"confirmed_hit/miss"置信度封顶"中"，关键判决（尤其 C 类）仍需 L3 人判锚定。
2. **分歧归因依赖 L2 的语义理解**：L2 判断"规则太窄 vs judge 真错"本身是语义判断，可能错。ring-check-m1.md 的 3 节点是双源+Lead 独立验证的高置信样本，外推到 89 条 = 中置信。
3. **人判比例测算是估计**：B/C 类的 L1/L2 分割基于 A/B/C 分类的粗略假设，实际要跑 L2 才知道。M4 排除/归约后会修正。

## 与 autonomous-reliability 的接口

- L2 分歧归因产出的"judge 真错"信号 → autonomous-reliability 的 L1 层（judge 校准工具）输入
- 这两个 goal 正交：mechanical-judgment 管"判定方法"（cascade），autonomous-reliability 管"judge 可不可信"（校准）。cascade 的 L2 分歧归因是两者的接口。
