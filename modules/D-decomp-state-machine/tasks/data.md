# origin: ai
# tasks 单元 · data（补写 2026-12-08）

## 原位产物（本单元内）
| 文件 | 角色 |
|---|---|
| `idea.md` | T32 承重前提探针（judge=化简+代入，sympy 一手验证） |
| `design.md` | T32 符号化规格（树区替换映射，sub 唯一判断来源） |
| `data/t0-task-table-20261203.md` | T0 主线任务表（T19-T25，每行带依赖/读写行/commits/载体） |
| `data/t1-judge-calibration-pack.md` | T1 judge 校准包 |
| `data/t19-acceptance-protocol-20261203.md` / `t19-task-spec-20261203.md` | T19 验收协议+任务书 |
| `data/t20-filter-fix-design-20261203.md` | T20a 过滤器修法设计（仅方案不改码） |
| `data/t20b-receipt-20261203.md` | T20b 实现回执（ON/OFF 臂） |
| `data/t20c-workpoint-fix-design-20261204.md` | T20c 工作点层修法设计（W/B/E/M 四规则） |
| `data/t20d-acceptance-receipt-20261204.md` | T20d 验收回执（2/4，拒绝放宽 W 条件 1） |
| `research/convergence-criterion-crosscheck-20261203.md` | 收敛判据交叉核验 |

## 关联（module 级原位，不搬迁）
- `research/qc-node-conditions-plan.md`：质检节点条件规划（4+2 条件的判据/动作/验收标准）
- 脚本侧：`scripts/mech_formula_judge.py`（T21 机判，输出路径从输入树文件名派生，T25 修 bug 后）
