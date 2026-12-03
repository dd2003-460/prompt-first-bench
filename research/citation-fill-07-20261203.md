# origin: ai — 07 节引用补全台账（投稿前外查清单）

> 2026-12-03 · local-first 补全 07_related-work.tex 的 8 个 `\citep{TODO:...}` 占位。
> 硬规则：只用本地已有资料填；本地无 arXiv ID 的一律标 UNRESOLVED，绝不编 ID/作者。
> 提交：commit 075316a9a（07_related-work.tex + refs.bib）。编译 pdflatex 3 轮 0 error，12 页。

## 判定口径
- **可填** = 本地文件同时给出 arXiv ID + 标题 + 年份 → 抄进 refs.bib，标 `note={verified-from-local:<文件名>}`。
- **UNRESOLVED** = 本地只有标题/年份、无 arXiv ID → 保留 `\citep{TODO:...}` + 行内 `% UNRESOLVED` 注释。
- 缺口确认复查（换关键词 counterfactual/de-bias/self-preference/HPO/mirror/favorite/psych 全扫 B-pipeline research + pfb/research + paper/）：6 个 UNRESOLVED 确认本地无 arXiv ID，非"没找对地方"。

## 已填（2 个，带 arXiv ID + 来源）
| bib key | arXiv ID | 标题 | 本地来源 |
|---|---|---|---|
| panickssery2024 | 2404.13076 | LLM Evaluators Recognize and Favor Their Own Generations | t26-prompt-style-research.md (R16) + SELF-BIAS-COLLISION-CHECK-20261123.md |
| autoresearch2026 | 2603.24647v5 | Can LLMs Beat Classical HPO? | collision-check-thesis-20261203.md (L2) |

⚠️ 两条仍需外查补全：panickssery2024 作者本地只给姓氏（Panickssery/Bowman/Feng），需补全名；autoresearch2026 作者本地无（标 Anonymous），需外查。

## UNRESOLVED（6 个，保留 TODO，投稿前外查）
| 占位 key | 标题（本地来源） | 日期 | 缺什么 |
|---|---|---|---|
| TODO:mitigatingbias2024 | Mitigating the Bias of Large Language Model Evaluation | 2024-09 | arXiv ID + 作者 |
| TODO:twoways2026 | Two Ways to De-Bias an LLM-as-a-Judge | 2026-05 | arXiv ID + 作者 |
| TODO:virdire2026 | VoirDire: Counterfactual Calibration for LLM-as-a-Judge | 2026-10 | arXiv ID + 作者 |
| TODO:playfavorites2025 | Play Favorites | 2025-08 | arXiv ID + 作者 |
| TODO:breakingmirror2025 | Breaking the Mirror | 2025-09 | arXiv ID + 作者 |
| TODO:minipsych2026 | mini-psych-agent | 2026-11 | 标题 + arXiv ID + 作者 |

标题/日期出处：collision-check-thesis-20261203.md（L1 表 line 21/24/26；矛盾加深推理节 line 104；L2 初判节 line 62）。

## 外查通道（sub 无网络，由 Lead 走 ego-browser）
- 6 篇按上表标题去 arXiv 搜 → 落 arXiv ID + 全作者 + 确切年份 → 回填 refs.bib（把 TODO key 换成正式 key，去掉 07 节对应行内注释）。
- 顺带补 panickssery2024 全名 + autoresearch2026 作者。
- 注意：lit-survey/ 全局目录本机不存在（仅 pfb/modules/B-pipeline-ablation/archive/legacy-lit-survey），本次未从中取到元数据。
