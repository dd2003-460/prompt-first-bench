# idea · harness-evolution（harness 记忆/自进化调研）
# origin: ai · 2026-12-08 补写（据 research/ 调研报告反推，单元无独立 idea 原件——素材缺口）

## 命题（据报告反推，conf 降档）
pfb 的 agent harness 缺两块：①事实类记忆召回（"soc gate 之前多少"这类查不到）
②准则内化（"先调研复用"这类抽象准则靠 prompt 注入召不回来）。
调研目标：成熟方案（Mem0/Letta/MemGPT/DGM）能解决到哪一步，剩下多少必须自己做。

## 可证伪预言（报告 §3 关键判断，conf 0.8 为其自标）
- P1：装 Mem0 解决事实召回的一半，抽象准则不解决——准则要内化成默认行为（persona 层）。
- P2：DGM 式自进化太重（每变体跑 SWE-bench 级 benchmark 跑不起），
  可借鉴最小版 = prompt/规则改动 → pfb bench 验证 → 改动入 archive。
- P3：真正缺口在召回侧三件事：事实召回（Mem0/Letta）、准则内化（persona）、
  自主换页（模型自己决定加载什么规则，MemGPT 思路）。

## 状态
调研完成（2026-11-20），§4 四项待办（Mem0 LOCOMO 数字交叉验证 / Mem0 vs Letta 选型 /
DGM 小规模版可行性 / 与 unattended-longrun-framework 合并）无落盘完成记录——
素材缺口：待办是否执行未见于本单元文件。
