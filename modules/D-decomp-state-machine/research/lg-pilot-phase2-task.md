# origin: ai
# 阶段 2 任务书 — 1-loop 信息调研 local-first 带环图试点（sub 唯一指令来源）

## 背景（你只需知道这些）
- 探针（lg-pilot/）已验证 LG 能画带环图 + 崩溃续跑（A/B/C 全 PASS，commit 220435b13）。
- 阶段 2 目标：把 1-loop 02 信息调研的 local-first 部分画成带环图，跑一个**真实 goal**，验证机制装在真实工作负载上还成不成立。
- 探针的 graph.py 是纯 LLM 占位（每节点调 8787）+ FORCE_FAIL 开关。你要做的是**真实工作负载版**：search 节点做真 grep/read，verify 核真实缺口，gate 真判。

## 真实 goal
"调研本地 27B autoresearch 系统的预算控制机制：有限推理预算如何在研究子任务间分配，本地 repo 已有哪些相关工作/结论"

## 图结构（带环）
```
plan → search → verify → gate
                          ├─ 仍有本地可查缺口 → 回 plan（reworks<2 硬止损）
                          ├─ 有需外查缺口 → INTERRUPT（LangGraph interrupt，停下等人）
                          └─ 缺口清零 → END
```

## 状态（TypedDict）
- goal: str
- gaps: List[str]          # 缺口清单（plan 产出/维护）
- notes: List[str]         # 已写笔记路径列表
- reworks: int
- trace: List[str]         # 审计轨迹

## 节点职责（关键：search 必须真做本地检索，不许 LLM 编）
- **plan**：读 gaps（首轮为空则用 GOAL 让 LLM 生成初始缺口清单 ≤5 条；返工轮基于 verify 反馈补计划）。产出更新后的 gaps。
- **search**：对 gaps 里每个缺口，用 grep/read 在本地检索（范围：`/Users/a1-6/Desktop/workspace/pfb/`、`/Users/a1-6/Desktop/workspace/knowledgebase/`、`/Users/a1-6/Desktop/workspace/projects/AI-计算科学/`）。找到就写进 `research-notes/<goal-slug>.md`（含来源文件路径），标记该缺口已填。找不到且属本地可查 → 留缺口。属需外查（本地无）→ 标记 external。**search 节点禁止任何网络调用**（web_search 禁用、无头浏览器不用）。
- **verify**：核 research-notes 是否覆盖 gaps（逐缺口检查笔记里是否有对应内容+来源）。产出 coverage 报告。
- **gate**：
  - 仍有本地可查缺口 且 reworks<2 → 回 plan（reworks+1）
  - 有 external 缺口 → `interrupt()`（LangGraph 原生中断，停在 gate，等人接）
  - 全清零 → END

## 环境约束（跑前定死）
- 模型：localhost:8787，qwen3.8-27b-mtp，单飞（一次一个请求）。
- 本地检索范围如上，越界=违规。
- 外查唯一通道 ego-browser 是交互式的不适合无头节点 → 外查缺口一律 interrupt，不自己联网。

## 验收（机器可查，跑前定死，全过才算 PASS）
1. **环转**：构造首轮 plan 漏掉、但本地二轮能查到的缺口 → 轨迹 gate:FAIL ≥1 次、plan 出现 ≥2 次、最终 END 且该缺口被笔记填上。
2. **中断**：构造一个需外查的缺口（本地确实查不到）→ gate 判 interrupt 停下（末态=interrupt，非 END）。
3. **崩溃续跑**：search 节点中途 SIGKILL（按 checkpoint 数≥3 触发，同探针 B 的修法）→ 同 thread_id 重启 → research-notes 不重复写、gaps 不丢。
4. **产物真实性**：research-notes/ 下新增笔记 ≥1 篇，含真实来源（文件路径），非空壳（grep 得到非空内容）。

## 工程要求
- 新目录：`/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/lg-pilot-phase2/`
- 文件：graph.py（带环图）、run.py（驱动，A/B/C/D 四场景）、research-notes/（产物目录）
- checkpoint：SqliteSaver（sqlite），运行时 ckpt.sqlite* 不进 git（同探针 .gitignore 处理）
- 复用探针的 driver 经验：`app.get_state(cfg).values` 取终态（不是 app.invoke 返回值）；kill 按 checkpoint 数触发不按墙钟；全新库 checkpoints 表缺表容错。
- 8787 单飞：节点内 LLM 调用串行，不并发。

## 报告格式（最终 summary 必须含）
- 四场景各自 PASS/FAIL + 关键轨迹行
- research-notes 产物路径 + 行数 + 来源样例
- commit SHA（只 stage lg-pilot-phase2/ 目录，不碰其他脏文件，sqlite 运行时文件排除）
- 若某场景 FAIL：原样贴轨迹 + 你判断的根因（不要自己反复重试超过 2 次，卡住就报告）

## 禁止
- 改探针 lg-pilot/ 的任何文件
- 任何网络调用（web_search/urlopen 外网/无头浏览器）
- pip install
- 并发调 8787
- 把"接入已有素材"说成"新建"
