# TASK-PB-14 · 03 域（汽车）汉EV 价格回灌重算

> origin: ai · 2026-12-09 · 唯一指令来源
> 背景：PB-13 双源外部验证（Perplexity+ChatGPT，12 URL）发现 03 域 C2 比亚迪汉EV 2026 的
> PB-9 ③级估计（¥22万）偏高 7–18%。实际指导价 17.98–20.48万（按配置）。
> 本任务把修正回灌到 03 域成本侧相图，重算 C2 vs C3 刀锋边界。

## 数据源（一手事实，先读）
`pfb/bench/personal/phasediagrams/personal-13-external-verify.md`
其中 03 域行：
- C2 比亚迪汉EV 2026纯电：指导价 17.98万(705KM闪充尊贵) / 18.78万(705KM闪充尊荣) / 20.48万(635KM领航)
- C3 特斯拉 Model 3 2026后驱：指导价 23.55万（吻合，无需改）
- 来源 URL：autohome.com.cn/5499/23019/price.html, modiauto.com.cn/zixun/23068.html

## 要做的事
1. 读 `pfb/bench/personal/phasediagrams/personal-03-phase.md`（03 域成本侧相图）
2. §3 候选表：C2 比亚迪汉EV 价格从 ¥22万 改为 **17.98–20.48万（按配置）**，
   标注"PB-13 双源外部验证修正（原 22万 偏高 7–18%）"
3. §5 敏感性：C2 vs C3 边界按 **17.98万 和 20.48万 两个端点**重算（相图风格，离散化价格带，
   不是取单点）——原"2-3% 刀锋、二选一待 D 定价"的窄边界，C2 降价后领先幅度扩大到
   约 4.8–5.6万，判断是否仍为刀锋还是转为 C2 稳赢
4. §6 边界声明：更新 C2 vs C3 的定性（刀锋→稳赢，或仍刀锋但幅度收窄），
   写明"PB-13 外部验证后，C2 优势不再依赖 D 定价，公开指导价即可定边界"
5. 若 `personal-03-utility.md` 引用了 C2/C3 边界（top1=C1 不受影响，但限购区注记可能要更新），同步
6. 重跑相关脚本（若有 pb12_utility_03.py 或 phase 重算脚本），确认输出与文档一致
7. 自验：C2 价格带在 §3/§5/§6 三处一致；top1=C1 不变（C1 是不限购区赢家，不受 C2/C3 影响）

## 约束
- 只改 03 域文件（personal-03-phase.md / personal-03-utility.md / 相关脚本），显式路径 git add
- 禁止 git add -A（其他域可能有并行改动）
- 无网络（数据已从 PB-13 落盘文件取，不需再查）
- commit message：`pb14: 03-domain 汉EV price correction (PB-13 external verify, 22万→17.98-20.48万) + C2/C3 boundary recompute`

## 验收
- §3/§5/§6 C2 价格带三处一致（17.98–20.48万）
- C2 vs C3 边界按双端点重算，定性更新落盘
- top1=C1 不变（机械核验）
- 脚本重跑 exit=0，输出与文档一致
- 单 commit，显式路径
