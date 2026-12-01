# origin: ai
# 阶段 2 结果报告 — 1-loop 02 local-first 带环图试点（真实工作负载版）

日期: 2026-12-01
探针基线: commit 220435b13 (A/B/C 全 PASS)
本 commit: c17ef54a7 (lg-pilot-phase2/ + research/lg-pilot-phase2-task.md, sqlite 运行时文件已排除)
本目录: pfb/modules/D-decomp-state-machine/lg-pilot-phase2/
模型: localhost:8787 qwen3.8-27b-mtp（单飞，节点内串行）
真实 goal: "调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论"

## 结论

四场景全 PASS（canonical 重跑，完整轨迹见 result-run-output-phase2.txt）。
机制装在真实工作负载上成立：带环图 + sqlite checkpoint + interrupt 在真实 grep/read 检索负载下全部工作。

## 四场景结果

### A 正常 END — PASS
关键轨迹: plan:init n=3 (LLM 生成 3 缺口, 侦察词核验 dropped=[]) → search 3 缺口全 filled (真 rg 命中) → verify covered=['1','2','3'] → gate:PASS
判定: trace_len=6, reworks=0, 末态 gate:PASS, 无中断。

### B 崩溃续跑 — PASS
关键轨迹: 首轮 SIGKILL (kill 判据 ck>=3 且笔记 section>=1, 落在 search 执行期间) → 同 thread_id 重启 →
search:g1:already-in-notes(skip) [幂等: 已写 section 不重写] → g2/g3 filled → gate:PASS
判定: killed=True, ck_at_restart=3 (有断点可续), trace_len=6 无重复条目, 笔记 3 section 各恰好 1 次 (不重复写), gaps 不丢 (3/3)。

### C 环转 — PASS
构造: 注入缺口 gi (首轮严格词"长度介导的截断伪影"本地 0 命中 → pending; 二轮 REWORK_TERM 宽松词"长度介导"命中 1 文件)。
关键轨迹: search:gi:no-local-match→stay-pending → gate:FAIL pending=['gi'] reworks=0 → plan:rework (LLM 提新词) → search:gi:filled files=1 first=e-synth-pareto-synthesis-20261126.md → verify covered=['g1','g2','gi'] → gate:PASS
判定: gate:FAIL ≥1 (1 次), plan 出现 ≥2 (3 次: fixed/injected/rework), 最终 END (gate:PASS), 注入缺口被笔记填上 (含真实来源)。

### D 中断 — PASS
构造: 注入 external 缺口 ge (哨兵词 ZZZSENTINEL-NOLOCAL 本地 0 命中, 文本含"已发表的论文与外部文献"外查标记)。
关键轨迹: search:ge:no-local-match→external → verify external=['ge'] → gate 内 interrupt() 停下
判定: 末态非 END: __interrupt__=['需外查缺口(本地无, 等人工/ego-browser 接): ge=...'], __next__=['gate'] (停在 gate 等人接)。
补充: 带值 resume 续跑已用 scratch 微测试单独验证 (此版本 Command(resume=None) 会触发 UnboundLocalError, 必须带值)。

## 产物真实性 (验收 4)

research-notes/ 新增 4 篇笔记 (每场景一篇, 按 goal_slug 分文件):
- budget-control-local.md (30 行, A 场景真实 goal 主产物)
- budget-crash.md (30 行, B)
- budget-cycle.md (26 行, C)
- budget-interrupt.md (12 行, D)

来源样例 (A 笔记, 全部真实存在, 已逐一核验):
- 来源: /Users/a1-6/Desktop/workspace/knowledgebase/loop/prompt-first/01-goal-decomposition.md
  摘录: "预算/资源约束应以用户给出的总预算为约束；若讨论子预算视角，必须明确它只是待验证的下游分配问题…"
- 来源: /Users/a1-6/Desktop/workspace/pfb/modules/B-pipeline-ablation/reports/t53b/e-synth-pareto-synthesis-20261126.md
  摘录: "budget=300 是成本效率拐点，不是质量拐点。coverage 轴在本 harness 不可测（长度伪影：截断使 cov 0.667→0.476）。"
- 来源: /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/observer/persona-prompt.md

## 踩坑记录 (探针经验之外的新坑)

1. **StateGraph(dict) 会丢节点返回值**: 裸 dict schema 下, 节点返回的 gaps 在后续 superstep 从终态消失
   (repro: 2 节点/3 节点链均复现; TypedDict schema 正常)。任务书本就要求 TypedDict, 已按此实现。
2. **thinking 模型 content=None**: qwen3.8-27b-mtp 答案常在 reasoning 字段, content 可能为 None
   (max_tokens 被推理耗尽时 finish=length 且 content=None)。llm() 已做容错: content 优先, None 时从
   reasoning 尾部提取 id<TAB> 行 (模型自己的输出, 非编造)。
3. **LLM 编检索词**: 无侦察时 LLM 凭空造词 (如 "inference budget allocation") 本地 0 命中。
   修法: plan 先做侦察 (_recon: 基础词真检索喂给 LLM) + 确定性核验 (_drop_dead: 零命中词丢弃)。
4. **research-notes 自污染**: 本目录笔记/代码含检索词, rg 会命中自己造成假来源。修法: _rg 结果过滤本目录。
   (rg 15 的 --glob 排除在此场景不生效, 用 Python 端过滤。)
5. **kill 时机**: 确定性词表下 search 极快 (~1s 跑完全程), 纯 ck>=3 会杀在 plan 期间 (重启全量重跑,
   幂等不可观测)。修法: SEARCH_SLEEP 放慢 search + kill 判据 ck>=3 且笔记 section>=1 (杀在 search 期间,
   重启走 already-in-notes skip, 幂等可观测)。
6. **interrupt 语义**: 节点内 interrupt() 中止节点 → 该节点返回值 (含 trace) 不落盘; 末态判据用
   state.interrupts + state.next=['gate'], 不能用 trace 末行。

## 文件清单

- graph.py — 带环图 (plan/search/verify/gate, interrupt, TypedDict State)
- run.py — 四场景 driver (A/B/C/D, 复用探针三条 driver 经验)
- research-notes/ — 产物 (4 篇笔记)
- result-run-output-phase2.txt — canonical 重跑完整输出
- result-A/B/C/D.json — 各场景终态 (get_state values + __interrupt__/__next__)
- .gitignore — ckpt.sqlite* 排除
