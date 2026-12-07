# origin: ai
# lg-pilot-p3 单元 · idea（补写 2026-12-08，抽自 research/lg-pilot-p3-task.md + design.md 头部）

## 命题
1-loop 的 02.5 交叉核验 + 04.5 最终复核可上图（LG 带环子图），且**跨阶段回退边**
（04.5 gate 检出缺陷 → repair_stage 信号 → pipeline 回退到对应阶段重跑）可在
pipeline 层实现：while 化 + 回退捕获 + 硬顶 MAX_ROLLBACKS=2。
（来源：research/lg-pilot-p3-task.md 交付物节、design.md P7b 任务书节）

## 可证伪预言
1. **回退信号源**：04.5 gate 任一 conclusion refs 为空 → trace 记 `gate:REPAIR missing_verification`
   → 返回 `repair_stage="03"`；无断点则 repair_stage=None。
   反证：注入缺失验证工件后 gate 不报 REPAIR。
2. **pipeline 回退闭环**：repair_stage 非 null 且 rollbacks<2 → 回该段重跑及后续；
   ≥2 → PIPE-ROLLBACK-CAP 硬停。重跑输入显式复位 `repair_stage: None`（防 carryover 无限回退）。
   反证：回退后 carryover 触发二次回退（探针 _probe_carryover.py 已证 LangGraph 重 invoke
   会重置不在输入里的 channel，显式复位是双保险）。
3. **跨进程 resume 语义**：interrupt 停于 02.5 gate，独立进程 --resume 续跑完 02.5→03→04.5。
   反证：resume 后 gate 再 interrupt 或 04.5 悬空 END-CAP。
4. **注入一次性**：INJECT_MISSING_VERIFICATION 仅在 rollbacks==0 时注入，回退重跑 04.5 不重注入。
   反证：PIPE-E 回退后二次触发 REPAIR。

## 置信度
命题 conf 0.8（P5b/P7/P7b 回执齐全，PIPE-A/D/E 场景 PASS；P7b 回执明示"未 git commit"，落盘状态以 git 为准）。
