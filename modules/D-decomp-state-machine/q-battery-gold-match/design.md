# origin: ai
# q-battery-gold-match 单元 · design（控制变量 + 操作化）

## 控制变量
| 维度 | 取值 | 备注 |
|---|---|---|
| 题 | Q2 模型选型 / Q3 推理框架选型 / Q4 RAG 架构（约束版，带 SLO 硬数字） | Q1 未跑（gold 是事实/陷阱清单非节点树，判分轴不同） |
| 模型 | 27b LLM-live（graph01，无 FORCE_FIXED） | 同机 8787 |
| gold | `experiments/stage-ablation/gold/Q{2,3,4}.md` 节点树 | Q3 25 节点 / 17 叶子 |
| 判分 | leaf_coverage（明确命中+部分命中折算）+ 结构点命中率 | 两轴替代主观 |

## 操作化
- **跑法**：graph01 LLM-live 跑题面 → 对 gold 算叶子覆盖 → 产物 `q{2,3,4}-gold-match-result.json`。
- **仪器效度核验**（防自指环偏差）：
  - gold 内 SLO 数字是否工程合理：ego-browser ChatGPT 核验（TTFT/TPOT aggressive、并发8 reasonable）
    → `research/q3-slo-validity-20261201.md`
  - gold N-7 微架构规格（3090）：ChatGPT+Gemini 双源一致，GA102 whitepaper 锚 → `research/q3v3-n7-spec-verify-20261201.md`
  - 自指环去偏方法（AI gold+AI 答题+AI 判分同族闭环）：双站交叉回执 → `research/web-llm-selfref-debias-20261201.md`
- **分解深度判据**：二级≈可执行模块（Work Package 四条件：可分配/可估算/可验证/可管理），
  第三层多为属性/评价维度枚举=过度分解 → `research/wbs-atomicity-check-20261201.md`
- **检索节点三段管线**：检索（确定性 rg，retrieve.py，排除 gold/venv 防作弊）→ 提取因子名 → 显式点名补。
