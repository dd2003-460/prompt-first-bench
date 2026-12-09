# PB-11 judge-structure selftest 前后负对照记录（personal-01/02/06）
> origin: ai · 2026-12-09 · TASK-PB-11 验收项「judge-structure selftest gold_self=1.0（前后负对照对比记录落盘）」
> 判分器: projects/decomp/bench/scripts/judge-structure.py (structure-judge-0.2, sympy 可用)
> 原始输出: pre-NN.json / post-NN.json（同目录，--selftest 全量 JSON）

## 结果汇总表

| 域 | gold_self 前 | gold_self 后 | 负对照 failed-flag 前→后 | 结论 |
|---|---|---|---|---|
| personal-01 | 1.0 (2/2) | 1.0 (2/2) | 相同（仅 var_swap_N0 捕获） | PASS |
| personal-02 | 1.0 (3/3) | 1.0 (3/3) | 相同（var_swap/missing_factor/wrong_op/var_swap_N0/missing_factor_N2 捕获, wrong_op_N3 未捕获） | PASS |
| personal-06 | 1.0 (3/3) | 1.0 (3/3) | 相同（同 02） | PASS |

## 说明
1. **gold_self 全部保持 1.0**：深化只新增节点（候选规格叶 + 过程链 proc:P1/P2/P3 + 候选集 enum 根），
   不触碰任何既有公式节点（N-0 及各 formula 节点零改动，脚本内置断言 + git 对比双重验证），
   故阳性 selftest（gold 自身公式集）分母分子均不变。
2. **负对照前后逐位相同**：负对照是判分器对 N-0/N-2/N-3 公式做固定扰动（换变量/漏因子/错算子），
   与本次新增节点无关；个别负对照（如 02/06 的 wrong_op_N3）前后均未捕获——这是判分器对
   add 类节点（N-3 效用求和，无符号变量骨架）的已知盲区（skeleton_equiv 降级路径），
   非本次深化引入的变化，属判分器能力边界，不在 PB-11 范围内。
3. **exit code 说明**：--selftest 的退出码在「负对照未全部捕获」时为 2（判分器自身逻辑：
   positive==1.0 且全部 negatives.failed 才退 0）。前后一致，不构成深化回归。
4. 既有节点零改动验证：脚本内置断言（core 字段相等 + children 超集）+ 独立 git 对比
   （PB-11 commit 的 parent blob vs 工作区 blob，field-changed=[] dropped-child=[]）。
