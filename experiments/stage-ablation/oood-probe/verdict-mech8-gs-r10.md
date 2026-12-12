# verdict: sm-t0-mech8-gs-r10（T37-C 生产验证）

日期: 2026-12-12 · run: 160 nodes (L1:4 L2:19 L3:34 L4:61 L5:42), 2716s, state=verify
commit: 359faf4ea (T37-C 独立标注 pass) · 命令: run_t0_mech8_gs.py 10 --hooks --structure

## 结论: T37 管道生产环境打通（r9 的 0% 已修复）

| 指标 | r9 | r10 |
|---|---|---|
| op_relation 覆盖 | 0/66 (0%) | 12/44 父节点 (27%) |
| tree-closure 可执行 | 否（无标注数据） | 是（5 父节点违规被检出） |
| rework LLM 调用 | 0 | 10（5 父 × 2 attempts） |
| NameError/Traceback | 0 | 0 |

## 数字出处（sm-t0-mech8-gs-r10.log）
- L2142: `[tree-closure] 5 parent(s) with tree closure violations: ['N46','N68','N72','N91','N103']`
- L2163: `[tree-closure] 0/5 parent(s) tree-closure-fixed`
- `[op-relation] annotated 12/44 parents`
- 末尾: `[done] rep 10: 160 nodes ..., state=verify`

## 0/5 fixed 的性质（r11 勘误：原"预期内"归因作废）
r10 verdict 原判"0/5 fixed 是结构病重叠、预期内"——**错**。D 质疑"查定义分解到底有什么问题"
后深挖 rework 实际失败点，真因是三个 bug（commit 072af5cce）：
1. **判据误报**（主因）：写值提取 regex 取第一个 = 后的数，定义式 claim 把系数/输入参数
   当父写值——N46 抓系数 10、N68 抓 P_power=300W、N72 抓 B_min=860、N103 抓区间下限 0.2，
   5 个 flag 里 4 个误报。LLM 被告知"父写值 10 vs 组装值 64000 请修"，当然修不出。
2. **落盘丢字段**：run_t0_mech8_gs.py 节点白名单漏 op_relation/formula，标注 pass 写的
   12 个值全丢在内存（r10 最终 JSON 0/160 节点有该字段），事后分析根本看不到标注。
3. **rework 上下文不足**：只给 "N53=64000" 数值碎片，没给子节点 claim 原文，LLM 无从判哪边错。
离线重放 r10 数据：新判据 5 flag → 1 flag（N13，真违规）。r11 起生效。

## 判定
- T37-B（树级机械闭合）+ T37-C（独立标注 pass）生产可用：检出真违规、rework 路径执行、零崩溃。
- r10 = T37 首个有效生产样本（r8 无效=_cll 静默死亡, r9 无效=op_relation 0%）。
- 下一步（低优）: 0/5 fixed 若要提升，方向是 rework prompt 加"结构病 vs 数值病"分流
  （structure-gate 已判不完备的父节点，tree-closure rework 应让位给重拆而非改数值）。
  不阻塞——检出能力已就位，修复率是独立可调轴。
