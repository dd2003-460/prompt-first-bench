# origin: ai
# 01 分解阶段行为契约：D 三条 rework 规则 → 代码检查项 → 场景映射 · 2026-12-03

用途：P9 重构（graph01.py 模块化拆分）的行为基准——重构只动文件组织，下表每一行检查项必须原样存活（接口冻结 + 五场景回归是其可执行验收）。
D 三规则来源：12-03 对话"分解的 rework 就几个逻辑"（①节点间正交完备 ②节点内可否继续分解 ③搜索穷尽→唯象因子/找到→按定义拆分）。

## 规则 1：节点间正交完备（MECE）

### 正交（互斥）——三道检查，全在 graph01.py
| 检查项 | 机制 | 代码位置 | 触发场景 |
|---|---|---|---|
| `b:dups` | 因素名去空格小写后重名 → 双方 drop | `_validate_factors` | 01-C 注入坏因素 |
| `f:constraint-as-factor` | goal 括号内约束维度词以"维度词+管理/控制/优化…"形式成为一级因素名 → fail（约束不是分解维度） | `_constraint_hits` + `challenge` | 01-E 真 LLM 路径 |
| LLM 对抗质疑 | `challenge` 节点 LLM 层攻击因素质量，high 严重度并入 fail_items 触发定向 rework | `challenge` | 01-E |

### 完备（穷尽）——间接保护，无显式覆盖检查
| 检查项 | 机制 | 代码位置 |
|---|---|---|
| `a:count` | 因素数 3-9（过少=疑似欠分解） | `_validate_factors` |
| `j:collapse` | 粒度单调性：全量 rework 后因素数不得下降（防懒惰塌缩）；定向 rework 允许收缩只记 trace | `ortho_check` |
| `e:no-subs` | 二级完整性：全量路径下若所有因素都声明 sub 但全缺 sub_detail → fail | `ortho_check` |

**⚠️ 真缺口（12-03 一手核出）**：没有"一级因素合起来覆盖目标全部维度"的显式机械检查。完备性目前靠 LLM 质疑 + 数量下限兜底。候选任务 P10 已登记（设计要点：`_constraint_hits` 已有 goal 括号维度词提取，可复用为覆盖检查的维度源——每维度须出现在某因素/子因素名中或被显式声明 out-of-scope；局限：只覆盖括号声明式 goal，自由表述 goal 需另设计，故列候选不列必做）。

## 规则 2：节点内可否继续分解

| 检查项 | 机制 | 代码位置 |
|---|---|---|
| `c:ba/bp` | **每因素必须声明 status**：`atomic` 必须附 note（为什么不能再拆）；`pending` 必须附 sub（拆出来的子因素）。二者缺一 → drop | `_validate_factors` |
| `e:no-subs` | 子因素完整性（同上） | `ortho_check` |
| 叶级可验证性 | sub_detail 含 acceptance（验收标准）——近似"交付物级可验证"判据；未严格要求"单一可验证文件/改动" | decompose prompt + sub_detail schema |

## 规则 3：搜索驱动分解决策（唯象因子）

01 阶段不含搜索（搜索在 02）。01 的职责是产出 `gaps`（证据缺口清单）传给 02；规则 3 的落点在：
- 02 gate：零进展耗尽 → `status=phenomenological` + PASS（P6a-2，12-03 派发中）
- 02.5 下游契约：0 源 + phenomenological 标记进 claims 不当 missing-source 错误（P6b 任务书已补）
- 找到 → 按定义拆分写公式：02 sources → 02.5 claims（≥2 源=ok / 1 源=single-source）

## 场景覆盖矩阵（可执行验收）
| 场景 | 覆盖的检查项 |
|---|---|
| 01-A 正常 | 全链 happy path + artifact 落盘 |
| 01-B 崩溃续跑 | checkpoint resume 语义 |
| 01-C 坏因素注入 | `b:dups` / `c:ba/bp` drop 路径 |
| 01-D 证据缺口注入 | `d:no-gaps` + interrupt 停点 |
| 01-E 真 LLM 大目标 | `f:constraint-as-factor` / LLM 质疑 / 定向 rework / `j:collapse` 观察 |
