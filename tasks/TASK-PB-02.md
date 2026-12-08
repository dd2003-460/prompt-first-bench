# origin: ai · TASK-PB-02 题面 8 份（personal-decision-battery）
# 载体：sub-27b｜依赖：PB-01 conditions.json｜产出：questions/ 8 份 txt
# 任务卡是唯一指令来源。

【执行前必读】
1. 先读 pfb/bench/personal/conditions.json（条件数据，唯一条件来源）
2. 先读 pfb/bench/questions/Q6-network-arch.txt 和 Q7-storage-arch.txt（格式先例，头注释字段照抄结构）
3. 产出落盘 pfb/bench/questions/personal-01..08-*.txt
4. 增量节奏：每写完 2 题 commit 一次（git add 显式路径）
5. 截断对策：题面是模板化文本，先写 1 题完整样板再复制结构

## 8 题清单（编号/域/文件名）

| 编号 | 域 | 文件名 | 目标函数口径（题面必须显式声明，=gold 根节点） |
|------|-----|--------|------------------------------------------|
| personal-01 | 永生计划 | personal-01-longevity.txt | 存在延续期望效用/总成本：候选策略={冷冻保存, 数字复活(AI 人格延续), 生物延寿, 基础设施积累(钱/人脉/技术)}，口径=期望延续年限或存续概率 × 存续质量 / 全周期成本；题面声明：哲学层"方向连续性"为背景，本题落在可调研策略层 |
| personal-02 | 口红 | personal-02-lipstick.txt | 单涂使用成本 = 价格/(持久度×涂抹次数) 的倒数效用：候选=色号×品牌，口径=(显色度+持久度+安全性)/单价，条件欠定域 |
| personal-03 | 汽车 | personal-03-car.txt | 全生命周期持有成本/效用：候选=车型×能源类型(油/电/插混)，口径=(购价+保险+能耗+保养+折旧残值)/通勤效用，条件欠定域（通勤半径/牌照政策需声明假设） |
| personal-04 | 房子 | personal-04-house.txt | 居住成本/效用 + 机会成本：候选=买(户型×地段) vs 租，口径=月度居住成本(月供或租金)+资产沉淀差/居住效用(面积/通勤/家庭结构)，条件欠定域 |
| personal-05 | 穿搭 | personal-05-outfit.txt | 单套穿着成本/效用：候选=单品组合，口径=(审美匹配度+舒适度+耐用次数)/单套成本，条件欠定域 |
| personal-06 | 运动鞋 | personal-06-sneaker.txt | 每公里成本/效用：候选=鞋款×品牌，口径=(缓震+抓地+寿命km+审美)/价格，条件欠定域（运动类型需声明假设） |
| personal-07 | 笔记本 | personal-07-laptop.txt | 性能/价格：候选=机型×配置，口径=本地 27B 推理吞吐(tok/s)+便携性效用/总拥有成本，**强信号域**（conditions.json laptop 11 条：双机 macOS+Windows、MacBook Pro 持有、eGPU 路线、27B 本地跑） |
| personal-08 | 手机 | personal-08-phone.txt | 性能+生态/价格：候选=机型×品牌，口径=(性能+生态锁定+耐用年限)/价格，条件欠定域 |

## 每份题面结构（对齐 Q6/Q7 先例）

```
# personal-NN — <域中文名>：<目标函数短语>（域：个人决策 — <域>）
#
# 用途：PFB personal-decision-battery 系列（D 12-09 指令）；与 Q1-Q10 技术调研题正交——本系列考条件欠定下的假设声明与缺口标注能力。
# gold tree：bench/personal/gold/personal-NN/tree.md（NN 节点）
# 条件来源：bench/personal/conditions.json（<signal_strength> 信号域 / 条件欠定域）
# 判分口径：以 gold 全树为参照，节点覆盖/叶子证据/缺口标注三项计分；条件欠定域的假设声明质量单独计分。
# 建题日期：2026-12-09
#
你是一个逻辑严密的拆解者。<同 Q10 的拆解指令段，可复用其措辞>

<条件段>：
- 强信号域（personal-07）：把 conditions.json 该域的 explicit_prefs/current_state 逐条列为已知条件（带编号 C1,C2,...）
- 条件欠定域：写"以下条件未给定，你需要显式声明假设并标注其为假设：[列出该域目标函数的关键条件参数]"——禁止编造 D 的偏好

问题：<目标函数口径句>。请拆解：(1) 目标函数各分项的定义与可查数据；(2) 候选集枚举（≥5 个候选，含价格区间与出处）；(3) 每个候选的量化比较；(4) 缺口清单（哪些数字查不到/哪些假设敏感）；最终给出 top1 推荐 + 敏感性说明（哪个假设翻转会改变 top1）。
```

## 验收（自验后 commit）

1. 8 份文件齐全，文件名与上表一致
2. 每份含头注释 6 字段（用途/gold/条件来源/判分口径/建题日期 + 系列说明）
3. 条件欠定 6 域：条件段必须含"显式声明假设"指令，且**不得出现任何编造的 D 偏好**（grep 检查：欠定域条件段只引用 conditions.json 的 empty 状态）
4. personal-07 条件段引用 conditions.json laptop 域 ≥5 条信号
5. commit message: "personal-battery: PB-02 question files (8 domains, format aligned to Q6/Q7)"
