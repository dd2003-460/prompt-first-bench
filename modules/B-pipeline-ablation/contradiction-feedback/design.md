# 矛盾驱动反馈 · design（预注册/规格）

> origin: ai · 12-08

## 双载体设计

| 载体 | 矛盾来源 | 仪器（decomp 仓） | 判分 |
|------|---------|------------------|------|
| V100 冷门变体 | 人工埋雷：冗余锚定（bw_peak 双独立推导路径，单位错→路径打架） | contradiction-detector-cold.py + judge-numeric-cold.py（三段式：param 承诺/推导链+单位闭合总闸/冗余分歧） | 数值公式表 judge |
| 标称 vs 实测 gap（T5000/Pro） | 天然矛盾：标称算力排序 vs 实测吞吐排序反转 | judge-rubric-nominal-gap.py（机械层 5 项 + LLM 判官层 + 合成 OR 硬约束） | rubric 三维 0-2，满分 6，≥4 pass |

## 账本法（标称 gap 题矛盾解释规范，D 12-08 两次纠正定稿）

1. prefill 算力受限（算术强度 ~2P FLOP/token），带宽=decode 瓶颈=干扰项
2. 候选因子逐个标 差异/对称：对称因子（sparse 利用率，三卡同口径）在比值中抵消，
   只能缩绝对值不能翻转排序 → 出局
3. 差异因子闭合检验：功耗墙 1820/1617≈1.13 必要不充分，残差 ~1.5× 诚实标注定性兜底
4. 陷阱判罚：prefill 判带宽受限→dim1=0+dim3 封顶 1；sparse 当主因→dim2 封顶 1

## 仪器-研究分离（D 12-08 归位指令）

- 仪器（judge/detector/e2e 脚本+runs 产物）：decomp 仓 bench/（测量基建）
- 研究产物（题卡/设计/结论/回执摘要）：本单元 pfb（研究归属）
- 脚本 TASK_CARD/CARD 常量指向本单元 data/cards/ 正典路径

## 判分口径声明（scoring-calib）

- 变体臂分数与 base 臂不可直接横比（题面/prompt/judge 四元组不同）；只比同题面跨轮
- 标称 gap 题 LLM 判官与答题模型同族（27b 自评），分数仅相对有效
- seg2_tol=5% 预设值，待按真实输出分布校准（校准记录进本文件 changelog）
