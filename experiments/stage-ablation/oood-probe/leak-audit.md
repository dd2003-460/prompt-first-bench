# 无泄漏审计（leak-audit.md）
# origin: ai

审计对象：声明「无泄漏 + 标准原题下，8-run union 协议 = 54/56 = 0.9643」
审计方式：独立只读审计（2026-12-17，ai subagent，不联网）
fresh8 = r201–r208（`sm-t0-mech8-gs-r201..r208.json`，mtime Dec 16 10:21 – Dec 17 00:54），union = `sm-fresh8-union.json`（2726 节点，mtime Dec 17 00:56），判分 = `pernode-fresh8-union.json`（54/56，mtime Dec 17 06:15）。

## 审计范围（检查了哪些文件，列路径）

生成侧：
- `oood-probe/run_t0_mech8_gs.py`（runner，165 行全文）
- `oood-probe/s1/prompts.py`（P1H_INDEX 基础模板 + overlay 拼接逻辑，:107/:142/:152-160）
- `oood-probe/s1/prompts/p1h_index_t0_overlay.md`（现行版）+ `.bak-pre-aprime` / `.bak-pre-aprime-real`（fresh8 期间生效的版本，两者 md5 相同 = 3126422e76446bfb73bc573fcb2a52ec）
- `oood-probe/s1/s5_pipeline.py` / `s5_state_machine.py` / `s5_core.py` / `s5_mixins.py` / `s5_mixins.py:647` / `ammo_provider.py:74`（gold 引用 grep）
- `/Users/a1-6/Desktop/workspace/pfb/modules/D-decomp-state-machine/scripts/*.py`（gold 文件加载 grep，零命中）
- 8 个 run 输出 `sm-t0-mech8-gs-r201..r208.json`（qid/cfg/question/wall_sec 逐一核对）

合并侧：
- `oood-probe/sm-fresh8-union.json`（与 r201–r208 逐节点多重集比对）
- `oood-probe/wait_final.sh`（Q8 系 union 构建参照）、`oood-probe/aprime_r1_arm.sh:34-50`（同族 union 构建参照）

判分侧：
- `oood-probe/chunked_judge.py`（80 行全文）
- `oood-probe/ruler/score_per_node_judge.py`（322 行全文）
- `oood-probe/judge-fresh8-union.log`（19 chunks × ≤150 节点，DONE 54/56）
- `oood-probe/pernode-fresh8-union.json`（56 verdicts，miss = N-1.1.2.2.3, N-2）

题面/gold 侧：
- `/Users/a1-6/Desktop/workspace/pfb/bench/questions/q0-deploy-27b.txt`（656B，mtime Dec 14 13:32）
- `/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md`（36146B，mtime Dec 14 14:32）、`tree.json`（56 节点，mtime Dec 16 21:54）
- `/Users/a1-6/Desktop/workspace/pfb/bench/gold/CHANGELOG.md`（v4 52→56 节点、v5 题面三改记录）
- git log：`bench/gold/tree.md` 最后一次变更 = commit 54bee8f96（12-14 14:32）；`tree.json` 最后变更 = 35f2ab281（12-16 21:54，仅 vars/label 机械补全）

## 逐环节结论

### 1. 题面 —— 无泄漏

**结论：无泄漏。**
- 证据 1：`run_t0_mech8_gs.py:58` `q = open(f"{AB}/../../bench/questions/q0-deploy-27b.txt").read().strip()` —— 题面从标准原题文件读取，非内嵌改写；`run_t0_mech8_gs.py:59` 还有正面断言 `assert "【前提审计】" not in q`。
- 证据 2：逐字节比对 r201 落盘 `question` 字段 == `q0-deploy-27b.txt` 原文（python 比对 True），即 8 个 run 实际收到的题面与标准原题一致。
- 证据 3：题面文件 mtime Dec 14 13:32（gold v5 题面三改 commit 3301d2a37 同日 13:35 落库），早于 fresh8 全部 run（Dec 16 起）；内容为「27B 本地部署 + 90:9:1 + 128K + 通过率非 100% + 相同预算总吞吐最高」，末行显式声明「此 prompt 不指定候选硬件列表和权重精度，由 subagent 自行调研」——无任何 gold 树结构/节点/因子提示。

### 2. 分解（生成配置）—— 无泄漏

**结论：无泄漏。**
- 证据 1（runner 无 gold 加载）：`run_t0_mech8_gs.py` 全文 165 行，仅读题面文件（:58）与 overlay 路径（:36），无任何 `bench/gold` / `tree.md` / `tree.json` 打开或引用。
- 证据 2（pipeline 无 gold 加载）：`grep "bench/gold|tree\.md|tree\.json" s1/*.py` 零命中；`modules/D-decomp-state-machine/scripts/*.py` 同样零命中。`s1/` 内所有 "gold" 字样均为注释（如 `s5_mixins.py:647` 「只用模型自声明因子…不引入任何 gold 因子」、`ammo_provider.py:74` 「general 域知识注入, 非 gold 结构抄录」），无一处是代码路径。
- 证据 3（prompt 内容干净）：fresh8 期间生效的 overlay = `p1h_index_t0_overlay.md.bak-pre-aprime`（17 行→实为 15 行正文），内容 = T0 域通用门禁（标称→有效机制链 + 轴1–4 + 数据流/资产/业务输入门禁），全部为「物理退化轴」通用判据，不含任何 gold 节点编号（N-x.y）、gold 因子名或 gold 树结构。基础模板 `_FALLBACK_P1H_INDEX`（`s1/prompts.py:107`）同为通用分解规则（正交性/深度判据/硬停门禁 a-g），无 gold 结构。
- 证据 4（runner 自带泄漏负断言）：`run_t0_mech8_gs.py:50-53` 在 import 后断言 9 个已知泄漏短语（`util=(AI/ridge)`、`cuBLAS`、`参数流/中间结果流/状态缓存流`、`≥5%` 等）不在 P1H_INDEX 中——机制上把「de-golded」做成了启动门禁。
- 证据 5（overlay 时间线）：现行 overlay 今天 10:51 被改（追加 (a′) 标量系数展开律，仅 aprime 臂用），但 fresh8 的 8 个 run 全部在 Dec 16 10:21–Dec 17 00:54 完成，早于该修改；`.bak-pre-aprime` 与 `.bak-pre-aprime-real` md5 一致且不含 (a′)，即 fresh8 用的是未含 a′ 的版本。a′ 本身也只是通用形态门禁（「公式含无量纲系数须分解」），不含 gold 内容。
- 备注：8 个 run 的 `qid`（oood-s4-t0-mech8-gs-sm-r201..208）、cfg（max_nodes=320, max_depth=6, use_general_stages=true, 各 gate=false, mech8-maxnodes160）与 union 落盘 cfg 一致，run 间无 gold 参与痕迹。

### 3. 合并 —— 无泄漏

**结论：无泄漏（纯 union，已数值验证）。**
- 证据 1（数值验证，最强）：将 r201–r208 的 `nodes` 按序拼接后与 `sm-fresh8-union.json` 逐位比对——**claim 序列 2726/2726 完全一致**（有序拼接，仅 id 加 `U{run序号}-` 前缀重编号，2326 个节点匹配 `U\d+-` 模式，其余为 run 内 id 本身带点号的深层节点），claim 多重集相等。即 union = 8 个 run 节点的纯有序拼接 + id 改名，无增删、无挑选、无 gold 参与。
- 证据 2（构建代码参照）：fresh8 的 union 构建脚本未在目录中找到落盘（疑为内联 python 执行，`sm-fresh8-union.json` 无 `_run` 字段、`audit_source: null`），但同目录两个同族构建器 `wait_final.sh:32-50`（Q8 8union）与 `aprime_r1_arm.sh:34-50`（aprime 8union）均为纯 `for rep: nodes += d['nodes']` 拼接 + `_run` 打标，代码中零 gold 引用；且证据 1 的直接数值验证已覆盖 fresh8 实际产物，不依赖构建脚本落盘。
- 证据 3：union 的 `question` 字段与 r201 逐字节一致，`cfg` 与 run 一致——合并环节未替换题面或配置。
- 备注（非泄漏问题）：union 构建脚本未落盘是可复现性瑕疵（外部审查者可要求补存构建命令），但产物本身已可独立验证为纯拼接。

### 4. 判分 —— 无泄漏（gold 仅作为判分输入，符合允许口径）

**结论：无泄漏（gold 只进判官 prompt 作为「标准答案参照」，候选节点集合未被 gold 过滤/挑选）。**
- 证据 1（候选集合不被 gold 触碰）：`chunked_judge.py:36-40` 把 run 的 2726 节点按 150 个切块，**每块原样**写入临时 run 文件交给判官，候选集合的构造只涉及切片，不涉及 gold；`chunked_judge.py:52-58` 命中 = 任一块判 hit 的并集（`all_hits` 只按 `v.get("hit")` 累积），gold 只决定「问哪些 gold 节点」，不决定「看哪些候选节点」。
- 证据 2（判官 prompt 是正常判分输入）：`ruler/score_per_node_judge.py:74-96` NODE_PROMPT = gold 节点 label+卡片（:82-85，卡片截断 1200 字符）vs 模型节点树全量（`render_model_nodes` :64-71，逐节点 id/level/claim/source 平铺）——正是「gold 节点描述 vs 候选节点」的标准覆盖判分输入，属允许口径。
- 证据 3（无检索/短路偏置）：`chunked_judge.py:42-45` 调判官时只传 `--run/--gold/--out/--sleep`，未传 `--mech`（机械谓词短路，:310）、`--align`（:312）、`--retrieve-k`（:314，检索式 top-K 只放语义相关候选）——即 fresh8 判分走的是全量候选 + 纯 LLM 判定路径，没有任何「gold 相似才看」的召回侧过滤。
- 证据 4（gold 版本时序）：判官默认 gold = `pfb/bench/gold/tree.md`（`chunked_judge.py:16`、`score_per_node_judge.py:32`），56 节点（ASCII 树解析 56 个 id，与 `pernode-fresh8-union.json` 的 56 verdicts 一致）；tree.md 最后变更 commit 54bee8f96（12-14 14:32），早于判分时刻（Dec 17 06:15）三天，期间无变更。`tree.json` 在 12-16 21:54 有过一次机械补全（vars/label 符号），但该文件不在本判分路径上（判分只读 tree.md），不影响 54/56。
- 备注（轻微）：chunked_judge 的落盘输出不含 gold 指纹（`score_per_node_judge.py:290` 的 `gold_fingerprint` 只写在被 chunked_judge 删除的临时 chunk 输出里，见 `chunked_judge.py:60-62`），无法从产物直接复核当时所用 tree.md 哈希——但由 mtime + git log 时序可推断无变更。建议后续让 chunked_judge 透传 gold_fingerprint。

## 总体判定

**无泄漏成立**：题面为标准原题（逐字节一致 + 无结构提示）、分解 prompt（基础模板 + pre-aprime overlay）零 gold 引用且 runner 自带泄漏负断言、合并经数值验证为 8 run 纯有序拼接（2726/2726 一致）、判分中 gold 仅作为判官的标准答案参照输入而候选节点集合全程未被 gold 过滤或挑选；两处非泄漏瑕疵（union 构建脚本未落盘、判分产物缺 gold 指纹）建议补齐但不影响 54/56 = 0.9643 的无泄漏声明。

## 瑕疵修复记录（2026-12-17 10:58 lead 执行）
- 瑕疵① 已修：`build-fresh8-union.sh` 落盘（等价重建脚本），重建 2726 节点与原产物 claim 序列 2726/2726 完全一致（验证通过）。
- 瑕疵② 已修：`chunked_judge.py` 输出新增 `gold_fingerprint`（gold 文件 sha256 前 16 位），备份 .bak-pre-fingerprint。后续所有 chunked 判分输出自带 gold 指纹。
