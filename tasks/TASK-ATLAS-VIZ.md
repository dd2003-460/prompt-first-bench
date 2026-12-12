# TASK-ATLAS-VIZ · idea-lit-atlas 可视化+增量+编排（C3-C5）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过
5. 本任务仅需 arXiv 官方 API（export.arxiv.org）增量抓取，禁止凭记忆给文献编号，每个新编号必须来自 API 返回

## 背景

批 A 已完成 build_lib.py + match.py（atlas.sqlite 三表 + 匹配 links 已落盘）。本批做可视化 + arXiv 增量 + 幂等编排入口。代码落 `pfb/scripts/atlas/`。

## 数据源（只读）

- `pfb/scripts/atlas/atlas.sqlite`：ideas/papers/links 三表（批 A 已建）
- `pfb/scripts/atlas/build_lib.py` + `match.py`：批 A 产出，编排时调用

## 交付物（3 文件，全在 pfb/scripts/atlas/）

1. `viz.py` — 读 atlas.sqlite 生成：
   - `out/viz.html`：单文件离线 HTML（vis.js 或 cytoscape.js **内联**进 HTML，不依赖 CDN，断网可开）。力导向图：idea 节点（蓝色，label=short_name）× paper 节点（灰色，label=arxiv_id+title 截断 30 字）× links 边（颜色按 relation：撞车=红/近邻=橙/支撑=绿/seed=紫）。点击节点弹详情面板（idea 显示 theme_tags+status；paper 显示 title+abstract 前 200 字+year）。只渲染 score>0.3 的边。
   - `out/overview.png`：matplotlib 双子图——左：每 idea 关联文献数排行（横向条形，top 20）；右：relation 类型分布（饼图）。中文用系统字体（macOS 用 PingFang SC，设 plt.rcParams['font.sans-serif']）。
   - `out/links.csv`：全量 links 导出（idea_id, paper_id, relation, score, evidence）。
2. `arxiv_incr.py` — 按 ideas 表 theme_tags 生成 arXiv 查询词（每 idea 取 2 个 tag 拼 `all:"tag1" AND all:"tag2"`）→ export.arxiv.org/api/query 增量抓取。去重：`state/last_seen.json` 存已见 arxiv_id 集合，新文献 INSERT OR IGNORE 进 papers 表（source='arxiv-incr'）。限速：请求间隔 ≥3s，单次运行最多抓 20 篇新文献。抓取后触发 match.py 对新文献补匹配。
3. `atlas_cycle.py` — 入口脚本，串联：build_lib(幂等)→arxiv_incr→match(幂等)→viz。每步打印耗时。整体幂等：连续跑 2 次，links 表行数 delta=0（arxiv_incr 无新文献时不增行）。

## 硬约束

- 不联网搜索（仅 arXiv 官方 API）；不改 litdb 原库；不改批 A 的 build_lib.py/match.py（只调用）
- 幂等：重跑不重复插行
- HTML 必须离线可开（JS 库内联，文件自包含）
- git：显式路径 add `pfb/scripts/atlas/` + `pfb/tasks/TASK-ATLAS-VIZ.md`，commit+push
- 写文件增量方式：先 viz.py 跑通 commit，再 arxiv_incr.py 跑通 commit，最后 atlas_cycle.py 跑通 commit（防 27b 输出上限截断）

## 验收（自验后报告）

- [ ] `out/viz.html` 存在且 >50KB（含内联 JS）；`out/overview.png` >10KB；`out/links.csv` 行数=links 表行数
- [ ] arxiv_incr.py 跑 1 次：state/last_seen.json 生成，papers 表 source='arxiv-incr' 行数 ≥0（无新文献=0 也算过，报告数字）
- [ ] atlas_cycle.py 连跑 2 次，第 2 次 links 行数 delta=0
- [ ] 报告：viz.html 文件大小、overview.png 尺寸、arXiv 增量抓到几篇、cycle 2 次 links 行数
