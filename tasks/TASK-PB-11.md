# TASK-PB-11: personal gold 树深化到 ≥30 节点（过程级分解）

## 背景（D 12-09 纠正）
D 原文：「20节点是什么几把，我要的是至少30+节点，分解到pd过程的那个啊」。
现 8 棵 personal gold 树节点数：01=20 / 02=15 / 03=16 / 04=16 / 05=16 / 06=16 / 07=29 / 08=17。
参考标准：T0 gold=52、rag-vs-longctx=33、model-selection=29（`projects/decomp/bench/gold-*/tree.json`）。
**每棵目标 ≥30 节点**，且叶子分解到**过程级**：现在叶子停在"测法=计时佩戴测试"一句话，要展开成可独立验证的过程链（协议→采集→汇总→校准，每步一个节点，能单独判对错）。

## 输入（只读这些）
1. `pfb/bench/personal/gold/personal-0N/tree.json` — 你负责的域的现树（含 PB-10 值层字段：constant_of/contradiction_status/pending_verify，**保留不动**）
2. `pfb/bench/personal/phasediagrams/personal-0N-phase.md` — PB-9 产出（若已存在）：候选枚举表 + 成本侧公式，候选分支子树直接用它，不重新发明
3. `projects/decomp/bench/gold-gpu-h100-pcie-sxm/tree.json` — schema 参照（字段口径、值层字段写法）
4. `pfb/bench/personal/gold/personal-07/tree.json` — 本 battery 内最深树的先例（29 节点，含 5 候选分支）

## 方法（每域）
1. **候选分支子树**：N-1 下加候选枚举分支（≥4 个具体候选，型号/品类级），每候选挂价格/关键规格叶（值从 PB-9 候选表取，无 PB-9 产出的域从 tree note 价格带+参数知识估并标"估计"）。
2. **过程链展开**：每个"测法=X"叶子展开为 2-4 个过程节点（协议定义→数据采集→汇总计算→校准/置信），每节点带 definition（做什么）+ note（怎么做、判对错标准）。展开要正交（一个节点一件事），不为凑数拆同义反复节点（D 判据：拆细≠新信息）。
3. **值层字段重铺**：新增节点全带 PB-10 三组字段（constant_of 从 note 抽值带来源 / contradiction_status=unsplit + observed_at / 量级估计标 pending_verify），既有节点字段零改动。
4. **tree.md 同步**：md 镜像重生成，头部声明 v2（深化版，节点数 N）。
5. **selftest 重跑**：`judge-structure.py --selftest` 该域 gold_self 仍=1.0（负对照允许变化，记录前后对比）。

## 落盘
- `pfb/bench/personal/gold/personal-0N/tree.json`（就地深化，≥30 节点）
- `pfb/bench/personal/gold/personal-0N/tree.md`（v2 镜像）
- 深化脚本 `pfb/bench/personal/scripts/pb11_deepen_0N.py`（可复跑：读 v1 树→注入新子树→断言既有节点零改动→写 v2）

## 硬约束
- **既有节点零改动**：只增不删不改（id/label/note/字段全保留），脚本内置断言
- 无网络：数值全取自 tree note + PB-9 候选表 + 参数知识估计（标"估计"）
- 不为凑 30 造同义节点：每个新节点必须带独立可验证内容（definition 非空非自指）
- git 显式路径 add 只加自己域的文件；**增量 commit**（每完成一个子树 commit 一次，防输出上限截断丢工作）

## 验收（自验全过才提交）
- [ ] 节点数 ≥30（json 机械数）
- [ ] 既有节点零改动断言 PASS（脚本内置）
- [ ] 候选分支 ≥4 具体候选
- [ ] 新增节点全带值层三组字段
- [ ] judge-structure selftest gold_self=1.0（前后负对照对比记录落盘）
- [ ] commit message: `personal-battery: PB-11 personal-0N tree deepened to N nodes (v2, process-level, value-layer fields preserved)`
