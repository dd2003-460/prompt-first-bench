# L0 钉尺子：T0 分解 judge 校准（2026-12-23）

# origin: ai
# 目的：回答"0.98 和 0.38 之间到底有多少是尺子的锅"。把跨版本分数不可比的根因拆成正交分量，
# 钉死一把可比的尺子，再谈无泄露优化。
# 数据源：projects/decomp/bench/runs/two-layer/numeric/ 下 6 份校准回执（本轮实跑，arm=l0calib-*）。

## 一句话结论

历史"0.98"是**三个混淆因子叠加的假象**：① 旧 judge 的宽松 qualitative 匹配（抄一遍 label 就过线）
虚增 ~0.31；② 旧 run 的机械反馈**直接喂了 gold 变量名 + gold label**（泄漏）；③ 12-07→12-08 期间
5 个节点的 gold 参数值被修正过。三者剥离后，**当前系统（无泄露 + 新 judge）的真实水位是 ~0.38（全新）
到 ~0.48（反馈收敛），不是 0.98。**

## 校准矩阵（同一 gold-52 归档口径，本轮实跑）

| 输出 | judge | score | 备注 |
|---|---|---|---|
| v5-def round0（全新） | 旧 qual-keyword | **0.3846** | l0calib-baseline-OLDJUDGE |
| v5-def round0（全新） | 新 qual-mech | **0.3846** | l0calib-baseline-NEWJUDGE |
| 旧 run round3（反馈收敛） | 旧（历史值） | 0.8269 | 当时口径 |
| 旧 run round3（反馈收敛） | 新 | **0.5192** | l0calib-OLDRUN-r3-NEWJUDGE |
| 旧 run round0（全新） | 新 | **0.4038** | l0calib-OLDRUN-round0-NEWJUDGE |
| 旧 run round1（反馈一轮） | 新 | **0.4808** | l0calib-OLDRUN-round1-NEWJUDGE |

## 三个混淆因子的量化

### 因子①：judge 版本（qualitative 匹配松紧）
- 同一份输出（v5-def round0）+ 同一份 gold：旧 judge = 新 judge = **0.3846，差 0**。
  → 对"qualitative 基本全 fail"的输出，两版 judge 无差别。
- 旧 run round3（qualitative 已被反馈填满）：旧 judge 0.8269 → 新 judge 0.5192，**差 0.3077**。
  → 旧版用 label+mechanism 任一命中即 pass，空壳节点抄一遍 gold label 就过线；新版要求
     mechanism ≥40 字符且在其上命中 ≥2 关键词，堵死了抄 label 的捷径。**~0.31 的虚增来自这里。**
- 结论：judge 版本对"结构完整"的输出贡献最大，对"结构残缺"的输出无差别。0.98 的大头是它。

### 因子②：反馈泄漏（旧 run 机械反馈喂 gold 名）
- 旧 run `report-round0.txt` 逐条写：**"表中缺少变量 purchase_price（机制: 购买价 资本基数）"**
  ——直接把 gold 变量名 + gold label 塞进反馈。
- 新 run（v5-def）`feedback-round1.txt`：**"缺少 十二 个应有节点（其中可能包含命名不一致…）"**
  ——只给数量不给名字，无泄露。
- 影响量化（新 judge 口径）：
  - 旧 run（泄漏反馈）：round0 0.4038 → round1 0.4808，**+4 节点**
  - v5-def（干净反馈）：round0 0.3846 → round1 0.4615，**+4 节点**
  - **两者 delta 相同（+4 节点）**——在这道题上，泄漏反馈并没有比干净反馈多买多少。
    （conf 0.5，单题单轮；泄漏的价值主要在"命名墙"类失败，本题命名墙占比小，故 delta 趋同。）

### 因子③：gold 参数修订（12-07→12-08）
- 5 个节点 gold_val 在两代回执间不同：N-0 / N-3 / N-3.2 / N-3.2.2 / N-5.2
  （如 N-3.2.2: 旧 2040000000 → 新 24700000000，差 12 倍——题面 kv 参数被修正）。
- → 跨 12-07/12-08 的分数不可直接比，必须统一到 gold-52 归档（011367e12）口径。本轮已全部统一。

## 钉死的尺子（后续所有优化用这套）

1. **gold**：`bench/archive/gold-52-011367e12/`（52 节点一致 pair，tree.json 与 tree-parameterized.json 同版本）。
2. **judge**：`bench/scripts/judge-numeric.py` 当前版（qual-mech，堵抄 label）。
3. **口径**：全新分解 = round0（无反馈）；反馈收敛 = round1+（干净反馈，只给数量不给 gold 名）。
4. **基线锚点**：
   - 无泄露全新水位 = **0.3846**（v5-def round0，新 judge）
   - 无泄露反馈收敛水位 = **0.4615**（v5-def round1-3，新 judge，干净反馈）
   - 反馈杠杆的真实增量 = **+0.077（20→24 节点）**，不是历史看到的 +0.44。

## 对"无泄露优化"格局的修正

- 之前以为"0.38 太低，要提到 0.98"——错。0.98 是松尺 + 泄漏 + 旧 gold 的假象。
- 真实目标：在无泄露口径下，把 0.3846（全新）往上推。已知无泄露杠杆：
  - 干净反馈循环：+0.077（已吃满，plateau）
  - S 臂（先列后分解）：生产域零信号（§8 裁决）
  - **L2 完整度自检臂：零增益（12-23 实跑，见下）**
  - **待测 L4**：诊断完备性元指令（逐组件挂 qualitative 诊断节点）——直击 59% 的失败构成
  - **待测**：ensemble / best-of-N（3 S-rep 并集 23/52=0.4423，天花板 +3 节点）
- 判分瓶颈定位：32 个失败节点**全部 model_val=null**（节点没生成，不是算错）→ 瓶颈是
  **结构召回**（树没长全），不是数值精度。杠杆应往"让树长全"拉，不是往"算得更准"拉。

## L2 完整度自检臂（12-23 实跑，负结果）

- 设计：r0 v5-def 全新分解 → r1 把模型自己的表喂回去 + 机械规则（"每个 child 必须四选一，
  未展开的补到原子叶子"），无 gold 无 judge 参与无缺失计数。prompt:
  `bench/prompts/decomp-completeness-check-v1.md`，driver: `e2e-completeness-check-v1.py`。
- 结果（tag=c1, temp 0.3）：r0 = 18/52 (0.3462) → r1 = 18/52 (0.3462)，**delta 0**。
  模型判定"表已完整"原样返回（仅 2 个节点字段被微调，无新增节点）。
- 机制解释（为什么必然零增益）：自检只能发现"已生成但没展开完"的节点，发现不了
  **整条子树从未生成**的缺口——模型缺的不是展开深度，是维度召回。与 S 臂在生产域
  零信号同根（参数表已给的维度之外，模型不知道自己不知道什么）。
- **失败构成分类（r0, 34 个 fail）**：
  | 类别 | 数量 | 占比 | 含义 |
  |---|---|---|---|
  | qualitative 缺失（model_val=null 且 gold_val=null） | **20** | **59%** | 机制诊断节点没生成 |
  | 数值 missing/unresolved | 13 | 38% | 大半是少数上游节点塌了整条链 |
  | wrong_value | 1 | 3% | 数值精度问题可忽略 |
- 关键事实：模型只生成 **2 个** qualitative 节点（generic prefill/decode 瓶颈，mechanism
  164/253 字符质量尚可），gold 有 **15 个**黑盒诊断叶（roofline 定位/gather 粒度失配/
  L2 驻留/M=1 瘦 GEMM/batch 放大效应等，逐算子/逐数据流粒度）。**粒度差 7 倍**。
  模型知道"要分析瓶颈"，不知道领域标准做法是逐段诊断。
- 结论：杠杆应转向"诊断完备性"（L4），不是"展开完备性"（L2）。L2 臂关闭。

## 诚实边界（未完全隔离的）

- 因子②的量化是单题单轮（+4 节点 delta 相同），没做多轮多题的泄漏消融——泄漏在"命名墙"
  重的题上可能更值钱，本题命名墙占比小，delta 趋同可能是特例。[conf 0.5]
- 因子①的 0.31 虚增是在"qualitative 填满"的输出上测的；对全新输出（qualitative 空）无贡献。
  所以"0.98 里有多少是 judge 的锅"取决于输出的 qualitative 完整度。
- gold-52 归档是 011367e12 口径，与 pfb 当前 live gold（56 节点，35f2ab281）不同——pfb gold 同步
  待办未做，两套 gold 并存，引用时必须注明口径。
