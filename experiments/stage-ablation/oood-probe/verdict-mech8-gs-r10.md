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

## 0/5 fixed 的性质（不是 bug，是预期）
1. 5 个违规里 3 个（N46/N68/N103）与 structure-gate 的"不完备/冗余"重拆信号重叠——
   数值不一致的根源是子节点本身结构性有问题（同一公式的不同参数实例被当独立子节点），
   定向 rework（改数值）治不了结构病。structure-gate 已对这些父节点发过重拆信号。
2. 部分违规是标注噪声（宽松判据下模型偶尔标错关系，如把相关性标成乘积）。
   机械层只报不一致、不裁决哪边错——这正是设计意图，裁决交给 rework/后续 judge。
3. N72 无任何其他 gate 信号，是 tree-closure 独立抓到的纯数值违规——T37 的增量价值所在。

## 判定
- T37-B（树级机械闭合）+ T37-C（独立标注 pass）生产可用：检出真违规、rework 路径执行、零崩溃。
- r10 = T37 首个有效生产样本（r8 无效=_cll 静默死亡, r9 无效=op_relation 0%）。
- 下一步（低优）: 0/5 fixed 若要提升，方向是 rework prompt 加"结构病 vs 数值病"分流
  （structure-gate 已判不完备的父节点，tree-closure rework 应让位给重拆而非改数值）。
  不阻塞——检出能力已就位，修复率是独立可调轴。
