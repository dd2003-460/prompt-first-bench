# T30-B6 任务书（03-dispatch 补充，12-27）

# origin: ai

强制段（原样）：
1. 只改任务书列出的文件，不碰其他。
2. 每步落盘再下一步；数字带 commit/文件出处。
3. flag 默认 OFF，行为零变化是验收前提。
4. 独立性约束：环内 rework prompt 只给语义缺口描述，不给 gold 公式本体。

## 背景（一手出处）
- B2c 判据可用：`experiments/stage-ablation/oood-probe/analysis/t30-b2c-semantic-coverage.py`（25f506cf5），fixture 5/5+5/5。
- 基线读数：12/30=40%，组合量（c_hour/c_pass/λ_raw/t_prefill）0/3，分量量全覆盖（tasks/T30-modeling-report/verify.md, ebf7cdde5）。
- 阈值裁决：按组合量覆盖计（verify.md 结论 4），不硬套 50% 总量门。

## 改动项
### B6a coverage_gate hook
- 文件：`experiments/stage-ablation/oood-probe/s1/s5_mixins.py`（仿 `_maybe_closure_gate` L1636-1746 范式）。
- 新增 `_maybe_coverage_gate`：合成前调 B2c 判据（importlib 加载 analysis 脚本，不复制代码）→ 输出未覆盖量清单 → 组合量覆盖 < 阈值（初值 3/4，B5a 校准后改）则拦合成。
- 防御：LLM content 空（MTP reasoning 烧满）→ 判 unknown，不计 miss 不计 covered，gate 放行并记日志。
- flag：`COVERAGE_GATE=0` 默认 OFF。
- 回滚：git revert + flag 关。

### B6b 定向 rework
- 文件：同上（gate 拦截后触发）。
- prompt 只含：未覆盖量的语义描述（量名+物理含义+现有分量的节点 id），不含 gold 公式本体。
- 靶子指向组合层："以下分量已建模（列 id），但缺少把它们组合成 X 的节点，请补上组合节点"。
- 每轮 rework 记 cost 账（token 数）落盘。

### B6c 停机条件
- 合成放行 = 组合量覆盖 ≥ 阈值 ∧ B3 数值验证通过（B3 未跑前此项为 pending，gate 只按覆盖判）。
- rework 无硬顶（S95），连续 3 轮组合量覆盖无提升 → 写显式放弃记录（含每轮 cost 账）→ goal 失败降级。

## 验证（前后对照）
- flag OFF：跑 1 次 s5 全流程，输出与接线前逐字节一致（diff 为空）。
- flag ON：用 r1 收据喂 gate → 应拦截（组合量 0/4 < 3/4）→ 触发 B6b → rework 后重判。
- 独立性核验：dump 环内 prompt，grep 无 gold 公式本体（只许量名/语义）。

## 验收
- flag OFF 零行为变化（diff 证据）。
- flag ON 拦截+rework 链路跑通 1 轮（收据落盘）。
- prompt 独立性 grep 通过。
- 全部 commit，push。
