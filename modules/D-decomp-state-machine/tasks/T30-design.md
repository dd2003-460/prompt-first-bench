# T30 design.md（02-design，12-27）

# origin: ai（D 12-27 架构指令落盘: 验收=环内 rework 门禁）

原则：最小改动 + 可回滚。B2b 是 B6 的前置证伪探针（最高层质疑存活缺口），优先执行。

## 改动项表（一项一改，正交）

| # | 改动项 | 目标文件 | 改动描述 | 回滚 | 验证（前→后对照） |
|---|--------|---------|---------|------|------------------|
| 1 | B2b 特例判据 | `experiments/stage-ablation/oood-probe/analysis/t30-b2b-special-case.py`（新建） | 对每个 gold 等式：变量映射表（gold var↔模型 var，LLM 辅助生成+人工抽核）→ 模型公式代入特例参数后与 gold 化简残差=0 → 覆盖。输出 10×3 覆盖矩阵 JSON | 删文件+revert commit | 基线=B2a 0/30 恒等；fixture：gold 自身代入恒等映射必须判覆盖（recall 下界），无关公式必须判不覆盖（precision 下界） |
| 2 | B3 数值验证 | `analysis/t30-b3-numeric.py`（新建） | t0 实测参数（cost-point-v100.json）代入模型公式树→根量 c_pass（CNY/Mtok）vs 实测 0.001，偏差=|模型-实测|/实测 | 同上 | 改前=无此判据（0）；改后=3 run 各出偏差数 |
| 3 | B6a coverage_gate hook | `s1/s5_mixins.py`（新增 `_maybe_coverage_gate`，仿 L1679 `_maybe_closure_gate`） | cfg.use_coverage_gate 默认关（关=行为不变）；开时合成前调 B2b 判据→未覆盖清单→覆盖<阈值拦合成 | git revert（flag 默认关，revert 零行为变化） | 回归：flag 关 n=3 全量 run 输出与基线逐字节一致（同 T27 回归口径）；flag 开：构造欠覆盖 fixture 树→合成被拦+rework 事件落盘 |
| 4 | B6b 定向 rework | 同 hook 内（`_coverage_gate_rework`，仿 L1636） | 未覆盖清单→定向 prompt 只给语义缺口描述（"哪个量没建模"），不给 gold 公式本体（独立性约束：环内无 gold 输入） | 同 3 | rework 后重跑判据：未覆盖清单缩短=有效；prompt 文本 grep 无 gold 公式片段=独立性 |
| 5 | B6c 停机条件 | `s1/s5_state_machine.py` 合成放行点 | 放行 = B2 覆盖≥阈值 ∧ B3 偏差≤容差；rework 至收敛或显式放弃（S95 无硬顶），每轮 cost 落盘 | 同 3 | 欠覆盖 run 不提前合成（wall 增加=rework 发生）；达标 run 合成放行 |

**正交性**：1/2 是纯判据函数（零 LLM 或受控 LLM，可独立单测）；3/4/5 是消费方接线（flag 关=零影响）；B2b（符号）与 B3（数值）无共享物理量（D 原话的交界）。

**执行序**：1（证伪探针，最便宜）→ 2 → 3+4+5（接线）→ n=3 全量。
**证伪门**：改动项 1 实测覆盖 <50% → 不接线 3/4/5，goal 走失败降级（"27b 符号推导能力不足"，有效结论）。

## 验证矩阵

| 验证 | 方法 | 通过判据 |
|------|------|---------|
| 判据可靠（B5a 内嵌） | fixture：已知覆盖（gold 自身）/已知不覆盖（无关公式）各 ≥5 | precision/recall 落盘 JSON |
| 独立性 | rework prompt + 生成路径 grep gold 公式片段 | 0 命中 |
| 回归零翻转 | flag 关 n=3 全量 vs T28 基线 | 输出一致 |
| 门禁生效 | 欠覆盖 fixture | 合成被拦 + rework 事件 ≥1 |
| 数值锚定 | t0 V100 实测 | 偏差数落盘（容差 B5b 标定后定） |
