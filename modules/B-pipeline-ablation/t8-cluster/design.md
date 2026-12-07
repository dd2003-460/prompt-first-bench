# origin: ai · 2026-12-08 · 五段注册
# design — t8-cluster（控制变量矩阵 + 操作化）

## 控制变量矩阵（TASK-B04 v6 三机分工版为母设计）

| 轴 | 取值 | 说明 |
|---|---|---|
| 任务类型（轴 1） | T-decomp 目标分解 ★ / T-select 选购决策 ★★ / T-research 调研+核验 ★★★ / T-full 全流程 ★★★★ | 复杂度递增 |
| prompt 变体（轴 2） | V-full 全量 pfb / V-noralph 删 ralph 段 / V-noqc 删质检标准 / V-noprinciples 删 04.5 十二原则 / V-nofreeze 删冻结声明（阳性对照）/ V-arena-native arena 默认流程 / V-minimal 最小骨架 | 一次删一段 |
| 模型（轴 3） | 当前 arena 默认（固定）；后续 qwen/gpt/claude | 未展开 |
| 域 | D1-meeting-room / D2-file-collab / D3-hardware-purchase（规格密集） | 每 run ≥2 域防 n=1 |
| 组件（c3-v3 细化轴 2） | candidate-freeze / owner-tag / evidence-url；9 配置 = A-full + 单删×3 + 双删×3 + B-none + B-sham | 析因 |
| 指标 | M1-M7（self-opt-tester）+ M8 核验真实性率 + M9 token 效率；c3-v3 用 J1/J2 双判官 truth/cover | 见各 run receipts |

## 四条线的分工（正交）

| 线 | 内容 | 额外成本 |
|---|---|---|
| T8-audit | Part A 中间轮次真实性审计（三测协议，零新 run，审计历史工件） | 零 |
| T8-lit | Part B 文献调研（阶段贡献度/critic 有效性/staged revision ≥4 问） | arena 单任务 |
| T8-matrix | Part C 矩阵实验（任务类型 × prompt 变体，含 c3-v3 组件析因 9cfg×3域×2seed + fullloop pilot） | 主要成本 |
| fullloop-judge-payload | T38 载荷：26 份有效 4-stage S04 终稿打包，供异族 frontier judge 盲判（本地同族 27B judge 全 10/10 无区分度，故外包） | arena 单任务 |

## 操作化

- 三测协议（具体性/可证伪/反事实）定义在 `experiments/T8-audit/intermediate-rounds-audit.md` 头部，M8 口径复用至 T8-matrix/design.md。
- run 目录约定：`experiments/T8-matrix/runs/<task-type>-<variant>-<domain>/`（m8-scorecard.md + 工件指针）；c3-v3 回执 append-only（receipt-r{N}-*.json）。
- 顺序门禁：C2 行为代理指标（零成本）定出 top-k≤3 嫌疑段后才开 C3 paired runs；fullloop 仅在 G2 区分力达标时投全量（r265 pilot 1/12 PASS ⇒ 未投）。

## 已知口径陷阱（反推自 c3-v3 收口报告，conf 0.7）

- J1 口径换版本（原版 vs 冻结 v3）引入系统性重打分 ⇒ 跨版本数值不可直接比，只报「各轮内部方向稳定」。
- rubric v3 双判在 S02 长工件上不可靠（κ 崩塌 0/45），该区域逐条判分不作决策依据。
- 同源 judge（27B 既生成又裁判）⇒ 全 c3-v3 报告 conf 降档 0.1。
