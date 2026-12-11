# 根目录旧核心副本归档 (2026-12-11)

s5_state_machine.py / s5_pipeline.py 从 stage-ablation 根目录移入此处。
原因: 两文件虽已标 DEPRECATED (89711b069), 但仍在 import 路径上 —
s8b_pilot.py 的 sys.path.insert(0, dirname) 把根目录插到最前,
任何"先 import s5_pipeline"的脚本会静默解析到旧副本而非 oood-probe/s1/ 活跃核,
导致 s1 的补丁(如 general_stages 跨阶段回退)在该类脚本里不生效。
移走后 import 唯一解析到 oood-probe/s1/ (单一来源)。
回滚: mv 回根目录即可 (git 亦有完整历史)。
