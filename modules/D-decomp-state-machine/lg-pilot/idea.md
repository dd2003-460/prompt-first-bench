# origin: ai
# lg-pilot 单元 · idea（补写 2026-12-08，抽自 research/lg-pilot-plan.md + lg-pilot-hypotheses.md 头部）

## 命题
LangGraph（LG）带环状态机能承载 1-loop 的"质疑-信息搜集-校验"机制：
v19 判 LG"不可用"是对**直线图**的判决，LG 的环表达力 + 崩溃续跑从未测过。
（来源：research/lg-pilot-plan.md "为什么做"节）

## 可证伪预言（假设表 H1-H5，见 research/lg-pilot-hypotheses.md）
1. **H1 条件节点不通过=带环**：gate FAIL 时条件边路由回 challenge，形成可转的环。
   反证：FORCE_FAIL_FIRST=1 下轨迹 challenge<2 或不终止。
2. **H2 崩溃可续跑**：SIGKILL 后同 thread_id 重启，从 sqlite checkpoint 断点续跑，节点无重复。
   反证：重启后某节点执行 >1 次或轨迹断裂。
3. **H3 LG 表达力足够**：质疑/返工/矛盾检测都能画成环+条件边；v19 失败是实现问题非表达力上限。
   反证：探针 A（正常跑通）挂 = 基础设施问题。
4. **H5 环会收敛**：reworks<2 硬止损下环不无限转。
   反证：轨迹长度失控（>8 节点不 END）。

## 置信度
命题 conf 0.8（探针 A/B/C 全 PASS 一手轨迹证据，commit 220435b13；H4 并发无竞态仅弱验证）。
