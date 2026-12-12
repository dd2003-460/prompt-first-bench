# origin: ai
# T37 结构门禁——设计 v3（2026-12-12）

## 演进脉络
- T28 (12-04): 机械非重叠判据（L5 并入 L4）+ 完备性标"语义域不可机械判"
- T36 (12-12): 节点级闭合一致性（mech_closure 单源，claim 内显式等式 eval vs 写值）
- T37 (本文件): 树级结构门禁——把"写公式"从语义层降到机械层

## 核心洞察（D 2026-12-12）
分解树本身可以是计算图：节点=变量，边=运算关系。
- 现在：LLM 自由写公式 → 算术错 → 闭合门禁抓 → rework 修（反馈不具体，修复率 ~6%）
- T37：LLM 只写定义 + 标注节点间运算关系 → 机械层从树结构组装公式 → eval 自动闭合

错误定位精确：哪个叶子值错了，沿图向上追踪。反馈具体："子节点 N5=2.68GB, N6=80GB,
op_relation=×, 组装得 214.4GB, 父节点 N3 写 2.68GB——差 80 倍，检查 N5 的单位或 op_relation 标注"。

## 三组件（正交，各自可消融）

### A. 生成端 op_relation 标注
- NodeRecord 新增 `op_relation: str`（如 "N5*N6" / "N5+N6" / "max(N5,N6)" / ""）
- 分解 prompt 追加 STRUCTURE_FRAGMENT（gated by use_structure_gate）：
  要求 LLM 在子节点 JSON 里标 `op_relation` 字段（父=子的运算表达式，引用兄弟节点 id）
- 解析：`rn.get("op_relation", "")`，缺失 = 空串（兼容旧臂）
- 不改 P1H_INDEX 基础文件（fragment 追加式注入，同 general_stages 模式）

### B. 树级机械闭合（assemble_and_check）
- 对每个父节点 P，若 P 有 ≥2 个子节点且至少一个子节点带 op_relation：
  1. 从 op_relation 提取运算结构（如 "N5*N6"）
  2. 从各子节点 formula/claim 提取数值（复用 mech_closure._EQUATION 或 formula 字段）
  3. 机械求值组装结果
  4. 与父节点 claim 的数值比较（双口径，同 mech_closure 判据）
  5. 不一致 → 定向 rework（反馈含具体数值+哪个子节点可疑）
- 零 LLM，确定性，幂等（gate_attempts 保护）
- 与 T36 节点级闭合正交：T36 查单节点内一致性，T37 查跨节点组装一致性

### C. 结构核验反馈回路
- _verify_parent_nodes 已有独立 LLM 正交/完备/冗余核验（parent_check_prompt）
- 现状：fail → 父节点标 pending，无反馈（下一轮 decompose 不知道哪里拆错了）
- T37：fail → 推入 _pending_returns（含具体 issues：缺哪些维度/哪对冗余）
  → 下一轮 decompose 的 return_block 喂回分解 prompt（定向重拆）
- 复用已有 _pending_returns 机制（2026-12-11 跨阶段回退信号），不新增通道
- gated by use_structure_gate（关时 _verify_parent_nodes 行为不变）

## 与已有 gate 的正交性
| Gate | 层级 | 查什么 | LLM |
|------|------|--------|-----|
| T26 公式门禁 | 节点 | claim 有无公式形式 | rework 用 |
| T36 闭合门禁 | 节点内 | 显式等式 eval vs 写值 | rework 用 |
| T37-A 标注 | 生成端 | LLM 标 op_relation | 分解时 |
| T37-B 树级闭合 | 跨节点 | 子值组装 vs 父值 | rework 用 |
| T37-C 结构反馈 | 跨节点 | 正交/完备/冗余（LLM 判） | 分解时 |
| T31 变量闭环 | 全树 | 未定义变量 | 0 LLM |
| D33 矛盾扫描 | 全树 | 节点间数值矛盾 | 扫描用 |

## 开关与回归
- `use_structure_gate: bool = False`（默认关 = 字节级不变）
- 开时：A+B+C 全开（三组件正交但共享一个开关，消融实验时再拆）
- r7 跑完出数后，r8 用 `--hooks --structure` 跑对照

## 实施
- s5_core.py: NodeRecord.op_relation + ObjectiveConfig.use_structure_gate
- s5_mixins.py: 解析 op_relation + _maybe_tree_closure + _verify_parent_nodes 反馈
- general_stages.py: STRUCTURE_FRAGMENT（分解 prompt 追加）
- smoke_test.py: 新增结构门禁 smoke（op_relation 解析 + assemble 单测）

## 执行状态（12-12）
- r7: 基线（无 --structure）。r8: 无效（_cll NameError 静默死亡, verdict-mech8-gs-r8.md）。
- r9: 无效（op_relation 注入分解大 prompt 后 27b 不输出, 0% 覆盖, 指令稀释）。
- **r10: 首个有效样本** — T37-C 独立标注 pass（commit 359faf4ea）:
  op_relation 12/44 父节点 (27%), tree-closure 检出 5 违规 (N46/N68/N72/N91/N103),
  rework 执行 10 次, 0/5 fixed（3/5 与 structure-gate 结构病重叠, 预期内）。
  verdict-mech8-gs-r10.md。
- 遗留（低优）: rework prompt 加"结构病 vs 数值病"分流——structure-gate 已判不完备的
  父节点, tree-closure rework 让位给重拆而非改数值。
