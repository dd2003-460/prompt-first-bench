# TASK-ATLAS-CE · idea-lit-atlas 结构化库+匹配+可视化（C1-C5）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过
5. 本任务不需要联网搜索（本地数据为主）：arXiv 增量仅用 arXiv 官方 API（export.arxiv.org），禁止凭记忆给文献编号，每个新编号必须来自 API 返回

## 背景（唯一指令来源）

D 要 idea 库 × 文献库相关性挖掘 + 可视化 + 结构化库，永动机制。代码落 `pfb/scripts/atlas/`（litdb 同构位置）。

## 数据源（只读）

- idea 主库：`/Users/a1-6/Desktop/workspace/pfb/modules/IDEA-INDEX.md`（59 条，markdown 表格，含 arXiv 注记）
- idea 原始语料：`/Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-academic-AI/raw/ideas-2026-03-themed.json`（808 条，混 cron 心跳需清洗）
- 文献库：`/Users/a1-6/Desktop/workspace/pfb/scripts/litdb/litdb.sqlite`（papers 表 1073 篇，FTS5 索引 papers_fts）

## 交付物（5 文件，全在 pfb/scripts/atlas/）

1. `build_lib.py` — 建 `atlas.sqlite` 三表：
   - `ideas(id, short_name, status, theme_tags, source)`：IDEA-INDEX 59 条 + themed.json 清洗（只留含命题/假说/机制描述的，目标 50-150 条）
   - `papers(arxiv_id, title, abstract, year, source)`：从 litdb papers 表导入
   - `links(idea_id, paper_id, relation, score, evidence)`：种子=IDEA-INDEX 里已有的 arXiv 注记（格式如 `arXiv:2412.13194`）
2. `match.py` — BM25（FTS5）+ 关键词共现打分，每 idea×paper 算 score 写 links（relation 初判：撞车/近邻/支撑）。中文用字符 bigram 分词（FTS5 unicode61 不分中文词）。负对照：构造 1 个无关 idea 文本验证 top-k score 显著低。
3. `viz.py` — 读 atlas.sqlite 生成 `out/viz.html`（单文件离线 HTML，vis.js 或 cytoscape.js 内联，力导向图，idea 节点×paper 节点×relation 边，点击节点显示详情）+ `out/overview.png`（matplotlib：每 idea 关联文献数排行 + relation 分布）。只渲染 score>0.3 的边，全量边落 `out/links.csv`。
4. `arxiv_incr.py` — 按 idea theme_tags 生成 arXiv 查询词 → export.arxiv.org API 增量抓取（`state/last_seen.json` 去重）→ 新文献进 papers 表。限速 1 req/3s，单次最多 20 篇。
5. `atlas_cycle.py` — 串联 build_lib(幂等)→arxiv_incr→match→viz 入口，幂等（重跑 links delta=0）。

## 硬约束

- 不联网搜索（仅 arXiv 官方 API）；不训练/微调；不改 litdb 原库（只读导入）
- 幂等：build_lib/match 重跑不重复插行（INSERT OR REPLACE / 唯一键）
- git：显式路径 add `pfb/scripts/atlas/` + `pfb/tasks/TASK-ATLAS-CE.md`，commit+push

## 验收（自验后报告）

- [ ] `sqlite3 atlas.sqlite "SELECT COUNT(*) FROM ideas; SELECT COUNT(*) FROM papers; SELECT COUNT(*) FROM links;"` 三表非空
- [ ] 每 idea 平均 ≥3 关联文献（种子+匹配）
- [ ] `out/viz.html` + `out/overview.png` 存在（png >10KB）
- [ ] 负对照 idea 的 top-k score < 正例 50%
- [ ] atlas_cycle.py 重跑 2 次 links 行数 delta=0
