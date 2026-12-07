# _shared-data · G-think-mechanism module 级无归属文件登记
# origin: ai · 2026-12-08 · 登记代替搬迁（不移动 module 级 research/ 与 data/ 内任何文件）

## research/（5 项，跨单元共享调研）
| 文件 | 主题 | 主要受益单元 |
|---|---|---|
| `research/autoresearch-landscape-nontraining-20261124.md` | autoresearch 非训练分支调研 → pfb idea 映射 | autoresearch-sm |
| `research/metacognition-rsi-survey-20261122.md` | 元能力/自我认知/RSI 文献调研（arXiv 滚雪球两轮） | d-general-judgment / rsi-pilot |
| `research/sim-guard-rsi-applicability-20261201.md` | SIM/GUARD (Google RSI) 对 pfb 体系适用性映射 | rsi-pilot / autonomous-reliability |
| `research/sim-memory-verdict-format-v0.md` | 判决节四字段格式规范 v0（SIM 记忆落地） | rsi-pilot（gap-registry 配套） |
| `research/harm-diff-sop-v0.md` | 臂接受伤害 diff SOP v0（GUARD 落地） | 全体做 A/B 臂的单元 |

归属说明：这 5 项是 module 级共享调研（多单元引用），未按 research-unit-spec 落到单个单元内，
故在此登记物理位置；各单元 data.md 如需引用按相对路径 `../research/<file>` 指过来。

## data/（1 项）
| 路径 | 内容 | 说明 |
|---|---|---|
| `data/cards/` | 卡片镜像目录（`learn-to-think/exp03-armc/`、`think-mechanism-paper/{draft,pilot,receipts}/`） | **2026-12-08 核查：目录树存在但 0 个文件**（find -type f 为空）。属历史卡片机制的空壳残留；正本在对应单元内（learn-to-think/exp03-armc/、think-mechanism-paper/draft|pilot|receipts/）。登记不删除。 |

## 不登记项（澄清）
- 单元级 data/ 目录（各单元内）归各单元自己的 data.md 管，不在本文件范围。
- persona-advisor/runs/ 与 state.json 由活跃 cron 写入，本文件只登记不触碰。
