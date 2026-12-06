# mechanical-judgment — 判定方法的搜索与排除

# origin: ai
# goal: 找"agent 输出是否命中 gold 节点"这个判定的泛化机械形式（不是枚举方法挑最优），用现有 440 个判定做实验床测机械化天花板，设计 cascade（L1 机械 → L2 异族 → L3 人判）最小化人判比例，排除无效方法。
# 与 autonomous-reliability 关系：那个是系统层（可靠性回路怎么转），这个是方法层（判定环节用什么统一形式）。
# v2 修正（D 2026-12-02 指令"要泛化的机械不是修修补补"）：v1 把 10 种方法平铺成清单再挑覆盖率最高的 = 修补式（方法集合里归纳选择）+ 反压缩（推论平铺成清单）。v2 改为判别特征代数：一条规则导出所有机械判定。

## 核心命题（统一形式）

判定 = f(output, gold) → {hit, miss}。

**统一形式：判别特征代数。**
判定的本质 = gold 主张 P 的判别特征在输出 T 中是否被满足（satisfaction）。
- 任何可机械判定的判别特征，都能归到 5 类原子特征：
  1. 字面存在 literal：T 含字符串/短语 s
  2. 数值满足 numeric：T 中数值 v 满足谓词（等于/范围/容差）
  3. 符号满足 symbolic：T 含符号/表达式 e（含等价形式：单位换算/≈/~）
  4. 算式正确 arithmetic：T 中算式 a∘b=c 可重算且成立
  5. 结构满足 structural：T 的结构（层级/边/分解）满足关系 R
- **机械判定的充要条件**：P 能完全分解成 5 类原子特征的布尔组合。
- 方法不是枚举出来的，是从特征类型推导出来的（存在性检查 = literal/numeric/symbolic 的特例，数值重算 = arithmetic，结构检查 = structural）。

**两类正交，不要混**（v1 的错误）：
- **判别特征代数**（5 类）：管"判定 output 命没命中 gold"。
- **judge 校准工具**（4 类）：管"验证 judge 本身可不可信"——judge 自洽性 / 跨 run 统计 / 重判稳定性 / 合成探针。这些属于 autonomous-reliability 的 L1 层，不是判定方法。
- 正交性（扰动测试）：改特征代数（加一类特征）不影响校准工具（它们验证 judge 行为，不依赖特征类型）；反之亦然。两类不共享底层物理量（特征 = gold 主张的结构；校准 = judge 行为的统计）。

## 分解树

### 1. 判别特征代数（统一形式，理论层）
- 5 类原子特征的定义 + 每类的可计算谓词
- 机械判定充要条件（可完全分解）
- 完备性论证：为什么"文本上可计算的判别特征"只有这 5 类（不能再多也不能再少）
- 缺口：5 类完备性的严格论证 [待核验]
- ROI：高/低（一次想清楚，是整个框架的地基）

### 2. gold 节点的特征分解（天花板测量）
- 44 个 gold 节点逐个尝试分解成 5 类特征的布尔组合
- A 类（可完全分解）/ B 类（部分，残差需语义）/ C 类（不可分解，纯语义）
- A 比例 = 机械化天花板
- 缺口：A/B/C 实际比例 [待测]
- ROI：极高/低（数据已有，纯机械）

### 3. 每类特征的覆盖率（实验床 = 440 判定）
- 5 类特征各自能确定判定多少条（n_decidable / 440）
- 5 类并集覆盖率 = L1 机械层能处理的比例
- 缺口：各类覆盖率 [待测]
- ROI：极高/低

### 4. cascade 设计
- L1 机械（5 类特征并集）→ L2 异族（L1 判不了的残差）→ L3 人判
- 每层处理比例，目标 L3 最小化
- 缺口：最优切分点 [待测]
- ROI：中/中（依赖 2+3）

### 5. 排除
- 覆盖率 < 10% 的特征类型 → 标注"低覆盖特征类型"（5 类是完备的，不删类，cascade 里降权）
- 与其他类重叠 > 80% 的特征实例 → 归约（不增加信息）
- 缺口：排除/归约清单 [待测]
- ROI：中/低

### 6. gold 改写建议（抬天花板）
- C 类节点：语义主张 → 规范化成 5 类判别特征（加什么判别特征可升到 B/A）
- 这是抬高机械化上限的根本杠杆
- 缺口：C 类改写建议 [待测]
- ROI：高/低

## 缺口清单
- 5 类特征完备性的严格论证 [已核验：feature-algebra.md，两源交叉验证 2026-12-02]
- A/B/C 实际比例 [已测：9/24/11，feature-coverage.json；M5 修订判据后 ~12/30/3-5]
- 各类特征覆盖率 [已测：literal 410/numeric 40/symbolic 20/arithmetic 0/structural 0（后两者=盲区），feature-coverage.json]
- cascade 最优切分点 [已设计：cascade-strategy.md，L1~61%/L2~30%/L3~11%] ← M3 ✅
- 排除/归约清单 [已设计：exclusion-list.md，5 类不删按激活降权 + 89 分歧两类分流] ← M4 ✅
- C 类改写建议 [已设计：gold-rewrite.md，C 11 节点三档改写 + 反向锚首例] ← M5 ✅
- 环外校验 [已做：ring-check-m1.md，双源 3 节点，打破同族自指环，89 分歧分两类]

## ROI 排序
1. gold 特征分解 + 每类覆盖率（极高/极低）← top-1，数据已有，纯机械
2. 判别特征代数完备性论证（高/低）← 地基，可与 1 并行
3. cascade 设计（中/中）← 依赖 1
4. 排除/归约（中/低）← 依赖 1
5. gold 改写建议（高/低）← 抬天花板，依赖 1

## 低 ROI 显式处置
- 数值重算/结构检查：若在当前 gold 上覆盖 < 10%，标注"低覆盖特征类型"，不删（5 类完备），但 cascade 里降权。

## 关键洞察（general 层）
1. **机械化的天花板不是方法决定的，是 gold 主张的可分解性决定的**。改写 gold 把语义部分规范化成判别特征 = 抬高天花板，比"找更好的判定方法"低一维（更根本）。
2. **判定是判别特征代数，不是方法集合**。方法从特征类型导出，不是反过来。v1 的"10 方法挑最优"是修补式，v2 的"5 类特征代数"是泛化。
3. **判定方法 ≠ judge 校准工具**。前者管"output 命没命中 gold"（判别特征），后者管"judge 可不可信"（自洽性/跨run/重判/合成探针）。v1 把两者混平 = 正交性错误。
4. **合成探针的真值 = 我构造的**，打破 judge 同族偏差但没打破我的盲点。它验证的是"judge 有没有偏离我的参照"，参照本身偶尔要人锚定。
5. **机械锚必须语境化，裸值锚无区分力（2026-12-02 M5 受控测量实证）**：裸 numeric 锚（values=[2,76] 无 context）会被无关语境（'2 bytes'/'FP16=2'/'27e9*2'）误命中 → 锚恒在场 → decisive 变体无区分力（天花板不动）。锚必须锚定到特征语境（如"算术强度"）才有判别力。这是判别特征代数的 context 依赖性：literal/numeric 锚的区分力来自语境约束，不是值本身。推论：任何"加锚提天花板"的改写，先做带/不带语境的受控对照再落文（M5 教训：落文前必须受控测量）。
6. **M1 的 coverage 判据必须正交于 judge（2026-12-02 修正）**：coverage = "机械层能从 T 确定性产出 hit/miss"的判定数 / 440，**不**含"与 judge_hit 一致"。judge 是被测对象（autonomous-reliability 已证可疑样本 FP 率 ~0.58），拿它的一致性当可判定判据 = 循环论证 + 会低估机械层价值（恰恰在 judge 错的那些判定上，机械层给出确定 miss 却因"不一致"被标不可判）。机械判定 vs judge 的分歧单列为诊断信号（潜在 judge 错），不算进 coverage。验收 M1 数字时以此为准：数字偏低先查 sub 是否收到此修正（steer 可能 missed）。

## 任务表
| 任务 | 依赖 | 读行 | 写行 | commits | 载体 |
|------|------|------|------|---------|------|
| M1 gold 特征分解 + 5 类覆盖率（44 节点 × 440 判定）✅ 完（v2 修 numeric 千分位 bug 后重算） | 无 | 440 判定 + gold tree.md + 10 run json | feature-coverage.json(.md/.v1.json) | 0ac0ab3df | sub-27b |
| M2 判别特征代数完备性论证 ✅ 完（含两源交叉验证） | 无 | 本 decomp | feature-algebra.md | 已入库 | 判断-Lead |
| M3 cascade 设计（最优切分）✅ 完 | M1+环外校验 | feature-coverage.json + ring-check-m1.md | cascade-strategy.md | feeff40fb+ | 判断-Lead |
| M4 排除/归约清单 ✅ 完 | M1+M3 | feature-coverage.json + ring-check-m1.md | exclusion-list.md | 同上 | 判断-Lead |
| M5 gold 改写建议（C 类 → B/A）✅ 完 | M1 | feature-coverage.json (C 类 residual) | gold-rewrite.md | 同上 | 判断-Lead |
| judge rubric v6 全量重判 ✅ 完 12-02 (b7106ec70; 追加"定量锚一致性"条款) | 双向归因(任务6) | oood-probe 10 run + v5 判定 + l2-attribution 节点类别 | rubric-v6/*.json + rejudge_rubric_v6.py | b7106ec70 | bash-batch |
| judge 解码噪声底测量 ✅ 完（10 样本×3 重判；temperature=0 下 20% flaky，2/10 均 2:1 分裂且多数票与 v5 原判定相反；抖动集中于"部分在场"类语义模糊节点 N-1.3.1/N-0 → 与"形式约束稳定/存在约束不稳"框架吻合） | v6 重判 | v5 判定采样 + 8787 | judge-noise-floor.json | f563d0d11 | sub-27b（deleg_dea72ace） |
| v6 vs v5 翻转矩阵分析 ✅ 完 12-02 (b7106ec70; judge_error 翻转 69%/rule_narrow 0% 误伤/反向 22 条 0/22 保持; 总覆盖率 66%→48% 待 T1 锚定) | 上两项 | rubric-v6/*.json + v5 + noise-floor | rubric-v6-analysis.json/.md + analyze_rubric_v6.py | b7106ec70 | 脚本-Lead |

## M1 实测结果（v2，2026-12-02）
- 机械天花板 419/440 = 95.2%（对 literal 锚点宽度稳健 ±2pp）；per-class 可判定 literal 410 / numeric 40 / symbolic 20 / arithmetic 0 / structural 0（后两者 = 本 bed 盲区非反证）。
- A/B/C = 9/24/11；第 6 类（pattern/sequence）44 节点 0 激活 → 不必要（feature-algebra 预判兑现）。
- 诊断（不计 coverage）：机械 vs judge 分歧 114（27.2%），judge=hit/mech=miss 89（judge 过度命中候选，M4 高价值信号）/ 反向 25。
- v1→v2 修正：numeric 谓词千分位/货币符号归一 + per_node mech_hit 计数修复，剔除 8 条机械层漏判伪分歧（97→89）；天花板不变。核验脚本 scratch/m1_verify_v2.py 15/15 过。

## 下一步
M1 ✅（v2 修 numeric 千分位 bug + 核验 15/15）、M2 ✅（feature-algebra.md 两源交叉验证）、环外校验 ✅（ring-check-m1.md 双源 3 节点）、M3/M4/M5 ✅（cascade-strategy.md / exclusion-list.md / gold-rewrite.md，均判断-Lead 完成）。

**goal 主体闭合**。剩余 = 执行层落地（不再是设计）：
1. ~~**L2 全量分歧归因**~~ [✅ 已完成 2026-12-02：l2-attribution.md，89 条全量实测三分类 17/39/33（规则太窄/judge真错/部分在场），原二分 30/59 漏掉"部分在场"整类；judge 校准信号集 39+33 条已产出给 autonomous-reliability。ego-browser ChatGPT 16 节点单源 + 双源 3 节点]
2. ~~**L1 扩规则**~~ [✅ 已完成 2026-12-02 v3：4 节点加 10 条 any_of（N-1.1.2/N-5/N-3.2.9.2/N-3.1.3），每条 grep 验证 + evidence_run 标注，只加不减。吸收 19 条 JH/MM（89→70），机械 hit 214→233。天花板不变 419/440=95.2%（扩规则只把 miss→hit，在 decidable 内部）]
3. ~~**"关键数值在场"第二道门**~~ [✅ 已完成 2026-12-02 v3：base==hit 且纯靠非定量 literal 达成（无关键数值锚在场）→ 降级 partial。只动 hit 不动 miss。实测降级 6 条（全 N-3.1，缺 40% 锚），judge 原判 hit 3 / miss 3，有效性 50%]
4. ~~**M5 改写进 gold**~~ [✅ 受控测量完 2026-12-02，**负结果，决策=不落文 tree.md**（m5-landed-measure.json + m5_land_measure.py，sub deleg_108f3704）。主变体（锚无 context，任务书字面）天花板 95.2%→95.2% 不动——锚值 2 在 6 条输出里被无关语境（'2 bytes'/'FP16=2'）误命中，锚恒在场无区分力。敏感性探针（锚加算术强度语境）+1.4pp（425/440），但 6 条全转 miss 且 6/6 是"说了机制没报数字"的压缩型回答（5/6 judge 原判 hit）→ 真信号与压缩惩罚不可分离。**落文决策：不带语境锚=零收益无落文价值；带语境锚=+1.4pp 全部落在压缩惩罚候选上，落文=把压缩惩罚写进 gold，与 OOS 线独立发现（压缩是 D 的特征非缺陷，机械层不应惩罚压缩型回答）同向冲突。+1.4pp 收益 < 引入偏差代价 → 显式处置：M5 对 N-3.2.8.2 不落文。剩余 15 条 inconc（N-3.2.8.3×5/N-5.2×10）未测，但同型（数值真缺席），预期同结论。"锚语境化"设计降级为候选任务（ROI 低：上限 +1.4pp 且全落压缩惩罚候选），不排期。**]
5. ~~**M2 反哺**~~ [✅ 已完成：feature-algebra.md 第 115 行"反向判别特征（M5 回写）"已补进代数定义（literal 禁止模式 + numeric 排除区间，谓词单极性→双极性，不增新类）]
6. ~~**反向 22 条 L2 归因**~~ [✅ 已完成 2026-12-02：reverse-22-detail.json（明细复算，22 条全 judge=miss 独立对照原始数据核验）+ reverse-22-attribution.md（Lead 逐条复判：22 条全 mech FP，judge FN=0——修正 sub 初判的 18/1/3；judge reason 全部具体扎实，未走 ChatGPT，方法决策已记录）。**双向合并结论**：judge 命中判据=方向/概念一致性，缺"gold 定量值/结构在场"闸；正向 89 偏松 + 反向 22 偏严但正确。新发现：机械层 literal 也系统性偏松（94 snippet 42 个≤4字符），与 judge 偏松镜像，改进方向=literal 加机制/数值锚约束]
7. ~~**A/B/C 判据修订**~~ [✅ 已完成 2026-12-02 v3：residual 只计"缺席时不可判"部分。C 类 11→4（②档 3 节点 + ③档 4 节点升 B，①档 4 节点保留窄因果核）。A 9 不变，B 24→31]

## L1 v3 实测结果（2026-12-02，commit 0333d10bd）
- 三改动全确定性 Python，零 LLM 参与真值判定；v2 baseline 精确复算（419/214/305/114/89/25）后叠加。
- **天花板结构性未上移**：v2 419/440=95.2% → v3 419/440=95.2%（持平）。瓶颈 = 21 条 numeric-absent inconclusive（N-3.2.8.2×6 / N-3.2.8.3×5 / N-5.2×10），gold 数值在 OOD 输出里真缺席，规则扩宽救不了。
- **提精度**：机械 hit 214→227（+6 partial），与 judge 分歧 114→92，JH/MM 89→70。
- 产出：feature-coverage-v3.json/.md + verify_v3.py（21/21 核验）+ v3_rules.json（canonical D/D3，供 verify 独立复算）。

## M5 对 M1/M2 的回写（2026-12-02）
- M1 的 A/B/C 判据偏严：把"在场时的解释性残差"算进了 C 类 → 修订判据后 C 从 11 缩到 ~3-5（gold-rewrite.md §注意事项4）。
- M2 代数需补反向判别特征：literal 的"禁止模式"隐含了反向语义，但 numeric 的反向谓词（值在场→miss，如 N-3.2.6.2 的通用系数 1.2-1.5 在场=确定 miss）需显式定义（gold-rewrite.md §N-3.2.6.2）。
