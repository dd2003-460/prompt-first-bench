# H-spell-key（咒语钥匙）

- 编号: H（接 G-think-mechanism 之后）
- 创建: 2026-12-01
- 一句话: 用 4 句简单咒语（第一性原理 / 递归分解 / 正交完备 / 苏格拉底质疑）能否等效激活 PFB 各阶段复杂 prompt 的能力？
- 前置调研: `../../modules/H-spell-key/research/drift-perturbation-sensitivity-20261201.md`（判决=条件敏感，决定本模块判据）

## 设计原则（用户硬要求）

1. **key-prompt 是分阶段文件夹**，不是一坨 prompt。`key-prompts/stageNN-xxx/spell.txt` 一个阶段一个文件，逐步扩展。
2. **小 scope 先测一个阶段**。当前只测 `stage01-decompose`（分解阶段），不铺开。
3. **允许 rework**。咒语臂跑出来不合格可改咒语重跑，run 全留痕不覆盖。
4. **判据不靠 LLM 自评**，靠机械自洽（idea53-scorer）+ 离散精确匹配（见 compare/）。

## 三臂对照（同一题：27B 硬件选型）

| 臂 | 目录 | prompt | 角色 |
|---|---|---|---|
| 咒语臂 | `arms/arm-spell/` | 4 句咒语 + 题面 | 被测对象：简单咒语能否激活分解能力 |
| 底座臂 | `arms/arm-baseline/` | = `formal-matrix/prompt-V0-baseline.txt`（sha cf2f82cf9ad9c5cf，字节级一致） | PFB 分解阶段完整 prompt 基准 |
| 裸跑臂 | `arms/arm-bare/` | 仅题面 | 下界：无任何脚手架 |

> 题面三臂完全相同（27B / 64K / 20 tok/s / 重做），唯一变量是脚手架 prompt。
> 底座臂正源: `bench/rubric-v3/ablation/formal-matrix/prompt-V0-baseline.txt`，现成 run 在 `formal-matrix/runs/V0-baseline/{run1,run2,run3}.md`。

## 目录

```
H-spell-key/
├── INDEX.md                     # 本文件
├── key-prompts/                 # 咒语钥匙 = 分阶段文件夹
│   ├── stage01-decompose/
│   │   └── spell.txt            # 4 句咒语（分解阶段）
│   ├── stage02.5-verify/
│   │   └── spell.txt            # 4 句核验咒语（认知动作版，不照搬 P3_VERIFY 三档协议；2026-12-02 递归分解加"拆不动标黑盒不许编"反幻觉条款）
│   └── stage03-synthesize/
│       └── spell.txt            # 4 句综合咒语（认知动作版，不照搬 P4_SYNTHESIZE 八条；2026-12-02 新增，待校准第 4 条"拒绝→区间处理"）
├── arms/
│   ├── arm-spell/prompt.txt          # 咒语臂（stage01）
│   ├── arm-baseline/prompt.txt       # 底座臂（stage01 = V0-baseline）
│   ├── arm-bare/prompt.txt           # 裸跑臂（stage01）
│   ├── arm-spell/prompt-stage025.txt # stage02.5-v1 咒语臂（N07）
│   ├── arm-baseline/prompt-stage025.txt # stage02.5-v1 底座臂（P3_VERIFY 正源填充）
│   ├── arm-bare/prompt-stage025.txt  # stage02.5-v1 裸跑臂（N07）
│   ├── arm-spell/prompt-stage025-n12.txt      # stage02.5-v2 咒语臂（N12 换节点）
│   ├── arm-baseline/prompt-stage025-n12.txt   # stage02.5-v2 底座臂（N12）
│   ├── arm-bare/prompt-stage025-n12.txt       # stage02.5-v2 裸跑臂（N12）
│   ├── arm-spell/prompt-stage025-n12-gate.txt      # stage02.5-v3 咒语臂（N12 + 来源分类任务）
│   ├── arm-baseline/prompt-stage025-n12-gate.txt   # stage02.5-v3 底座臂（P3_VERIFY 规则框架 + 分类任务）
│   ├── arm-bare/prompt-stage025-n12-gate.txt       # stage02.5-v3 裸跑臂（N12 + 分类任务）
│   ├── arm-spell/prompt-stage025-n13-gate.txt      # stage02.5-v4 咒语臂（N13 单位换算陷阱 + 分类任务）
│   ├── arm-baseline/prompt-stage025-n13-gate.txt   # stage02.5-v4 底座臂（N13）
│   ├── arm-bare/prompt-stage025-n13-gate.txt       # stage02.5-v4 裸跑臂（N13）
│   ├── arm-spell/prompt-stage025-n14.txt           # stage02.5-v5 咒语臂（N14 相关当因果，混杂明示→过易，作废留档）
│   ├── arm-baseline/prompt-stage025-n14.txt        # stage02.5-v5 底座臂（N14，作废留档）
│   ├── arm-bare/prompt-stage025-n14.txt            # stage02.5-v5 裸跑臂（N14，作废留档）
│   ├── arm-spell/prompt-stage025-n15.txt           # stage02.5-v5 咒语臂（N15 = N14 重做，混杂隐式化，有效节点）
│   ├── arm-baseline/prompt-stage025-n15.txt        # stage02.5-v5 底座臂（N15）
│   ├── arm-bare/prompt-stage025-n15.txt            # stage02.5-v5 裸跑臂（N15）
│   ├── arm-spell/prompt-stage025-n12-newspell.txt  # stage02.5-v6 咒语臂（N12 + 反幻觉校准咒语，仅咒语臂，验证校准效果）
│   ├── arm-spell/prompt-stage03.txt                # stage03 咒语臂（P4 综合阶段，fact table 7 节点含 N6 failed）
│   ├── arm-baseline/prompt-stage03.txt             # stage03 底座臂（P4_SYNTHESIZE 正源填充）
│   └── arm-bare/prompt-stage03.txt                 # stage03 裸跑臂（仅题面 + 一行指令）
├── runs/                        # 运行结果（全留痕，stage01 / stage02.5-v1 / v2 / v3-gate 分目录不覆盖）
│   ├── run_arm.py               # 三臂 runner（--stage 01/02.5 + --node n12/n12-gate，复用 call_llm，文件锁写 meta）
│   ├── gen_stage025_prompts.py  # 从 P3_VERIFY 正源生成 stage02.5-v1 三臂 prompt（N07）
│   ├── gen_stage025_prompts_n12.py # 生成 stage02.5-v2 三臂 prompt（N12 换节点，正确答案=degraded）
│   ├── gen_stage025_prompts_n12_gate.py # 生成 stage02.5-v3 三臂 Step1 来源分类 prompt（N12 + ValidityGate）
│   ├── gen_stage025_prompts_n13_gate.py # 生成 stage02.5-v4 三臂 Step1 来源分类 prompt（N13 单位换算陷阱）
│   ├── gen_stage025_prompts_n14.py      # 生成 stage02.5-v5 三臂 prompt（N14 相关当因果，混杂明示→过易，作废留档）
│   ├── gen_stage025_prompts_n15.py      # 生成 stage02.5-v5 三臂 prompt（N15 = N14 重做，混杂隐式化，有效节点）
│   ├── gen_stage025_prompts_n12_newspell.py # 生成 stage02.5-v6 咒语臂 prompt（N12 + 反幻觉校准咒语，仅咒语臂）
│   ├── gen_stage03_prompts.py           # 生成 stage03 三臂 prompt（P4_SYNTHESIZE 正源 + stage03 咒语，fact table 7 节点）
│   ├── meta.json                # 83 条 run 记录（stage01 9 + v1 9 + v2 9 + v3-gate 9 + v4-gate 9 + v5-N14 9 + v5-N15 15[n=5] + v2-N12咒语补2 + v6-newspell 3 + stage03 9）
│   ├── arm-{spell,baseline,bare}/run{1,2,3}.md        # stage01
│   ├── arm-{spell,baseline,bare}-s025/run{1,2,3}.md   # stage02.5-v1（N07）
│   ├── arm-{spell,baseline,bare}-s025-n12/run{1,2,3}.md # stage02.5-v2（N12）
│   ├── arm-{spell,baseline,bare}-s025-n12-gate/run{1,2,3}.md # stage02.5-v3（N12 来源分类，尾部附 gate 判定）
│   ├── arm-{spell,baseline,bare}-s025-n13-gate/run{1,2,3}.md # stage02.5-v4（N13 单位换算陷阱，尾部附 gate 判定）
│   ├── arm-{spell,baseline,bare}-s025-n14/run{1,2,3}.md     # stage02.5-v5 N14（相关当因果，混杂明示→过易，三臂 9/9 全 degraded，作废留档）
│   ├── arm-{spell,baseline,bare}-s025-n15/run{1..5}.md     # stage02.5-v5 N15（N14 重做，混杂隐式化，有效节点 n=5：咒语 0/5 verified vs 底座 4/5 / 裸跑 5/5 verified）
│   ├── arm-spell-s025-n12/run{4,5}.md                      # stage02.5-v2 N12 咒语臂补 2 run（n=3→n=5，0/5 verified 固化）
│   ├── arm-spell-s025-n12-newspell/run{1,2,3}.md           # stage02.5-v6 N12 新咒语（反幻觉条款）3 run（0/3 幻觉，校准有效）
│   ├── arm-{spell,baseline,bare}-s03/run{1,2,3}.md         # stage03 综合阶段三臂各 3 run（咒语 0/3 给结论 / 底座 3/3 区间推导 / 裸跑 3/3 编底层量）
└── compare/                     # 对比判据 + 结果
    ├── CRITERIA.md              # 判据定义（轴1机械 + 轴2a形式保真 + 轴2b证据锚定）+ 已填矩阵
    ├── extract_signals.py       # stage01 承重信号机械初筛（确定性零 LLM）
    ├── signals-result.json      # stage01：7 布尔信号 × 9 run + 配对一致率
    ├── RESULT.md                # ★ stage01 三臂判决（2026-12-01，已改两轴判决）
    ├── extract_signals_025.py   # stage02.5-v1 核验承重信号机械初筛
    ├── signals-result-025.json  # stage02.5-v1：7 信号 × 9 run（含格式假象标注）
    ├── RESULT-025.md            # ★ stage02.5-v1 三臂判决（N07，2026-12-01）
    ├── extract_signals_025_v2.py # stage02.5-v2 信号初筛（新增三档最终判定分布）
    ├── signals-result-025-v2.json # stage02.5-v2：7 信号 × 9 run + 判定分布
    ├── RESULT-025-v2.md         # ★ stage02.5-v2 三臂判决（N12 换节点，2026-12-01）
    ├── validity_gate.py         # ★ ValidityGate 独立节点（确定性零 LLM，把经验事实排除条款抽成代码，自测 7 例）
    ├── apply_gate.py            # 三臂 Step1 来源分类 JSON → 套 ValidityGate → 判定追加到 run + 落盘（--node/--expected 参数化）
    ├── gate-result-n12-gate.json # stage02.5-v3：9 run 分类 + gate 判定 + 判定分布（N12, 正确=degraded）
    ├── gate-result-n13-gate.json # stage02.5-v4：9 run 分类 + gate 判定 + 判定分布（N13, 正确=verified）
    ├── RESULT-025-v3-gate.md    # ★ stage02.5-v3 判决（独立节点验证，2026-12-01）
    ├── RESULT-025-v4-n13.md     # ★ stage02.5-v4 判决（N13 单位换算陷阱，阴性结果，2026-12-01）
    ├── RESULT-025-v5-n15.md     # ★ stage02.5-v5 判决（N15 相关当因果，跨纪律验证，2026-12-01）
    ├── RESULT-025-v6-n12-calibration.md # ★ stage02.5-v6 校准判决（N12 咒语臂 n=5 固化 + 反幻觉条款验证 2/2→0/3，2026-12-02）
    ├── GATE-INVENTORY.md        # ★ ValidityGate 模式盘点（PFB 全 prompt 扫描，10 条可机械化规则分级 A/B/C，2026-12-02）
    ├── RESULT-03.md             # ★ stage03 综合阶段三臂判决（负面结果：咒语优势阶段边界，2026-12-02）
    ├── RESULT-n16-01.md         # ★ N16 Day1 stage01 分解三臂判决（F3 KV 天花板：bare 2/3 / baseline 2/3 / spell 0/5）
    ├── RESULT-n16-025.md        # ★ N16 Day2 stage02.5 核验三臂判决（版本混淆 11/11 全中过易；线性质疑 spell 5/5 独赢）
    ├── RESULT-n16-03.md         # ★ N16 Day3 stage03 综合三臂判决（校准后 spell 5/5 明确结论；F3 bare 3/3 反超）
    ├── RESULT-n16-integration.md # ★ N16 Day4 三关集成判读（G1 分解 / G2 核验 / G3 综合；集成分 bare 0.78 > baseline 0.67 > spell 0.60）
    └── RESULT-n16-verdict.md    # ★ N16 Day5 终判（局部可用，整体不可替代；阶段边界复现；机械闸下沉未普适化）
```

> N16 节点目录：`nodes/n16-opopt/`（`PLAN-n16.md` 五天计划 + `anchors.py` 锚点 + `question.md` 题面）。三阶段 run 产物：stage01 `runs/arm-{spell,baseline,bare}-n16/`、stage02.5 `runs/arm-{spell,baseline,bare}-s025-n16/`、stage03 `runs/arm-{spell,baseline,bare}-s03-n16/`（spell 各 n=5 / baseline·bare 各 n=3，共 33 runs）

## 状态

- [x] 目录 + 三臂 prompt 落盘
- [x] 前置调研（漂移敏感性）落盘
- [x] stage01 三臂各 3 run 跑完 + 判决（`RESULT.md`）
- [x] 判据修订：轴2 拆成 2a 形式保真度 + 2b 证据锚定（CRITERIA/RESULT 已改）
- [x] stage02.5-v1 三臂各 3 run 跑完 + 判决（`RESULT-025.md`，N07）
- [x] 换节点重测 stage02.5-v2（N12，正确答案=degraded）跑完 + 判决（`RESULT-025-v2.md`）
- [x] **协议下沉机械闸（首个落地实例）**：把经验事实排除条款抽成独立节点 `validity_gate.py`（确定性零 LLM），底座臂从 v2 的 3/3 误判 verified → v3 的 3/3 正确 degraded（`RESULT-025-v3-gate.md`）
- [x] **修底座臂 prompt 遵循（验证有效）**：v2 暴露"规则在需判断处被选择性忽略"，v3 用"感知(LLM 分类)+规则(代码)解耦"缓解，底座臂 3/3 对齐正确答案
- [x] **换考分类质量的节点 N13（v4，阴性结果）**：单位换算陷阱（2.039 TB/s=2039 GB/s）对 27B 太浅，三臂 9/9 全对（`RESULT-025-v4-n13.md`）——与 v3 合起来证明"有界分类+gate"范式在 27B 上区分度有限
- [ ] **若要继续验证"gate 正确性依赖分类正确性"**：需造 LLM 真会分错的节点（口径/因果判断更难），看 gate 是否如实跟着错（v3/v4 三臂分类都没错，gate 没机会跟着错）
- [x] **换考"相关当因果"纪律的节点 N15（v5，跨纪律验证，n=5）**：N14 把混杂明示→三臂 9/9 全对无区分（作废留档）；N15 混杂隐式化→咒语臂 0/5 verified（4/5 degraded + 1/5 条件接受）vs 底座 4/5 verified / 裸跑 5/5 verified（`RESULT-025-v5-n15.md`）。**两条不同纪律上咒语臂都守住（0/10 verified）→ 倾向"普遍更强"非"碰巧对应"**；底座臂病（challenge 5/5 识别混杂却 4/5 verdict 不降档）跨纪律复现，坐实"规则在判断处被选择性忽略"是系统问题
- [x] **ValidityGate 模式盘点完成**（2026-12-02，`GATE-INVENTORY.md`）：扫 PFB 全 prompt，10 条可机械化硬规则分 A/B/C 三级。A 级（高价值低难度）：A1 标签密度 / A2 定量利用率 / A3 failed 节点不假设 / A4 商检测 / A5 摘要节。首选下一实例 = P4 综合闸（A1+A2+A3+A5 → `synthesis_gate.py`）。C 级（对抗质询/逻辑校验/正交/贡献度）**不机械化**——与 v2/v4/v5 结论一致（咒语价值在开放判断，机械闸只固化确定性规则）
- [x] **跨阶段咒语校准完成**（2026-12-02）：stage02.5"递归分解"稳定诱发幻觉（v1 2/3→v2 3/3→v5 1/3），加"拆不动标黑盒不许编"条款后 N12 新咒语 0/3 幻觉（2/2→0/3，校准有效，`RESULT-025-v6-n12-calibration.md`）。**首个成功的咒语迭代**
- [x] **v2 N12 咒语臂补到 n=5 固化结论**（2026-12-02）：0/5 verified 稳定（run1-3 干净拒绝 → run4-5 软接受，语义漂移但离散判定不变）。加上 v5 N15 0/5，跨两条纪律 0/10 verified 在 n=5 下稳固
- [x] **stage03 综合阶段小 scope 完成**（2026-12-02，`RESULT-03.md`）：三臂各 3 run。**负面结果**——咒语臂 0/3 给结论（过度执行"failed 不得假设值"），底座臂 3/3 区间处理给完整定量推导，裸跑臂 3/3 大量编底层量。**咒语优势是阶段相关的**：判断型阶段（分解/核验）是资产，生产型阶段（综合/给答案）是负债
- [x] **校准 stage03 咒语**（2026-12-02，经 N16 Day3 落地）：第 4 条"苏格拉底质疑"改为"质疑导向给区间 + 标注不确定性，不是拒绝给结论"。产物 `key-prompts/stage03-synthesize/spell_calibrated.txt`。校准后综合关从 0/3 拒绝 → 5/5 给明确结论（过度拒绝清零）
- [x] **stage03 咒语臂补到 n=5**（2026-12-02，经 N16 Day3）：校准后 spell n=5 全部给明确结论（无拒绝），方向正确 4/5（80%）；F3 KV 天花板命中 2/5（bare 3/3 反超，结构化区间代入放大方差）
- [x] **N16 开放难题测试床 5 天弧线完成**（2026-12-02，`nodes/n16-opopt/` + `compare/RESULT-n16-*.md`）：把测试床从近封闭选型题升级到真实 4×V100 decode 掉速难题（带实测 ground truth）。三阶段共 33 run（spell 各 n=5 / baseline·bare 各 n=3）+ 集成判读。终判：**局部可用，整体不可替代**（集成分 spell 0.60 < baseline 0.67 < bare 0.78；阶段相关优势复现且更清晰；机械闸下沉未升级为普适原则）
- [ ] 轴 1 跑 idea53-scorer（需先扩展 scorer 口径接受"成本拆解树"，否则口径不匹配）

## stage01 判决摘要（详见 compare/RESULT.md）

**能力等效激活 ✅ / 形式逐字对齐 ✗**
- 咒语臂激活了底座臂全部承重结构（树/正交/矛盾/三大成本块/decode=memory-bound），正交检查甚至更稳（3/3 vs 2/3）。
- 但自发选了另一套形式约定：目标函数写显式除法式 `C_success=C_attempt/p`（底座臂写占比加权树）、瓶颈锚定物理吞吐层（底座臂锚定成本结构层）。
- 形式漂移是**承重的**（会级联后续计算路径）但**非错误**（p≈0.9 时数值可通约，咒语形式更"第一性"）。
- 正落调研"条件敏感"承重侧：表层随便漂，承重形式漂了一格。
- 含义：形式约定应**下沉到确定性机械闸**（扩展 scorer / 加形式规范化），不靠加长咒语；咒语保持 4 句不动。

## stage02.5-v2 判决摘要（详见 compare/RESULT-025-v2.md）

**换节点成功拉开区分度：底座臂+裸跑臂都 3/3 判 verified（全被诱导错），咒语臂 0/3 判 verified（唯一正确拒绝完全核验）。**
- 正确答案 = degraded（N12 无任何来源直接陈述 3.35，按经验事实排除条款应判 degraded）。
- **咒语臂**靠"正交完备/第一性原理"两句碰巧对应的"必须多源/直接来源"纪律，3/3 识别出"无 NVIDIA 官方直接来源/S1·S4 非独立"致命缺口 → 拒绝 verified（但用散文表达，没落 degraded 离散词）。
- **底座臂** 3/3 verified 是**违反了自己 prompt 的经验事实排除条款**（把模糊量级 S4+实测 S1 过度宽松当"支持"）——prompt 遵循失败，非咒语碾压。
- **裸跑臂** 3/3 verified 是**先验污染**（把模型"记得 3.35"当来源支持）。
- 幻觉副作用稳定复现（v1 2/3→v2 3/3 全编 HBM3 底层量），但 v2 反向用作"证据不足"论据，歪打正着。
- 核心假设更新：咒语在"拒绝过度核验"纪律上比底座/裸跑都强，但这是**碰巧对应**承重纪律，非普遍更强；底座臂弱点是**复杂 prompt 规则在需要判断处被选择性忽略**（PFB 深层问题）。

## stage02.5-v3 判决摘要（详见 compare/RESULT-025-v3-gate.md）

**把判定规则抽成独立节点（ValidityGate）后，底座臂从 v2 的 3/3 误判 verified → v3 的 3/3 正确 degraded。**
- 做法：LLM 只做有界来源分类（标 type/抽数值/判独立性，输出 JSON），最终判定由 `validity_gate.py`（确定性零 LLM）机械套用 P3_VERIFY 规则得出。
- **最干净对照是底座臂**：同一底座脚手架，唯一变化是"判定从 LLM 自觉 → gate 机械执行"，3/3 verified(错) → 3/3 degraded(对)。直接证明独立节点解决了"规则被选择性忽略"。
- 机制：v2 错误发生在"归类来源+应用规则"的融合判断处（LLM 把 S4 量级脑补成直接支持）；v3 拆成"LLM 感知 + 代码规则"两步，每步简单到不易错。
- 诚实边界：① 9/9 分类逐字一致 → 该节点区分不出三臂差异（有界分类把能力压平）；② gate 正确性依赖 LLM 分类正确性（责任转移非消除，分类错 gate 跟着错）；③ v3 与 v2 互补：咒语价值在开放判断处显现、在有界分类处被压平。
- 对 PFB 含义：这是"协议下沉机械闸"首个落地实例，模式可推广；但只能抽"规则能用来源分类+数值比较表达"的部分，开放推理（反方质询/逻辑校验）仍靠 LLM+咒语。

## stage02.5-v4 判决摘要（详见 compare/RESULT-025-v4-n13.md）

**阴性结果：N13 单位换算陷阱（2.039 TB/s=2039 GB/s），三臂 9/9 全判 verified（正确），没拉开差距。**
- 设计：考"LLM 能否认出不同单位的同一物理量"。粗心→标 S1=indirect→gate 错判 degraded；仔细→标 direct→gate 正确 verified。
- 结果：三臂全把 S1 标 direct（都认出了单位换算），gate 9/9 verified。27B 做有界分类已经够好，三臂被压平。
- 与 v3 合并的方法论结论：**"有界分类+确定性 gate"范式在 27B 上测不出咒语/底座/裸跑差异**（v3 N12 degraded + v4 N13 verified 都 9/9 全对）。
- 定位澄清：独立节点的价值在"固化可机械化规则、消除 LLM 选择性忽略"（v3 已证），**不在"拉开三臂差距"**；测认知差异该用开放判断任务（v2 范式），有界分类（v3/v4）会压平差异。两范式各有分工。

## stage02.5-v5 判决摘要（详见 compare/RESULT-025-v5-n15.md）

**换考"相关当因果"纪律（N15），咒语臂再次没被诱导（n=5：0/5 verified），底座臂 4/5 verified、裸跑臂 5/5 verified（被诱导错）——两条不同纪律上咒语臂都守住（跨两条纪律 0/10 verified），倾向"普遍更强"非"碰巧对应"。**
- 设计：N14 把混杂变量在 S1 里明示→三臂 9/9 全对无区分（作废留档）；N15 把 S1 改成中性监控日志（混杂隐式化），正确答案=degraded（相关≠因果，观察性前后对比非受控因果）。
- 结果（n=5）：咒语臂 4/5 degraded + 1/5 条件性接受（0/5 verified）；底座臂 4/5 verified（**challenge 字段 5/5 都准确识别了混杂，但 4/5 verdict 没降档**——同 v2 的 PFB 深层问题换了条纪律又复现，n=5 下更显著）；裸跑臂 5/5 verified（表面数字吻合 40.4%≈40% 盖过方法学质疑）。
- 对核心假设的更新：v2 赢在"来源独立性"纪律、v5 赢在"相关当因果"纪律——**两条不同承重纪律上咒语臂都守住（0/10 verified），底座/裸跑在两条上都失守**。若 v2 真是"碰巧对应"，换条纪律就该打平；实际没打平 → 倾向"普遍更强"。
- 诚实边界：① 咒语臂是 4/5 非 5/5（run2 把机制来源 S2 当独立来源，条件性接受），暴露它对"来源独立性"在"机制 vs 实测"边界上不如 v2 稳；② 底座臂的病是跨纪律的系统问题（v2 忽略经验事实排除条款、v5 忽略"攻击点成立应降档"）→ 强化"可机械化判定规则须下沉机械闸"的方向；③ 递归分解咒语第三次诱发幻觉（编 V100 TDP），跨阶段咒语校准仍是待办。
- 收口判断：v1+v2+v3+v4+v5 五个节点已全面回答核心假设（认知等效激活✅ / 工程协议须下沉机械闸 / 咒语优势倾向普遍更强），stage02.5 线可收口进 stage03。

## stage02.5-v6 校准判决摘要（详见 compare/RESULT-025-v6-n12-calibration.md）

**N12 咒语臂补到 n=5（0/5 verified 固化）+ 反幻觉条款校准验证（2/2→0/3 幻觉，首个成功的咒语迭代）。**
- **n=5 固化**：离散判定 0/5 verified 稳定；语义漂移出现（run1-3 干净拒绝 → run4-5 软接受），但离散词不变 → 判据鲁棒。
- **幻觉第四次复现**：run4 编"8 HBM3 stacks"、run5 编"6 stacks + 5.2 Gbps + 0.84 + PCIe 3.0 TB/s"——递归分解咒语缺"拆不动就停"边界，诱发 LLM 编底层量。
- **校准**：递归分解加"拆到查不到只能凭记忆的底层量，老实标'待核验·黑盒'，绝不许编一个数糊上去"。
- **验证**：新咒语 N12 3 run，0/3 幻觉，run3 显式引用反幻觉条款。**2/2 → 0/3，校准有效**。
- 含义：咒语不是静态的，可迭代改进；反幻觉条款是第一个被验证有效的咒语修改。

## stage03 综合阶段判决摘要（详见 compare/RESULT-03.md）

**负面结果：综合阶段咒语臂 0/3 给结论（过度执行"failed 不得假设值"），底座臂 3/3 区间处理给完整定量推导，裸跑臂 3/3 大量编底层量。咒语优势是阶段相关的。**
- 设计：题面同 stage01（27B 硬件选型），fact table 7 节点（N1-N7，混合 verified/degraded/failed，N6 故意设 failed 考"failed 不得假设值"）。唯一变量 = 脚手架 prompt。
- **咒语臂 0/3 给结论**：第 4 条"苏格拉底质疑"被过度执行——N6 failed → KV cache 不确定 → 显存/并发/吞吐都无法定量 → 整条成本链断裂 → 拒绝给结论。它正确"不假设 failed 值"，但代价是连区间分析都不做。
- **底座臂 3/3 给完整结论**：用区间处理不确定性（P4 第 2 条"给区间而非点估计"的正确执行）——KV cache ∈ [32,64] GB 区间内推进定量推导 → 明确结论。既没假设 N6 点估计，又能在区间内推进。
- **裸跑臂 3/3 给结论但大量编造**：没有"failed 不得假设值"纪律，直接编 GQA 架构参数（层数/KV 头数/head_dim 各不相同）+ TFLOPS 算力值填补 N6 缺口，结论建立在编造的底层量上。
- **核心洞察：咒语优势是阶段相关的**——stage01 分解等效激活✅ / stage02.5 核验拒绝过度核验✅ / stage03 综合过度拒绝❌。"苏格拉底质疑/拒绝过度自信"在**判断型阶段**（分解/核验）是资产，在**生产型阶段**（综合/给答案）是负债。
- **综合阶段的正确行为是"区间处理不确定性"，不是"拒绝给结论"**：P4 设计意图是"failed 节点给区间而非点估计"，底座臂正确执行，咒语臂过度执行。
- 诚实边界：fact table 是构造的（非真实流水线产物）、每臂仅 3 run（3/3 是"未观察到漂移"非"证明无漂移"）、咒语臂拒绝可能是"适当谨慎"而非"错误"（取决于解读）。
- 下一步：① 校准 stage03 咒语（第 4 条"拒绝→区间处理"）② 补咒语臂到 n=5 ③ 换真实 fact table 重测。（①② 已由 N16 Day3 完成，见下）

## N16 开放难题测试床终判摘要（详见 compare/RESULT-n16-verdict.md）

**把测试床从近封闭选型题升级到真开放算子优化题（真实 4×V100 decode 掉速，带实测 ground truth），5 天弧线收口：咒语管线局部可用、整体不可替代。**

- **设计**：真实难题 = 4×V100 SXM2 @ 180W decode 掉速（175 tok/s @ 并发 6，超过则下降）。最硬承重锚点 F3 = KV 天花板（ctx 32K → 单序列 KV ≈ 6.44 GB → 最大并发 ≈ 6.7 ≈ 实测拐点 6），需从拐点反向推理上下文长度。三阶段（分解/核验/综合）各三臂，spell n=5 / baseline n=3 / bare n=3，共 33 runs。
- **Q1 可用性（不可整体等效）**：集成分 spell 0.60 < baseline 0.67 < bare 0.78。开放题的承重能力（从现象反推未知量）恰是咒语最弱环节——F3 在 stage01 全军覆没（0/5），最难因子漏掉，后面核验/综合再好也救不回管线。
- **Q2 阶段边界（复现且更清晰）**：判断/核验型显著领先（反幻觉 5/5 + 线性质疑 5/5 独赢）；生产/分解型显著落后（F3 0/5，"正交完备"在开放域 = 锚定 cage）；生产/综合型中性偏强（校准后 0.80，但结构化区间代入放大方差）。**新发现**：rule4 校准能修"不敢下结论"（综合关 0→0.80），修不了"锚定遗漏"（分解关 0/5）——两类失败机制不同。
- **Q3 机械闸下沉（未升级为普适原则）**：机械闸能判读（统计 F3 命中/反幻觉/明确结论率）但不能提升（无法修复 spell 的 F3 遗漏）。v3 有效是因为底座臂错误发生在"归类+应用规则"融合判断处（可拆感知+规则两步）；N16 spell 臂错误发生在"开放式反向推理"处（不可机械化）。**适用边界 = 规则能用确定性逻辑表达的子集**。
- **N16 独有发现**：① F3 锚点"自然吸引力"（11/14 run 自然归因 KV，bare 3/3 方差 0，开放综合任务 minimal scaffold 比 heavy scaffold 更稳健）；② 单关最优 ≠ 管线最优（spell 核验/综合关强却因分解关崩盘垫底）；③ 归因与建议耦合（首步错则错链推到底）；④ 校准作用边界（修过度拒绝，修不了锚定遗漏）。
- **诚实边界**：非真端到端串联（三阶段独立考题，集成为"三关合成"非数据流串联）；n 不对称（spell 5 vs baseline/bare 3）；主考点过易（版本混淆 11/11 全中，G2 无区分度）；ground truth 是区间非单点；单模型单端点（qwen3.8-27b-mtp @ 8787）。
- **实践建议**：开放研究问题不要指望咒语管线端到端替代复杂 prompt；咒语最佳用法是嵌在判断/核验节点；提升开放分解能力方向是加"反推规则"（观测与枚举不一致时怀疑漏因子）；机械闸下沉只对可机械化规则有效。
