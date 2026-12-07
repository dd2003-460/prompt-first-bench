# data · persona-advisor（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 人格与运维（静态）
- `charter.md` — 军师人格材料包（目标+立场+已做决策+监督判据+输出契约）
- `README.md` — 系统设计（为什么存在）
- `OPERATIONS.md` — 设计机制/代码接口/调用关系/修复手册（崩了的唯一修复入口）
- `design.md` — 主人指令层（D standing directives，每轮注入；含指令来源分层标注）
- `advisor_wake.py` — 唤醒脚本（指纹门控 → 组装输入 → 8787 → 判断落盘）

## 动态数据（⚠️ 活跃 cron 正在写，只读）
- `runs/advisor-*.md` — 每轮判断（带 board_fp 指纹，可审计）
- `state.json` — 上轮指纹（门控用）

## 前置实验（仓内其他位置）
- `questioning-bench/` — persona-boot 系列实验（11-29，最小咒语验证）
