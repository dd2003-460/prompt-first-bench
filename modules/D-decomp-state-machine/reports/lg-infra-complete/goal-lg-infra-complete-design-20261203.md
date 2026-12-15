# origin: ai
# goal: lg-infra-complete · 02-design 产出
# 原则：最小改动 + 可回滚。每项回答「改什么文件/改哪几行/怎么回滚/怎么验证生效」。

## 改动项表

| # | 改动项 | 目标文件 | 改动描述 | 回滚方式 | 验证方法（前后对照） |
|---|--------|----------|----------|----------|---------------------|
| C1 | P6a 建 02 搜索子图 | `lg-pilot-p2/graph02.py`（新文件） | 4 节点 plan→search→verify→gate；search 节点真 rg 命中 fixtures（非 mock）；4 场景 A/B/C/D | `git rm graph02.py`（新文件，删即回滚） | 改前：无 graph02.py；改后：4 场景全 PASS + search 回执含 rg 命中输出原文 + B 组负例 False |
| C2 | P6b 02 接进 pipeline | `lg-pilot-p3/pipeline.py` | STAGES 链从 01→02.5→03→04.5 变 01→02→02.5→03→04.5；加 02 的 SqliteSaver 跨进程 resume；PIPE-A/PIPE-D 三调用 | `git revert <commit>`（单 commit 回滚） | 改前：PIPE-A 走 4 段；改后：PIPE-A 走 5 段 + 状态文件 summary 含 02 + 回归 p3 8 + p2 14 全过 |
| C3 | P7 跨阶段 rework 回退边 | `lg-pilot-p3/pipeline.py` | 加回退边：04.5 终审发现证据链断→回退 03 重跑（roadmap §2 repair_stage 条件边）；PIPE-E 场景验证 | `git revert <commit>` | 改前：04.5 失败只能 END-CAP（单向）；改后：PIPE-E 注入 04.5 断点→回退 03→重跑→PASS |
| C4 | P8 收口验收 | 无新文件（跑全量回归+核验） | 全量回归 + 验收标准 6 条逐条核验 + commit 留痕 | 不适用（只读验证） | 验收 6 条全过 + 回归 22 场景全过 + commit 链完整 |

## 正交性自检

- C1（02 子图本体）vs C2（02 接管线）：C1 建图、C2 接线，正交（C2 依赖 C1 完成）。
- C2（接 02）vs C3（回退边）：C2 加前向边（01→02）、C3 加后向边（04.5→03），正交（C3 依赖 C2 稳定）。
- C3（回退边）vs C4（收口）：C3 是实现、C4 是验证，正交。
- 四项无重叠：C1 只动 graph02.py、C2/C3 动 pipeline.py 不同区域（前向链 vs 回退边）、C4 只读。

## 依赖链

C1(P6a) → C2(P6b) → C3(P7) → C4(P8)。串行（每项依赖前一项稳定）。

## 风险与降级

| 风险 | 概率 | 降级 |
|------|------|------|
| P6a sub 复读循环死 | 中（P5b 先例） | 诊断半成品→派"只修 bug"小任务 |
| P7 回退边 LangGraph 实现难（条件边+回退+resume 交互复杂） | 中 | 降级为 04.5 interrupt→人工触发重入 03（半自动，roadmap §2 备选） |
| C2 接 02 后回归挂 | 低 | bisect 定位（新改动 vs 既有回归） |

## [待核验]

- [待核验] P7 回退边实现方式：pipeline.py 层条件边 vs 04.5 interrupt→重入 03？——C3 设计细化时定（roadmap §2 给了方向未实现）。
- [待核验] C2 接 02 后 PIPE-D（interrupt-resume）在 02 阶段的 resume 语义：02 的 interrupt 是否影响后续 02.5/03/04.5 的 resume？——C2 实现时验证。
