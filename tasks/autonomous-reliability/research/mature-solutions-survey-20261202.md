# 调研 — 长时程 agent 可靠性/judge 校准的成熟方案（2026-12-02）

# origin: ai
# 触发: D 质疑"你做的工作感觉不 general，你有调研吗" —— 此前 autonomous-reliability 的 T2 漂移探针、
# Goal Contract 等设计只有本地一手数据 + ChatGPT 单一外部视角，跳过了 GitHub/arXiv 成熟方案（违反工具优先红线）。
# 本文件补齐 arXiv 侧调研（GitHub 侧待补）。

## 方法
ego-browser 打开 arxiv.org 搜索页（本机 IP 被 export.arxiv.org API 403 挡，浏览器网络栈可用），
9 组查询，命中 407/160/240/2/36/53/6/55/5 条，逐组取 top 标题，最相关 2 篇抓全文 HTML 落盘。

## 核心命中（与本系统任务表逐条对位）

| arXiv | 标题 | 与本系统对位 | 成熟度信号 |
|---|---|---|---|
| **2507.15903** (FAIA 2025) | HalMit: Progressive Generalization Bound Exploration and Watchdog Monitor | **T2 漂移探针的成熟版**。黑盒 watchdog：概率分形采样动态生成查询探测 agent 泛化边界，检测幻觉，不需白盒。我的 T2=固定 12 锚点 Hamming 距离，是它的简化特例（固定锚点 vs 动态查询探索）。方向被独立验证，但设计空间比我推的大：动态查询生成、收敛性研究、消融 | 已发表（FAIA），有实验 |
| **2611.37168** | What Improves, Who Drives It: A Roadmap Towards Reliable Recursive Self-Improvement | **autonomous-reliability goal 的正面对标**。RSI 可靠性路线图：agent 改进扩展到模型/harness/环境的持续更新，反馈获取利用自动化。全文 1.2MB 已落盘，待深读提取设计模式 | 2026-11，路线图性质 |
| 2508.02994 | When AIs Judge AIs: The Rise of Agent-as-a-Judge Evaluation for LLMs | judge 校准线（T1/T2）的评测范式综述 | 综述 |
| 2611.09113 | Authorization Drift in LLM Agents: Boundary Compliance in Multi-Step Tool Use | **T5 Goal Contract 的对标**：多步工具使用的边界合规漂移评测。"授权漂移"≈我的"目标漂移"，已有评测方法 | 2026-11 |
| 2610.22316 | Learning to Steer LLM Agents and Multi-Agent Systems | 军师/监督者角色：steer 而非 takeover | 2026-10 |
| 2603.14011 | Sovereign-OS: A Charter-Governed OS for Autonomous AI Agents with Verifiable Fiscal Discipline | **军师 charter 治理的对标**：charter 治理 + 可验证财政纪律（≈我的预算/熔断 T10） | 2026-03 |
| 2605.22634 | Contractual Skills: A GovernSpec Design Framework for Enterprise AI Agents | 同上：契约化技能治理 | 2026-05 |
| 2609.33208 | WorldAgent: Verification-Guided Agentic Physical World Construction | 验证引导的构建（验收标准前置） | 2026-09 |

## 结论（general 层）

1. **方向被验证，方法是我的简化版**。漂移探针/watchdog 是成熟范式（HalMit 已发表），
   我从第一性原理推出的是它的固定锚点特例。"不 general"的根因 = 设计时不知道这个设计空间，
   所以错过了动态查询探索、收敛性分析这些维度。
2. **我的系统不是孤岛**。Goal Contract（T5）↔ Authorization Drift / Sovereign-OS charter 治理；
   预算熔断（T10）↔ Verifiable Fiscal Discipline；军师监督 ↔ Learning to Steer。
   每条自研设计都能在文献里找到对标物——说明分解出来的问题是真实的，
   但解法应该从文献的设计空间里选，不是从零推。
3. **修正调研纪律**：autonomous-reliability 后续任务（T5-T8）派发前，
   任务卡必须先附"文献对标"一节（本文件的对位表格式），无对标的自创设计要显式标注"文献空白"。

## 待办
- [ ] 深读 2611.37168（RSI roadmap）提取可靠性设计模式 → 映射到任务表（已派 sub）
- [ ] GitHub 侧调研：agent watchdog/monitoring 开源实现（HalMit 有无代码仓库、OpenHands/SWE-agent 的可靠性机制）
- [ ] 2611.09113（Authorization Drift）的评测方法 → T5/T7 的判据参考

## GitHub 侧补充（2026-12-02 同日，GitHub API 直查）

| 仓库 | stars | 对位 | 要点 |
|---|---|---|---|
| **UW-Madison-Lee-Lab/LLM-judge-reporting** | 89 | **T1/T2 的直接工具对标**：plug-in 框架，修正 LLM-judge 偏差 + 计算置信区间 | 学术 lab 出品；我的 T2 探针只报 Hamming 距离，没有置信区间/偏差修正层——这是可直接借的设计 |
| **cimo-labs/cje** (Causal Judge Evaluation) | 45 | T1 校准集对标：把 LLM-judge 分数对 oracle 标签做因果校准 + 有效不确定性 | 校准的因果视角，比我的"锚点翻转计数"更严格 |
| **doofzoff/SIMURG** | 108 | 漂移/退化检测：零泄漏在线检测 LLM 解码损坏 | "在线检测"模式 ≈ 我的漂移探针定位 |
| **aparnaa19/AgentForensics** | 14 | 军师/watchdog 对标：实时监控完整 agent 会话的取证框架 | 被动监控完整会话流 |
| HalMit 代码 | — | **无公开仓库**（GitHub 搜索 0 命中） | 方法可借鉴（分形采样动态查询），实现需自研 |
| OpenHands | 94.7k | harness 生态参考 | 不直接对位，作为 agent harness 生态坐标 |

**GitHub 侧结论**：judge 校准/偏差修正有现成学术工具（Lee-Lab 框架 + cje），
T1/T2 不必从零造——至少"置信区间 + 偏差修正"两层可以直接借用其设计。
watchdog 侧开源实现普遍年轻（<300 stars），无统治级方案，自研 watchdog 合理但应吸收 HalMit 的动态查询思路。
