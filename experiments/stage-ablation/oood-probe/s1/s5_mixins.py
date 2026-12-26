"""
s5_mixins.py — s5 状态机类方法的 mixin 拆分 (M 层 2026-12-11).

从 s5_state_machine.py 抽出, 按职责分三组。DecompStateMachine 继承这三个 mixin;
跨组调用都落在主类保留的属性/方法上, MRO 干净无跨 mixin 方法调用。
s5_state_machine 顶部 re-export 这三个 mixin 名 → 外部 import 面不变 (M2)。
"""

import json
import re
import sys
import prompts
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from s5_core import NodeRecord, T27_MAX_GATE_ATTEMPTS, _t26_needs_formula_rework
from s5_core import T26_FORMULA_MARKER_RE  # 2026-12-12 修: _t26_formula_rework 引用它但此前漏 import
                                          # (NameError 被内部 try/except 吞掉 → T26 公式门禁 rework 一直静默失败)
from s5_core import _gate_h_audit_reason, GATE_H_ASSIGNED_RE  # gate(h) 叶子审计谓词
from s5_pipeline import _extract_json, decompose, search_node, verify_node
from synthesis import (
    synthesize_end2end_nodes,
    synthesize_elasticity_rank_nodes,
    variable_closure_gate,
)
from harness_backend import call_llm  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)

# g-mech 缺轴 stub 标记 (2026-12-13): stub claim 带此标记, 防 stub 套 stub 级联;
# 定义闸门 _incomplete_leaves 会把无 evidence 的 stub 当未完备叶子 → 定向修复模式
# 强制进 frontier 重拆, 拆出真 claim 后 stub 变父节点不再是叶子。
_GS_STUB_MARK = "〔待量化〕"

class DecomposeMixin:
    """分解层: L1 骨架/候选侦察/INDEX 分解。
    """

    def _decompose_l1(self, skip_if_seeded: bool = False, feedback: str = ""):
        """第 0 轮: L1 骨架——只取顶层正交维度（3-7 个），不往下钻。

        旧实现调 decompose()（P1_DECOMPOSE）要求模型一次拆出整棵多层树再全部标 L1，
        导致层级拍平：逐卡规格/公式推导混进第一层，S_alpha 层级贡献失真。
        现在用 P1_L1_SKELETON 专用 prompt，严格约束只输出顶层目录。
        feedback (2026-12-13 g-layer): 层门禁矫正反馈——L1 骨架未过正交/完备
        检查时重拆，把上一轮的问题+修复建议喂进 prompt。默认空 = 行为不变。
        """
        if skip_if_seeded and self.nodes:
            print(f"  [SM] L1 already seeded ({len(self.nodes)} nodes from checkpoint), skipping decompose", flush=True)
            return
        print("  [SM] L1 skeleton (top-level dimensions only)...", flush=True)
        from s5_pipeline import P1_L1_SKELETON, P1_L1_TEXT, P1_L1_MINIMAL, P1_L1_METHOD, P1_L1_METHOD_CHALLENGE, _extract_json
        if self.objective_mode == "text":
            prompt = P1_L1_TEXT.format(question=self.question)
        elif self.objective_mode == "minimal":
            prompt = P1_L1_MINIMAL.format(question=self.question)
        elif self.objective_mode == "method":
            prompt = P1_L1_METHOD.format(question=self.question)
        elif self.objective_mode == "method_challenge":
            prompt = P1_L1_METHOD_CHALLENGE.format(question=self.question)
        else:
            prompt = P1_L1_SKELETON.format(question=self.question)
        if feedback:
            prompt += (
                f"\n\n【层门禁矫正反馈（上一次顶层分解未通过检查）】\n{feedback}\n"
                "请据此修正分解：重叠的维度合并、缺失的维度（尤其例外/边界条件）补上。"
                "不要原样重复上次结果。")
        out, _ = call_llm(prompt, max_tokens=2048, temperature=0.7, top_p=0.95, retries=3)
        d = _extract_json(out or "") or {}
        # D-质询落盘（2026-11-16）：challenge 字段此前解析后直接丢弃，
        # 现在存到 self.challenge_log 并随 checkpoint 持久化——质询过程可审计。
        if isinstance(d.get("challenge"), dict):
            self.challenge_log.append({"layer": "L1", "question": self.question[:100], **d["challenge"]})
        # Decision 19: 模型自估计的终点目标函数——落盘到根节点，不进后续 prompt。
        # 角色：机器侧对照基准（G9 gold 维度集的免费替代初稿），不是刷分目标。
        objective = d.get("objective")
        if isinstance(objective, dict):
            self.objective = objective
            print(f"  [SM] objective (model-estimated): {str(objective.get('composition',''))[:100]}", flush=True)
            for f_ in (objective.get("factors") or [])[:8]:
                print(f"    factor: {str(f_)[:80]}", flush=True)
        else:
            self.objective = None
            print("  [SM] objective: model returned no objective block", flush=True)
        dims = d.get("dimensions") or []
        dims = [x for x in dims if isinstance(x, dict) and (x.get("name") or x.get("scope"))]
        if not dims:
            raise RuntimeError("L1 skeleton empty")
        # 上限 7 个（防模型不守规矩）
        dims = dims[:7]
        for i, dim in enumerate(dims):
            name = dim.get("name", "").strip()
            scope = dim.get("scope", "").strip()
            claim = f"{name}：{scope}" if scope else name
            self._nid += 1
            rec = NodeRecord(
                id=f"N{self._nid}",  # C3: 用全局计数器（L1 也消耗编号），避免 L2 从 N1 起编与 L1 撞号
                claim=claim,
                level="L1",
                source="given",  # 顶层维度是结构性的，不需要检索
            )
            self.nodes.append(rec)
        # g-layer 标记 (2026-12-13): 本次调用真正拆出了新 L1 (非 seeded 早退)。
        # _gate_l1_layer 只在此标记为真时动作——resume 时 nodes 是整棵旧树,
        # 误清会毁掉 checkpoint 状态。
        self._l1_fresh_this_run = True
        print(f"  [SM] L1: {len(self.nodes)} top-level dimensions", flush=True)
        for n in self.nodes:
            print(f"    [{n.id}] {n.claim[:80]}", flush=True)


    def _recon_candidates(self) -> str:
        """2026-12-11: 候选族侦察（D 指令"完整 harness 可以检索"——分解前先枚举候选族）。
        ① 域弹药（ammo_provider 注册的确定性候选清单，主弹药）② 模型出探索 query → research_hook 真检索（补充）。
        全程只跑一次（_recon_cache）；全部失败/空 → 返回空串（分解行为与改动前一致，不阻塞）。
        2026-12-11 D/P 层解耦: 域关键词/KB 路径/卡片解析全在 ammo_provider, 核心只调 recon_block(question)。"""
        if self._recon_cache is not None:
            return self._recon_cache
        parts = []
        # 域弹药(解耦): 核心不认识任何域关键词, 由 ammo_provider 注册表判定+供给
        from ammo_provider import recon_block as _ammo_recon
        ammo = _ammo_recon(self.question)
        if ammo:
            parts.append(ammo)
            print(f"  [RECON] 域弹药 {ammo.count(chr(10)) + 1} 行", flush=True)
        try:
            if not self.network_degraded:
                out, _ = call_llm(prompts.P1H_RECON.format(question=self.question),
                                  max_tokens=500, temperature=0.3, top_p=0.95, retries=2)
                qs = json.loads(out[out.index("{"):out.rindex("}") + 1]).get("queries", [])
                qs = [str(q).strip() for q in qs if str(q).strip()][:3]
                if qs:
                    from s5_pipeline import research_hook
                    lines = []
                    for q in qs:
                        try:
                            srcs = research_hook("s5-recon", q, max_results=5,
                                                 enable_local=(self.qid == "gpu"))
                        except Exception:
                            srcs = []
                        for s in (srcs or [])[:5]:
                            t = (s.get("title") or "").strip()
                            u = s.get("url") or ""
                            if t:
                                lines.append(f"- {t} ({u[:60]})")
                    if lines:
                        parts.append("【补充检索（web，查价格/市场动态）】\n" + "\n".join(lines[:15]))
                        print(f"  [RECON] {len(qs)} queries → {len(lines)} 来源", flush=True)
        except Exception as e:
            print(f"  [RECON] web 补充跳过: {e}", flush=True)
        block = ("\n\n【候选侦察（分解前必读）】以下来源构成本题候选族的下限——"
                 "选型/比较题分解时，清单里出现的候选实例必须逐一判断是否纳入比较集合，"
                 "不得因『不熟』而遗漏；纳入的候选标 source=search 去查参数。\n\n"
                 + "\n\n".join(parts) + "\n") if parts else ""
        self._recon_cache = block
        return block


    def _decompose_layer(self, parents: list[NodeRecord]) -> list[NodeRecord]:
        """对一组父节点做 INDEX 分解，返回新子节点（含 edge_type 标注）。"""
        from prompts import P1H_INDEX, P1H_INDEX_GATESPLIT  # 2026-12-11: 原从 s5_pipeline 导入 stale 副本(无候选族枚举段), 切到 prompts 单一来源
        # 2026-12-12 gate 层解耦 (D 批准): use_gate_split 时换瘦身分解模板
        # (砍定量强制/硬停门禁 a/b/c/e/f/g/机制链, 只留纯结构规则)——拆掉的负载
        # 由 _maybe_gate_split 的独立 gate 层兜住 (逐节点/逐父, 单 LLM 无全树上下文)。
        _gs_tpl = P1H_INDEX_GATESPLIT if getattr(self.cfg, "use_gate_split", False) else P1H_INDEX
        parents_block = "\n".join(
            f"{p.id} [{p.level}] (edge={p.edge_type}): {p.claim}" for p in parents)
        confirmed_block = (
            "\n".join(f"- {i}: {c} [{s}]" for i, c, s in self.confirmed[-40:])
            if self.confirmed else "（暂无）"
        )
        # 三边规则注入：告诉模型当前父节点的边类型，约束展开行为
        edge_hints = []
        for p in parents:
            if p.edge_type == "quotient":
                edge_hints.append(
                    f"⚠️ 父节点 {p.id} 是商/约束结构（{p.claim[:40]}）："
                    f"其子维度通过运算组合、存在 trade-off。"
                    f"不要穷举所有分量组合——只沿 frontier 列 2-4 个代表性工作点"
                    f"（如高性低成/中性价比最优/高成本低性），每个工作点是一个子节点。")
            elif p.edge_type == "stochastic":
                edge_hints.append(
                    f"⚠️ 父节点 {p.id} 是随机耦合结构（{p.claim[:40]}）："
                    f"多个子维度共享同一个随机源。"
                    f"先列一个「共享随机源」子节点描述该源，再列各下游投影；"
                    f"不要把同一随机源复制成多个独立噪声节点。")
        edge_block = ("\n【边类型约束】\n" + "\n".join(edge_hints) + "\n") if edge_hints else ""

        # D35: 矛盾反馈注入——把上一轮检出的树内矛盾喂给 decompose 层，
        # 让模型看到"你之前拆的定义和已核验事实打架了"，定向修正而不是盲展开。
        # 这是旧流程"外部校验→内部修正"闭环的恢复：decompose 层第一次收到验证层信号。
        # （D35 修复：必须在 prompt 构造前算好；D34 崩溃根因是它被放在 call_llm 之后。）
        contradiction_block = ""
        if getattr(self, "contradiction_events", None):
            recent = self.contradiction_events[-10:]
            lines = "\n".join(
                f"- {c['a']}({c['a_claim'][:50]}) vs {c['b']}({c['b_claim'][:50]}): {c['desc'][:80]}"
                for c in recent)
            contradiction_block = (
                "\n【已检出的树内矛盾（来自上一轮全局扫描）】\n" + lines +
                "\n如果本轮要展开与上述矛盾相关的父节点，先判断哪个数值/定义更可信"
                "（看 evidence 的来源质量），在子节点 claim 里显式修正错误的一方，"
                "并在 evidence 栏注明「修正自矛盾检测」。不要回避矛盾、两边都保留。\n")

        # 2026-12-11: 跨阶段回退注入——verify 阶段模型判定"根因在上游分解"的信号
        # （return_to="decompose"），喂回本轮分解 prompt 做定向重拆。与 contradiction_block
        # 回流同构：decompose 层收到验证层信号。开关关时 _pending_returns 恒空，无行为变化。
        # 2026-12-13 修 (r5 探针实锤): 门禁/回退反馈原拼进 confirmed_block 槽位,
        # 落在【已确认事实…不要重复拆解】横幅之下 → 模型把"该重拆"读成"已确认别碰"
        # (probe-returnblock 变体 A: 0 节点空输出)。反馈独立成节, 挂 parents_block 尾部。
        return_block = ""
        if getattr(self, "_pending_returns", None):
            recent = self._pending_returns[-10:]
            lines = "\n".join(
                f"- {r['node_id']}: {r['reason'][:100]}" for r in recent)
            return_block = (
                "\n\n【上一轮分解门禁反馈（必须据此调整本轮分解，不是已确认事实）】\n" + lines +
                "\n上述父节点上一轮分解未通过结构核验。本轮重拆它们时按反馈修正，不要原样重拆；"
                "结构规则以【子节点规则】为准，此处只指认问题，不另设规则。"
                "若判断反馈不成立，在子节点 evidence 栏注明「回退信号已驳回」并说明理由。\n")

        # 2026-12-13 ID 撞车修复: len+1 假设 ID 连续, 但 rework 回退/gap_check 补节点
        # 会在 ID 空间留洞 (r5 实证: N9-N13+N64+N68-N71, len=10 → start=11 直接撞上
        # L1 父节点 N11/N12/N13)。模型照提示从 N11 编号 → 子节点 ID 与父节点重复 →
        # id2claim 查表 last-wins 污染父 claim、parent_ids 引用歧义、树渲染错乱。
        # 改用现有 ID 空间最大序号+1 (与 s5_state_machine.py:1301 _max_nid 同算法)。
        _max_id = max(
            (int(str(n.id).lstrip("N")) for n in self.nodes
             if str(n.id).lstrip("N").isdigit()),
            default=0,
        )
        prompt = self._safe_prompt(_gs_tpl,
            question=self.question,
            confirmed_block=confirmed_block + (contradiction_block or ""),
            parents_block=parents_block + edge_block + return_block,
            start=_max_id + 1,
        )
        # 2026-12-11: general 思考动作分阶段注入——分解阶段喂"质疑"。
        # 开关默认关（cfg.use_general_stages=False）= 行为字节级一致。
        if self.cfg.use_general_stages:
            from general_stages import DECOMP_FRAGMENT
            prompt += DECOMP_FRAGMENT
        # T37 (2026-12-12): 结构门禁——分解 prompt 追加运算关系标注（op_relation）。
        # 开关默认关（cfg.use_structure_gate=False）= 行为字节级一致。
        # g-tier (2026-12-19): 生成端 param_table 声明——strict tier 0 要求等式常数
        # 在 param_table 或题面值里声明, 否则 tier 2。
        # r9 先例 (2026-12-12): 字段必须写进格式段字段清单 + JSON 示例, 尾部追加
        # 会被固定 schema 压掉。两个字段共用同一组锚点 → 合并成一个组合 replace,
        # 避免第二个 replace 因第一个的结果而失配 (12-19 漂移事故: op_relation
        # 的 JSON 示例注入曾被 param_table 注入冲掉)。
        _sg = getattr(self.cfg, "use_structure_gate", False)
        _et = getattr(self.cfg, "use_evidence_tier", False)
        if _sg or _et:
            if _sg:
                from general_stages import STRUCTURE_FRAGMENT
                prompt += STRUCTURE_FRAGMENT
            _fields, _exf = [], []
            if _sg:
                _fields.append("op_relation（父=f(子们) 的运算表达式，S1/S2 按输出顺序占位；非纯运算组合留空字符串）")
                _exf.append('"op_relation": ""')
            if _et:
                _fields.append("param_table（该节点用到的每个常数/参数的声明列表，每项 {\"name\": 符号, \"value\": 数值, \"unit\": 单位, \"source\": 来源(given=题面给定/authoritative=官方规格或论文/other), \"ref\": 若值来自已确认事实则填该事实的节点 id，否则空串；定性节点留空数组 []）")
                _exf.append('"param_table": []')
            prompt = prompt.replace(
                "reasoning（得出该结论的推理链：依据什么、怎么算的，一句话，供语义核验）。只输出 JSON",
                "reasoning（得出该结论的推理链：依据什么、怎么算的，一句话，供语义核验）、"
                + "、".join(_fields) + "。只输出 JSON",
            ).replace(
                '"reasoning": "..."}, ...]',
                '"reasoning": "...", ' + ", ".join(_exf) + '}, ...]',
            )
        # 2026-12-11: 候选族侦察（首次分解触发，缓存；空串=不注入，行为与改动前一致）。
        # 模板不含 recon 占位符（保持与生产版逐字一致），渲染后插入 question 与已确认事实之间。
        recon_block = self._recon_candidates()
        if recon_block:
            anchor = "【已确认事实"
            idx = prompt.find(anchor)
            prompt = prompt[:idx] + recon_block + "\n\n" + prompt[idx:] if idx >= 0 else prompt + recon_block
        # v3 (S57/S58, D 2026-12-21): 域 KB 注入 + 强制消费指令。
        # 机制通用（生成前对照参考事实、相关必须引用并展开），内容在域文件
        # （框架级、无答案，过 L2 换题门禁）。强制消费绕过生成空间缺口
        # （D_crit 采访: 模型排 #1 但不自发产出, S58）。默认关 = 无行为变化。
        if getattr(self.cfg, "use_domain_kb", False) and getattr(self.cfg, "kb_path", ""):
            try:
                _kb_txt = open(self.cfg.kb_path, encoding="utf-8").read()
                prompt += (
                    "\n\n【领域参考事实（框架级：方向性提示，不含具体数值答案）】\n"
                    + _kb_txt
                    + "\n\n【强制】生成每个子事实前，先逐条对照上方参考事实，"
                      "凡与本节点相关的必须引用并展开，不允许只凭记忆生成。")
            except Exception as e:
                print(f"  [KB] 加载失败: {e}", flush=True)
        # 多父节点批次：要求模型给每个节点指定 parent 字段
        if len(parents) > 1:
            prompt += (
                f"\n\n【重要】本批次有 {len(parents)} 个父节点：{', '.join(p.id for p in parents)}。"
                f"每个子节点必须加 `parent` 字段指定它属于哪个父节点（值必须是上述 id 之一）。"
                f"不要把所有子节点都挂在同一个父节点下。"
            )
            # 2026-12-13 修 (同 r9 op_relation 先例): 仅尾部追加指令会被固定 JSON 示例
            # 压掉 (模型严格照 schema 输出) → parent 字段直接写进示例, 漏吐率才降得下去。
            # 12-19 修: 原锚点 '"reasoning": "..."}, ...]' 在 gate 注入后已被替换 →
            # 静默失效。改尾锚点定位 (JSON 示例恒以 '}, ...]' 结尾, 与 gate 无关)。
            _tail = '"}, ...]'
            _i = prompt.rfind(_tail)
            if _i >= 0:
                prompt = (prompt[:_i] + '"parent": "<上述父节点 id 之一>"'
                          + prompt[_i:])
        out, _ = call_llm(prompt, max_tokens=8000, temperature=0.7, top_p=0.95, retries=4)
        d = _extract_json(out or "")
        d = d if isinstance(d, dict) else {}
        raw_nodes = [n for n in (d.get("nodes") or [])
                     if isinstance(n, dict) and n.get("claim")]

        # 防泄漏: 检查新节点 claim 是否回显题目
        for rn in raw_nodes:
            self._check_output_leak(rn["claim"], "decompose")

        # 2026-12-13 (r8 实证): 题面复读机械拦截。leak_check 只拦 ≥8 字连续中文
        # 实体, 题面被拆成多条短 claim 后每条都躲过阈值 (r8: N24/N26 claim 是
        # 题面原文, 挂到不存在的父上)。Jaccard 被附加内容稀释 (N24=0.31/N26=0.11
        # 都低于 0.45) → 改用最长公共子串: claim 含题面任意 ≥20 字连续片段 = 复读
        # (r8 校准: 复读节点 LCS=105/56, 正常节点全 <15)。机械丢弃 (0 LLM)。
        _q = self.question
        if _q:
            kept = []
            for rn in raw_nodes:
                c = rn["claim"]
                # 滚动 DP 求 LCS 长度 (题面 ≤几百字, 平方级可接受)
                _la, _lb = len(c), len(_q)
                _row = [0] * (_lb + 1)
                _best = 0
                for i in range(1, _la + 1):
                    _prev = 0
                    ci = c[i - 1]
                    for j in range(1, _lb + 1):
                        _cur = _row[j]
                        if ci == _q[j - 1]:
                            _row[j] = _prev + 1
                            _best = max(_best, _row[j])
                        else:
                            _row[j] = 0
                        _prev = _cur
                if _best >= 20:
                    print(f"  [decompose] question-echo dropped: "
                          f"LCS={_best} ({c[:50]!r})", flush=True)
                    continue
                kept.append(rn)
            raw_nodes = kept

        # 编号 + 层级 + edge_type
        parent_levels = {int(str(p.level).lstrip("L")) for p in parents}
        next_lv = max(parent_levels) + 1 if parent_levels else 1
        parent_id_set = {p.id for p in parents}
        new_recs = []
        for k, rn in enumerate(raw_nodes):
            # edge_type: LLM 可在节点里标（可选字段），否则继承父节点类型
            et = rn.get("edge_type", "")
            valid_et = et if et in ("cartesian", "quotient", "stochastic") else ""
            if not valid_et:
                # 继承：取第一个父节点的 edge_type
                valid_et = parents[0].edge_type if parents else "cartesian"
            # parent_ids: 优先用模型指定的 parent 字段, 没指定才 fallback 到第一个父节点
            # 2026-12-13 (r8 实证): 模型指定的 parent 必须 ∈ 当前节点空间 (self.nodes)。
            # 门禁反馈块 (_pending_returns) 会引用已回退/已删除的旧节点 ID (L1 重拆清空
            # self.nodes 后 ID 空间重排), 模型复读这些 ID → 挂到不存在的父 → 孤儿
            # (r8: N22-N26 挂 N7/N11/N12, 终态树里不存在)。非法 ID → 回落本批第一个父。
            specified_parent = rn.get("parent", "")
            if specified_parent in parent_id_set:
                pids = [specified_parent]
            elif specified_parent and specified_parent not in {n.id for n in self.nodes}:
                print(f"  [decompose] stale parent {specified_parent!r} "
                      f"→ fallback {parents[0].id} ({rn['claim'][:40]!r})", flush=True)
                pids = [parents[0].id]
            else:
                pids = [p.id for p in parents]  # fallback: 挂整批父节点
            self._nid += 1
            rec = NodeRecord(
                id=f"N{self._nid}",
                claim=rn["claim"],
                level=f"L{next_lv}",
                source=rn.get("source", "search"),
                parent_ids=pids,
                edge_type=valid_et,
                search_query=(rn.get("search_query") or "").strip(),  # D32: 不再丢弃模型生成的检索词
                # 生成端结构化契约 (design §1.3): LLM 吐语义字段, 机械层直接读 formula (零 NLP)。
                # 缺失/为空 → 空串, 机械层自动 fallback 到 claim 正则 (兼容旧臂)。
                formula=(rn.get("formula") or "").strip(),
                description=(rn.get("description") or "").strip(),
                reasoning=(rn.get("reasoning") or "").strip(),
                # T37: 运算关系标注（S1/S2 占位符, 组装时按同父兄弟顺序解析）。
                # 缺失/空 = 未标注, 树级闭合跳过该父节点（兼容旧臂）。
                op_relation=(rn.get("op_relation") or "").strip(),
                # g-tier (2026-12-19): 常数声明表。形状校验: 每项须是 dict 且
                # 有 name/value; source 白名单外归 "other"; ref 必须是字符串。
                # 畸形项机械丢弃 (0 LLM)——evidence_tier.strict 只认合法项。
                param_table=[
                    {"name": str(p.get("name", "")).strip(),
                     "value": p.get("value"),
                     "unit": str(p.get("unit", "")).strip(),
                     "source": (str(p.get("source", "other")).strip()
                                if str(p.get("source", "other")).strip()
                                in ("given", "authoritative", "other") else "other"),
                     "ref": str(p.get("ref", "")).strip()}
                    for p in (rn.get("param_table") or [])
                    if isinstance(p, dict) and str(p.get("name", "")).strip()
                ],
            )
            new_recs.append(rec)
        return new_recs

    def _gate_h_audit_batches(self, rnd: int, lv_max: int) -> list:
        """gate(h) 叶子审计（2026-12-12, cfg.use_leaf_audit, 默认关 = 返回 [] 行为不变）。

        "递归判断"（何时停）机械化：BFS 里浅层节点没拆出孩子就永远是叶子，
        再不会被复查——停不停全靠生成者当场自觉。这里机械预筛全部叶子
        （零 LLM 成本）：claim 含公式但 RHS 有未赋值符号变量（全树都没赋过
        数字的符号式变量）或纯定性叶子 → 停早了，强制回灌再拆一轮。
        - 防震荡：每节点最多审计一次（audited 打标）。
        - 审计叶子按层级单独成批，不与主 frontier 混批（_decompose_layer 用
          batch 内 max level 定子节点层级，混批会把浅层叶子的孩子错标成深层）。
        - frontier 层（lv_max）叶子本轮正常分解就会处理，排除防双重分解。
        - 预算保护：距 max_nodes 硬顶不足 30 节点时跳过——撞顶 run 里
          "未赋值符号叶子"混了预算耗尽（分解本来要继续被砍停），审计批再烧
          预算只会把树砍得更碎。
        返回 [(batch_nodes, ...)] 形式的批次列表（每批 ≤3 节点）。
        """
        if not (getattr(self.cfg, "use_leaf_audit", False)
                and len(self.nodes) < self.cfg.max_nodes - 30):
            return []
        has_kids = set()
        for n in self.nodes:
            for pid in (n.parent_ids or []):
                has_kids.add(pid)
        assigned_vars = set()
        for n in self.nodes:
            for m in GATE_H_ASSIGNED_RE.finditer(n.claim):
                assigned_vars.add(m.group(1))
        by_lv = {}
        for n in self.nodes:
            if n.id in has_kids or getattr(n, "audited", False):
                continue
            if int(str(n.level).lstrip("L")) == lv_max:
                continue
            why = _gate_h_audit_reason(n.claim, assigned_vars)
            if why:
                n.audited = True
                by_lv.setdefault(int(str(n.level).lstrip("L")), []).append(n)
                print(f"  [gate-h] audit r{rnd}: {n.id} ({n.level}) {why} → force re-expand", flush=True)
        batches = []
        for lv in sorted(by_lv):
            grp = by_lv[lv]
            for i in range(0, len(grp), 3):
                batches.append(grp[i:i+3])
        return batches


class VerifyReworkMixin:
    """核验+重拆层: 批量核验/父节点核验/rework/矛盾扫描。
    """

    def _verify_batch(self, batch: list[NodeRecord]) -> list[NodeRecord]:
        """核验一批节点。返回带 status/evidence 的节点。

        D-质询并行（2026-11-16）：verify_node 是纯 LLM 调用，短上下文批量并发
        实测提速明显（8787 qwen3.8-27b：6 并发总耗时 ≈ 最慢单个，而非累加）。
        search 节点的检索仍串行（ego-browser 有状态），LLM 核验部分并发。"""
        from concurrent.futures import ThreadPoolExecutor
        # 先串行做检索（search 节点），收集 (node, srcs_list)
        prepared = []
        for node in batch:
            if node.source == "search":
                if self.network_degraded:
                    srcs, err = [], "network_degraded: 出口探针失败，跳过联网检索"
                else:
                    srcs, err = search_node(
                        {"id": node.id, "claim": node.claim,
                         "search_query": node.search_query or node.claim}, qid=self.qid)
                if err:
                    node.status = "degraded"
                    node.evidence = f"检索失败: {err}"
                    node.corrected_claim = node.claim
                    self.confirmed.append((node.id, node.claim, "degraded"))
                    continue
                srcs_list = srcs if isinstance(srcs, list) else []
                node.retrieval_sources = [
                    {"url": s.get("url"), "type": s.get("source_type"),
                     "title": (s.get("title") or "")[:80]} for s in srcs_list]
            else:
                srcs_list, err = [], None
            prepared.append((node, srcs_list))
        # 并发 LLM 核验（含反方质询）
        def _do_verify(item):
            node, srcs_list = item
            return verify_node(
                {"id": node.id, "claim": node.claim,
                 "source": node.source}, srcs_list)
        if not prepared:
            return batch  # 整批在检索阶段已处理完（如检索失败→degraded），无 LLM 核验可做
        with ThreadPoolExecutor(max_workers=min(len(prepared), 4)) as ex:
            results = list(ex.map(_do_verify, prepared))
        for (node, _), (status, evidence, corrected, _r) in zip(prepared, results):
            node.status = status
            node.evidence = evidence
            node.corrected_claim = corrected or node.claim
            self.confirmed.append((node.id, node.corrected_claim, status))
        return batch

    def _maybe_tier_gate(self, rnd: int):
        """证据层 gate (cfg.use_evidence_tier 开时，默认关 = 行为不变)。

        每轮 verify 之后调一次（紧跟矛盾扫描之后）：
          1. CAP: tier 2/3 的 verified → degraded（自标注后门堵死）
          2. PROMOTE: tier 0（机械闭合）的 degraded 且无未消解矛盾 → verified
        纯机械（evidence_tier.py 单源），零 LLM。
        """
        if not getattr(self.cfg, "use_evidence_tier", False):
            return
        import evidence_tier as _et
        contra_ids = frozenset(
            k for ev in self.contradiction_events if not ev.get("fixed")
            for k in ("a", "b"))
        strict = getattr(self.cfg, "use_evidence_tier_strict", True)
        # ref 声明的消费需要节点注册表（上游 verified 状态查询）
        registry = {n.id: n for n in self.nodes}
        caps = _et.apply_tier_cap(self.nodes, strict=strict, registry=registry)
        ups = _et.promote_tier0(self.nodes, contra_ids, strict=strict,
                                registry=registry)
        if caps:
            print(f"  [SM] r{rnd} tier-cap: {len(caps)} verified→degraded "
                  f"(tier2/3): {[c[0] for c in caps][:10]}", flush=True)
        if ups:
            print(f"  [SM] r{rnd} tier-promote: {len(ups)} degraded→verified "
                  f"(tier0 机械闭合): {[u[0] for u in ups][:10]}", flush=True)
        for c in caps:
            self.rework_events.append({"type": "gate_tier_cap", "node_id": c[0],
                                       "ok": True, "detail": f"t{c[3]}"})
        for u in ups:
            self.rework_events.append({"type": "gate_tier_promote", "node_id": u[0],
                                       "ok": True, "detail": "t0"})


    def _verify_parent_nodes(self):
        """父节点级核验（2026-11-18 D提议）。

        一个父节点下所有子节点都 verify 完 + 正交/完备/冗余检查通过后，
        才标父节点 verified。

        检查项：
        1. 所有子节点 status == "verified"
        2. 正交性：子节点之间是否正交（不重复、不矛盾）
        3. 完备性：子节点是否覆盖父节点的 claim
        4. 冗余：子节点是否有可压缩成参数/变量的内容

        全部通过 → 父节点标 verified
        任一失败 → 父节点不标 verified（保持 pending），记录原因
        """
        from harness_backend import call_llm as _cll  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
        import json as _json

        # 按父节点分组
        parent_children: dict[str, list[NodeRecord]] = {}
        for n in self.nodes:
            for pid in n.parent_ids:
                if pid not in parent_children:
                    parent_children[pid] = []
                parent_children[pid].append(n)

        # 对每个有子节点的父节点做核验
        for parent_id, children in parent_children.items():
            parent = next((n for n in self.nodes if n.id == parent_id), None)
            if parent is None:
                continue

            # 检查 1：所有子节点都 verified
            unverified_children = [c for c in children if c.status != "verified"]
            if unverified_children:
                # 子节点还没 verify 完，父节点保持 pending
                continue

            # 检查 2-4：正交性、完备性、冗余（LLM 判断）
            child_claims = [c.claim for c in children]
            prompt = prompts.parent_check_prompt(parent.claim, len(children), child_claims)
            try:
                resp, _usage = _cll(prompt, max_tokens=500, timeout=60)
                # 解析 JSON
                resp_clean = resp.strip()
                if resp_clean.startswith("```"):
                    resp_clean = resp_clean.split("```")[1]
                    if resp_clean.startswith("json"):
                        resp_clean = resp_clean[4:]
                    resp_clean = resp_clean.strip()
                check = _json.loads(resp_clean)

                if check.get("orthogonal") and check.get("complete") and not check.get("redundant"):
                    # 全部通过 → 父节点标 verified
                    parent.status = "verified"
                    parent.evidence = f"父节点级核验通过：正交+完备+无冗余（{check.get('reason', '')}）"
                    self.confirmed.append((parent.id, parent.claim, "verified"))
                    print(f"    [SM] parent {parent_id} verified: {len(children)} children, orthogonal+complete+no-redundant", flush=True)
                else:
                    # 任一失败 → 父节点保持 pending，记录原因
                    issues = []
                    if not check.get("orthogonal"):
                        issues.append("非正交")
                    if not check.get("complete"):
                        issues.append("不完备")
                    if check.get("redundant"):
                        issues.append("有冗余")
                    parent.status = "pending"
                    parent.evidence = f"父节点级核验未通过：{', '.join(issues)}（{check.get('reason', '')}）"
                    # 记录到 rework_events
                    self.rework_events.append({
                        "parent_id": parent_id,
                        "issues": issues,
                        "suggestions": check.get("suggestions", []),
                        "round": len(self.rounds_log),
                    })
                    # T37-C (2026-12-12): 结构核验反馈回路——失败原因喂回下一轮分解
                    # （定向重拆）。复用 _pending_returns 通道（与跨阶段回退信号同构）。
                    # gated by use_structure_gate（关时行为不变: 只标 pending, 无反馈）。
                    if getattr(self.cfg, "use_structure_gate", False):
                        sug = "; ".join(str(s) for s in check.get("suggestions", [])[:3])
                        reason = (f"父节点 {parent_id} 结构核验未通过: {', '.join(issues)}"
                                  f"（{check.get('reason', '')[:80]}）"
                                  + (f" 建议: {sug}" if sug else ""))
                        self._pending_returns.append({
                            "node_id": parent_id, "stage": "structure_check",
                            "reason": reason,
                        })
                        print(f"    [structure-gate] {parent_id} → 定向重拆信号: {reason[:80]}",
                              flush=True)
                    print(f"    [SM] parent {parent_id} NOT verified: {', '.join(issues)}", flush=True)
            except Exception as e:
                # LLM 调用失败 → 父节点保持 pending
                parent.status = "pending"
                parent.evidence = f"父节点级核验失败（LLM 错误）：{e}"
                print(f"    [SM] parent {parent_id} verify failed: {e}", flush=True)

    # ── g-layer 层门禁 (2026-12-13 D 指令: 每次层分解完成后调用 gate,
    #    检查正交+完备(含例外), 保证每一层正确性) ────────────────────────
    # 与 _verify_parent_nodes 的区别: ① 触发点在 DECOMPOSE 子节点进树前
    # (不等 verify/search) ② 不过就回退该父本轮子节点+矫正反馈喂回下轮
    # 强制重拆 (blocking) ③ 完备性显式含例外/边界条件承接检查。
    # 防死循环: 每父最多回退 _LAYER_GATE_MAX_REWORK 次, 之后降级接受。
    # fail-open: gate 自身故障(LLM 失败/JSON 解析失败) = 该父视为通过,
    # 与 gate-h/gate-enum 策略一致 (gate 不应因自身故障阻塞主流程)。
    # 触发点: 候选池 deduped 进树(nodes.extend)之前 —— 回退=从候选删,
    # 零悬空引用 (候选尚未被 verify/合成/任何下游消费)。

    _LAYER_GATE_MAX_REWORK = 2

    def _layer_gate_verdict(self, parent_claim: str, children: list[NodeRecord]) -> dict:
        """单个父节点的层门禁 LLM 判定。

        返回 {"ok": bool, "orthogonal": bool, "complete": bool,
              "issues": list, "fix_hint": str,
              "exceptions_considered": list}。
        LLM 失败/JSON 解析失败 → fail-open 返回 ok=True (gate 自身故障不阻塞主流程)。
        """
        from prompts import layer_gate_prompt
        claims = [c.claim for c in children]
        # T27 (2026-12-25): gate 信息源单变量干预——use_gate_recon 开时注入
        # _recon_cache (L1 候选侦察弹药)。默认关 = 空串, 行为与改动前一致。
        recon = ""
        if getattr(self.cfg, "use_gate_recon", False):
            recon = getattr(self, "_recon_cache", None) or ""
        try:
            prompt = layer_gate_prompt(parent_claim, len(children), claims,
                                       recon_block=recon)
            out, _ = call_llm(prompt, max_tokens=1024, temperature=0.0,
                              top_p=0.9, retries=2)
            d = _extract_json(out or "") or {}
            return {
                "ok": bool(d.get("orthogonal", True)) and bool(d.get("complete", True)),
                "orthogonal": bool(d.get("orthogonal", True)),
                "complete": bool(d.get("complete", True)),
                "issues": d.get("issues", []) or [],
                "fix_hint": str(d.get("fix_hint", "") or ""),
                "exceptions_considered": d.get("exceptions_considered", []) or [],
            }
        except Exception as e:
            print(f"    [layer-gate] gate 自身故障 fail-open: {e}", flush=True)
            return {"ok": True, "orthogonal": True, "complete": True,
                    "issues": [], "fix_hint": "",
                    "exceptions_considered": []}

    def _gate_l1_layer(self) -> dict:
        """L1 顶层骨架门禁 (run 前, _decompose_l1 之后)。

        顶层维度是最高的杠杆层, 失败带反馈重拆 (清 self.nodes + 带
        feedback 重调 _decompose_l1)。每父(=L1 整体)最多 _LAYER_GATE_MAX_REWORK
        次, 之后接受现状。fail-open: 门禁自身故障不阻塞。
        返回 {"reverted": bool, "attempts": int}。
        """
        if not getattr(self.cfg, "use_layer_gate", False):
            return {"reverted": False, "attempts": 0}
        # 只对本次真正新拆的 L1 动作 (resume/seeded 时 nodes 是整棵旧树, 禁清)。
        if not getattr(self, "_l1_fresh_this_run", False):
            return {"reverted": False, "attempts": 0}
        children = [n for n in self.nodes if str(n.level) == "L1"]
        if len(children) < 2:
            return {"reverted": False, "attempts": 0}
        # 顶层无父 claim, 用题面充当父节点 (L1 维度是对题面的顶层切分)。
        v = self._layer_gate_verdict(self.question, children)
        if v["ok"]:
            _exc = "; ".join(str(e) for e in v.get("exceptions_considered", []))[:150]
            print(f"    [layer-gate] L1: 正交✓ 完备✓ ({len(children)} 维) "
                  f"[例外已想: {_exc or '无'}]", flush=True)
            return {"reverted": False, "attempts": 0}
        # 失败 → 清 L1 + 带反馈重拆 (最多 _LAYER_GATE_MAX_REWORK 次)
        attempts = 0
        while not v["ok"] and attempts < self._LAYER_GATE_MAX_REWORK:
            attempts += 1
            issues = v["issues"]
            fix = v["fix_hint"]
            feedback = (f"问题: {'; '.join(str(i) for i in issues)[:300]}"
                        + (f" 修复建议: {str(fix)[:200]}" if fix else ""))
            print(f"    [layer-gate] L1: 正交={'✓' if v['orthogonal'] else '✗'} "
                  f"完备={'✓' if v['complete'] else '✗'} → 重拆顶层骨架 "
                  f"第 {attempts}/{self._LAYER_GATE_MAX_REWORK} 次 "
                  f"(issues: {'; '.join(str(i) for i in issues)[:120]})", flush=True)
            # 清掉本轮 L1 节点 (刚出生, 无下游引用) + 重置 objective, 带反馈重拆。
            self.nodes = []
            self.objective = None
            self._decompose_l1(skip_if_seeded=False, feedback=feedback)
            children = [n for n in self.nodes if str(n.level) == "L1"]
            if len(children) < 2:
                break
            v = self._layer_gate_verdict(self.question, children)
        if not v["ok"]:
            print(f"    [layer-gate] L1: 重拆 {attempts} 次仍失败, 接受现状 "
                  f"(issues: {'; '.join(str(i) for i in v['issues'])[:120]})", flush=True)
        return {"reverted": attempts > 0, "attempts": attempts}

    # ── 因子完备性门禁 (2026-12-14 lead, cfg.use_factor_gate, 默认关) ─────────────
    # 与 layer-gate 的区别: layer-gate 查"正交+完备"的通用结构质量; 本门禁查
    # "模型自声明 objective 的每个因子是否被 L1 实质承接 + 比值型目标分母是否
    # 一等公民维度"。只用模型自声明因子 (self.objective), 不引入任何 gold 因子
    # → general, 无泄漏。失败带反馈重拆 L1 (仿 _gate_l1_layer, 最多 2 次, fail-open)。
    _FACTOR_GATE_MAX_REWORK = 2

    def _gate_factor_completeness(self) -> dict:
        """L1 因子完备性门禁 (_gate_l1_layer 之后)。

        返回 {"reverted": bool, "attempts": int, "skipped": bool}。
        """
        if not getattr(self.cfg, "use_factor_gate", False):
            return {"reverted": False, "attempts": 0, "skipped": True}
        if not getattr(self, "_l1_fresh_this_run", False):
            return {"reverted": False, "attempts": 0, "skipped": True}
        if not isinstance(self.objective, dict):
            print("    [factor-gate] objective 缺失, skip", flush=True)
            return {"reverted": False, "attempts": 0, "skipped": True}
        children = [n for n in self.nodes if str(n.level) == "L1"]
        if len(children) < 2:
            return {"reverted": False, "attempts": 0, "skipped": True}
        v = self._factor_gate_verdict()
        if v["ok"]:
            uncov = [fc["factor"] for fc in v.get("factor_coverage", [])
                     if not fc.get("covered")]
            print(f"    [factor-gate] L1: 因子覆盖✓ 分母一等公民✓ "
                  f"({len(children)} 维, {len(v.get('factor_coverage', []))} 因子)", flush=True)
            return {"reverted": False, "attempts": 0, "skipped": False}
        # 先增量补维 (保留好维度, 只补缺口); 仍不 ok → 最多 1 次破坏性重拆兜底。
        uncov = [str(fc.get("factor", "")) for fc in (v.get("factor_coverage") or [])
                 if not fc.get("covered", True)]
        if not uncov and not v.get("denominator_first_class", True):
            uncov = ["比值型目标函数的分母侧（成本/代价侧）因子——需独立成一等公民维度"]
        if uncov and self._factor_gate_supplement(uncov):
            v = self._factor_gate_verdict()
            if v["ok"]:
                print(f"    [factor-gate] L1: 增量补维后 因子覆盖✓ 分母一等公民✓", flush=True)
                return {"reverted": False, "attempts": 1, "skipped": False}
        attempts = 0
        while not v["ok"] and attempts < self._FACTOR_GATE_MAX_REWORK:
            attempts += 1
            issues = v.get("issues") or []
            fix = v.get("fix_hint") or ""
            feedback = (f"问题: {'; '.join(str(i) for i in issues)[:300]}"
                        + (f" 修复建议: {str(fix)[:250]}" if fix else ""))
            print(f"    [factor-gate] L1: 因子覆盖={'✓' if v.get('factor_ok') else '✗'} "
                  f"分母一等公民={'✓' if v.get('denominator_first_class') else '✗'} "
                  f"→ 重拆顶层骨架 第 {attempts}/{self._FACTOR_GATE_MAX_REWORK} 次 "
                  f"(issues: {'; '.join(str(i) for i in issues)[:120]})", flush=True)
            self.nodes = []
            self.objective = None
            self._decompose_l1(skip_if_seeded=False, feedback=feedback)
            children = [n for n in self.nodes if str(n.level) == "L1"]
            if len(children) < 2:
                break
            if not isinstance(self.objective, dict):
                break
            v = self._factor_gate_verdict()
        if not v["ok"]:
            print(f"    [factor-gate] L1: 重拆 {attempts} 次仍失败, 接受现状 "
                  f"(issues: {'; '.join(str(i) for i in (v.get('issues') or []))[:120]})", flush=True)
        return {"reverted": attempts > 0, "attempts": attempts, "skipped": False}

    def _factor_gate_supplement(self, uncovered_factors: list) -> bool:
        """增量补维 (2026-12-15 lead): 保留现有 L1, 只为门禁判定的未承接因子补 1 个新维度。

        与破坏性重拆的区别: 不清 self.nodes, 不重估 objective —— 保住已拆好的
        好维度, 只补缺口。r25 教训: 整树重拆方差太大 (成本侧 +3 但吞吐侧 -9)。
        uncovered_factors = 门禁 verdict 里 covered=False 的因子名列表 (定向补, 防 LLM 自行判断"已覆盖"而拒补)。
        返回 True = 补了新维度。
        """
        from prompts import factor_supplement_prompt
        children = [n for n in self.nodes if str(n.level) == "L1"]
        obj = self.objective or {}
        comp = str(obj.get("composition", "") or "")
        factors = obj.get("factors") or []
        obj_text = comp + ("\n因子:\n" + "\n".join(f"  - {f}" for f in factors)
                           if factors else "")
        try:
            prompt = factor_supplement_prompt(obj_text, [c.claim for c in children],
                                              uncovered_factors)
            out, _ = call_llm(prompt, max_tokens=512, temperature=0.4,
                              top_p=0.9, retries=2)
            d = _extract_json(out or "") or {}
            dims = d.get("dimensions") or []
            added = 0
            for dim in dims[:1]:  # 最多补 1 个, 防维度膨胀
                if not isinstance(dim, dict):
                    continue
                name = str(dim.get("name", "")).strip()
                scope = str(dim.get("scope", "")).strip()
                if not name:
                    continue
                claim = f"{name}：{scope}" if scope else name
                self._nid += 1
                rec = NodeRecord(id=f"N{self._nid}", claim=claim, level="L1",
                                 source="given")
                self.nodes.append(rec)
                added += 1
                print(f"    [factor-gate] 增量补维: [{rec.id}] {claim[:80]}", flush=True)
            if not added:
                print("    [factor-gate] 增量补维: LLM 未给出新维度, 接受现状", flush=True)
            return added > 0
        except Exception as e:
            print(f"    [factor-gate] 增量补维故障 fail-open: {e}", flush=True)
            return False

    def _factor_gate_verdict(self) -> dict:
        """因子完备性门禁 LLM 判定。fail-open: 故障返回 ok=True。"""
        from prompts import factor_gate_prompt
        obj = self.objective or {}
        comp = str(obj.get("composition", "") or "")
        factors = obj.get("factors") or []
        obj_text = comp + ("\n因子:\n" + "\n".join(f"  - {f}" for f in factors)
                           if factors else "")
        children = [n for n in self.nodes if str(n.level) == "L1"]
        try:
            prompt = factor_gate_prompt(obj_text, len(children),
                                        [c.claim for c in children])
            out, _ = call_llm(prompt, max_tokens=1024, temperature=0.0,
                              top_p=0.9, retries=2)
            d = _extract_json(out or "") or {}
            cov = d.get("factor_coverage") or []
            factor_ok = all(fc.get("covered", True) for fc in cov) if cov else True
            denom_ok = bool(d.get("denominator_first_class", True))
            return {
                "ok": bool(factor_ok and denom_ok),
                "factor_ok": bool(factor_ok),
                "denominator_first_class": bool(denom_ok),
                "factor_coverage": cov,
                "issues": d.get("issues", []) or [],
                "fix_hint": str(d.get("fix_hint", "") or ""),
            }
        except Exception as e:
            print(f"    [factor-gate] gate 自身故障 fail-open: {e}", flush=True)
            return {"ok": True, "factor_ok": True, "denominator_first_class": True,
                    "factor_coverage": [], "issues": [], "fix_hint": ""}

    def _maybe_gate_layer(self, candidates: list[NodeRecord],
                          frontier_parents: list[NodeRecord]) -> set:
        """L2+ 层门禁: 候选池进树前, 逐父检查正交+完备(含例外)。

        candidates = 本轮新候选 (deduped, 尚未 nodes.extend);
        frontier_parents = 本轮实际展开的父节点 (frontier 批次的父)。
        只对"本轮展开且有 ≥2 个候选子"的父做检查 (没展开的父没有新子可查)。
        失败的父: 从 candidates 移除其子 + 矫正反馈喂 _pending_returns (下轮
        decompose 消费, 强制重拆)。返回被回退的父节点 id 集合。
        不抛异常 (fail-open)。
        """
        if not getattr(self.cfg, "use_layer_gate", False):
            return set()
        if not candidates:
            return set()
        # 按父分组候选 (候选.parent_ids 指向父 id)。
        # 严格单父树 (D 裁决 2026-12-13): 每个候选只属于一个父, 无跨父共享节点,
        # 逐父检查天然覆盖全部候选。
        by_parent: dict = {}
        for nn in candidates:
            for pid in (nn.parent_ids or []):
                by_parent.setdefault(pid, []).append(nn)
        # 只查本轮实际展开的父 (frontier 批次父)。
        par_map = {p.id: p for p in frontier_parents}
        reverted: set = set()
        for pid, kids in by_parent.items():
            par = par_map.get(pid)
            if par is None:
                continue
            if len(kids) < 2:
                continue  # 单子节点无正交性问题; 完备性由 verify 阶段兜底
            v = self._layer_gate_verdict(par.claim, kids)
            if v["ok"]:
                _exc = "; ".join(str(e) for e in v.get("exceptions_considered", []))[:150]
                print(f"    [layer-gate] {pid}: 正交✓ 完备✓ ({len(kids)} 子) "
                      f"[例外已想: {_exc or '无'}]", flush=True)
                continue
            # 失败 → 回退 (从候选池移除, 尚未进树) + 矫正反馈喂下轮
            issues = v["issues"]
            fix = v["fix_hint"]
            feedback = (f"问题: {'; '.join(str(i) for i in issues)[:300]}"
                        + (f" 修复建议: {str(fix)[:200]}" if fix else ""))
            n_rework = getattr(self, "_layer_gate_rework", None)
            if n_rework is None:
                n_rework = {}
                self._layer_gate_rework = n_rework
            n = n_rework.get(pid, 0)
            if n >= self._LAYER_GATE_MAX_REWORK:
                print(f"    [layer-gate] {pid}: 重拆 {n} 次仍失败, 接受现状 "
                      f"(issues: {'; '.join(str(i) for i in issues)[:100]})", flush=True)
                continue
            n_rework[pid] = n + 1
            kid_ids = {k.id for k in kids}
            candidates[:] = [x for x in candidates if x.id not in kid_ids]
            # 矫正反馈喂回下轮 decompose prompt (复用 _pending_returns 通道;
            # 下轮该父仍在 frontier → 重拆时消费)。
            buf = getattr(self, "_pending_returns", None)
            if buf is None:
                buf = self._pending_returns = []
            buf.append({"node_id": pid, "stage": "layer_gate",
                        "reason": f"层门禁未通过: {feedback}"})
            reverted.add(pid)
            print(f"    [layer-gate] {pid}: 正交={'✓' if v['orthogonal'] else '✗'} "
                  f"完备={'✓' if v['complete'] else '✗'} → 回退 {len(kid_ids)} 子, "
                  f"第 {n + 1}/{self._LAYER_GATE_MAX_REWORK} 次重拆 "
                  f"(issues: {'; '.join(str(i) for i in issues)[:120]})", flush=True)
        return reverted

    def _should_rework(self, batch: list[NodeRecord]) -> bool:
        """J_verify: 核验质量是否低于阈值。"""
        if not batch:
            return False
        verified = sum(1 for n in batch if n.status == "verified")
        rate = verified / len(batch)
        return rate < self.cfg.verify_threshold


    def _rework(self, failed: list[NodeRecord]):
        """REWORK: 对核验失败的节点，换角度重新拆解其父节点。
        最多 K 次。

        D34 (2026-11-12): 旧实现是"加 alternative 后缀盲重搜一次"——没有判断失败原因、
        没有换检索词、没有利用矛盾证据，等于把同一个坏 query 再掷一次骰子。
        现在分两类处理：
          (a) 有矛盾证据的（contradiction_events 涉及该节点）→ 定向修正 rework：
              LLM 拿到双方 evidence + 来源，判哪边可信，产出 corrected claim + 新 search_query；
              用新 query 重搜 + 重验，成功则更新 claim/evidence 并标 fixed=True。
          (b) 无矛盾证据的普通 failed → 换角度重拆：LLM 给 2 个改写后的 search_query
              （不同角度/同义替换/英文化），逐个试，任一 verified 即收。
        度量：rework_fix_rate = 定向修正成功数 / 定向修正尝试数。
        """
        from harness_backend import call_llm as _cll  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
        # 建矛盾索引：node_id -> [event, ...]
        contra_idx: dict[str, list[dict]] = {}
        for ev in getattr(self, "contradiction_events", []):
            if not ev.get("fixed"):
                for k in ("a", "b"):
                    contra_idx.setdefault(ev[k], []).append(ev)

        n_directed = n_directed_ok = 0
        for node in failed:
            if node.rework_count >= self.cfg.max_rework:
                node.status = "degraded"  # 放弃
                continue
            node.rework_count += 1
            events = contra_idx.get(node.id, [])
            mode = "directed" if events else "angle"
            self.rework_events.append({
                "node_id": node.id,
                "claim": node.claim[:60],
                "attempt": node.rework_count,
                "mode": mode,
                "reason": node.evidence[:80],
            })
            ok = False
            try:
                if events:
                    ok = self._rework_directed(node, events)
                    n_directed += 1
                    if ok:
                        n_directed_ok += 1
                else:
                    ok = self._rework_angle(node)
            except Exception as e:
                print(f"  [SM] rework {node.id} ({mode}) error: {e}", flush=True)
            if not ok and node.status != "verified":
                node.status = "degraded"
        if n_directed:
            rate = n_directed_ok / n_directed
            print(f"  [SM] rework directed: {n_directed_ok}/{n_directed} fixed (fix_rate={rate:.2f})", flush=True)


    def _rework_directed(self, node: "NodeRecord", events: list[dict]) -> bool:
        """D34: 定向矛盾修正——拿双方 evidence 让 LLM 裁决，产出修正 claim + 新检索词。"""
        from harness_backend import call_llm as _cll  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
        import evidence_tier as evidence_tier_mod  # 2026-12-19: g-tier 裁决输入
        by_id = {n.id: n for n in self.nodes}
        blocks = []
        for ev in events[:3]:
            other_id = ev["b"] if ev["a"] == node.id else ev["a"]
            other = by_id.get(other_id)
            if not other:
                continue
            a_node = by_id.get(ev["a"])
            # 2026-12-19: 证据层 tier 行（g-tier 开时）——裁决输入从自由文本换成
            # 机械 tier 字段，全序 0<1<2<3 在此作可信度输入。
            a_tier = f"\n  {evidence_tier_mod.tier_line(a_node)}" if (
                getattr(self.cfg, "use_evidence_tier", False) and a_node) else ""
            b_tier = f"\n  {evidence_tier_mod.tier_line(other)}" if (
                getattr(self.cfg, "use_evidence_tier", False)) else ""
            blocks.append(
                f"节点A {ev['a']}: {ev['a_claim']}\n  evidence: {(a_node.evidence[:200] if a_node else '（缺失）')}{a_tier}\n"
                f"节点B {ev['b']}: {ev['b_claim']}\n  evidence: {other.evidence[:200]}{b_tier}\n"
                f"矛盾描述: {ev['desc']}"
            )
        prompt = prompts.contradiction_adjudication_prompt(blocks, node.id, node.claim)
        out, _ = _cll(prompt, max_tokens=1500, temperature=0.0, retries=2)
        d = _extract_json(out or "") or {}
        corrected = str(d.get("corrected_claim") or "").strip()
        new_q = str(d.get("search_query") or "").strip()
        if not corrected:
            return False
        # 用新 query 重搜 + 重验
        srcs, err = search_node({"id": node.id, "claim": corrected,
                                 "search_query": new_q or corrected}, qid=self.qid)
        if err:
            return False
        status, evidence, corr2, _r = verify_node(
            {"id": node.id, "claim": corrected}, srcs if isinstance(srcs, list) else [])
        if status == "verified":
            node.claim = corr2 or corrected
            node.search_query = new_q or node.search_query
            node.status = "verified"
            node.evidence = f"[rework-directed r{node.rework_count}] {evidence}"
            node.corrected_claim = corr2 or corrected
            for ev in events:
                ev["fixed"] = True
            print(f"  [SM] rework-directed {node.id}: FIXED → {node.claim[:60]}", flush=True)
            return True
        return False


    def _rework_angle(self, node: "NodeRecord") -> bool:
        """D34: 换角度重拆——LLM 给 2 个改写检索词（不同角度/英文化），逐个重试。
        r15 修 (2026-12-12): 消费质询诊断——LLM 先按诊断最小修正 claim (corrected_claim),
        再用新检索词验证修正后的 claim。此前诊断石沉大海, 只重搜不改 claim (N25 实证:
        诊断"KV Cache 15GB 失实"→ 重搜失败 → degraded, 假数值原封不动)。"""
        from harness_backend import call_llm as _cll
        prompt = prompts.rework_angle_prompt(node.claim, node.evidence[:150])
        out, _ = _cll(prompt, max_tokens=1200, temperature=0.3, retries=2)
        d = _extract_json(out or "") or {}
        queries = [str(q).strip() for q in (d.get("queries") or []) if str(q).strip()]
        # 诊断驱动的 claim 最小修正 (可选字段, 兼容旧输出)
        corrected = str(d.get("corrected_claim") or "").strip()
        if corrected and corrected != node.claim:
            old_claim = node.claim
            node.claim = corrected
            node.corrected_claim = corrected
            print(f"  [SM] rework-angle {node.id}: 诊断修正 claim → {corrected[:60]}", flush=True)
        # D 12-10: rework 必须广泛搜索——LLM 给 5 个不同角度，全部试完才算本轮失败
        for q in queries[:5]:
            srcs, err = search_node({"id": node.id, "claim": node.claim,
                                     "search_query": q}, qid=self.qid)
            if err:
                continue
            status, evidence, corrected, _r = verify_node(
                {"id": node.id, "claim": node.claim}, srcs if isinstance(srcs, list) else [])
            if status == "verified":
                node.status = "verified"
                node.search_query = q
                node.evidence = f"[rework-angle r{node.rework_count}] {evidence}"
                node.corrected_claim = corrected or node.claim
                print(f"  [SM] rework-angle {node.id}: verified via '{q[:40]}'", flush=True)
                return True
        return False


    def _scan_contradictions(self, rnd: int):
        """D33: 全局矛盾扫描——对已 verified 节点批量问 LLM 有没有互相矛盾的数值。

        单节点 P3_VERIFY 只查"该节点 vs 自己的来源"；树内节点 A 和 B 的数值打架
        （如 H100 带宽两处差 10 倍）没有任何一步会抓。这里每轮一次、批处理，
        命中后：(a) 记入 contradiction_events 喂回下一轮 decompose（定向修正）；
        (b) 度量 contradiction_rate / fix_success_rate（信息获取提升度量的核心项）。
        只对 verified 节点扫（degraded 的 claim 本身不完整，扫了是噪声）。
        """
        from harness_backend import call_llm as _cll  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
        ver = [n for n in self.nodes if n.status == "verified"]
        if len(ver) < 4:
            return
        # 控制成本：每轮最多扫最近 30 个 verified 节点
        sample = ver[-30:]
        block = "\n".join(f"{n.id}: {n.claim[:120]}" for n in sample)
        prompt = prompts.contradiction_scan_prompt(block)
        try:
            out, _ = _cll(prompt, max_tokens=2000, temperature=0.0, retries=2)
        except Exception:
            return
        d = _extract_json(out or "") or {}
        items = d.get("contradictions") or []
        by_id = {n.id: n for n in sample}
        found = 0
        for it in items[:5]:
            a, b = it.get("a"), it.get("b")
            if a not in by_id or b not in by_id:
                continue
            found += 1
            self.contradiction_events.append({
                "round": rnd, "a": a, "b": b,
                "a_claim": by_id[a].claim[:80], "b_claim": by_id[b].claim[:80],
                "desc": str(it.get("desc", ""))[:120],
                "fixed": False,
            })
            print(f"  [SM] r{rnd} CONTRADICTION: {a} vs {b} — {str(it.get('desc',''))[:60]}", flush=True)
        if found:
            print(f"  [SM] r{rnd}: {found} contradiction(s) → fed back to next decompose round", flush=True)


class GateSplitMixin:
    """gate 层解耦 (2026-12-12 D 批准: "分解agent尽量少看prompt", 负载移 gate 层)。

    思路: 分解 prompt 瘦身 (use_gate_split 时换 p1h_index_gatesplit.md, 砍掉定量
    强制/硬停门禁 a/b/c/e/f/g/T0 机制链), 拆掉的负载变成独立 gate, 每个 gate
    只看单节点(+父/子), 不看全树上下文, 单规则甚至单 LLM 无上下文负责:
      g-quant : 机械谓词(复用 T26 公式判据) + 单节点 LLM 改写(复用 _t26_formula_rework)
      g-reason: 机械前置(reasoning 缺失) + 单节点 LLM 判断+补推理链 (D 12-12 纠正:
                触发不能用机械数字正则——"有数字"≠"需要推理链"; 该不该有推理链
                由 LLM 判: claim 断言了需要依据的名词/量才算, 纯定义/定性不算)
      g-mech  : 父级 LLM 同层正交完备检查(父+子, LLM 主动枚举缺失正交分量;
                 域轴文件为可选 hint, 通用层零域词汇), 缺项 → 直接建子节点
    幂等: rework_events 计数 (gate_split_quant/reason/mech), 每节点 ≤1 次, 失败也计数。
    默认关 = 既有臂行为字节级不变。
    """

    GS_MIN_REASON_LEN = 8  # g-reason: reasoning 少于该长度视为缺失

    def _gs_gate_attempts(self, ev_type: str) -> dict:
        c: dict = {}
        for ev in self.rework_events:
            if ev.get("type") == ev_type:
                nid = ev.get("node_id")
                if nid:
                    c[nid] = c.get(nid, 0) + 1
        return c

    def _gs_gate_record(self, ev_type: str, nid: str, ok: bool, detail: str = ""):
        self.rework_events.append({"type": ev_type, "node_id": nid, "ok": ok,
                                   "detail": detail[:120]})

    def _gs_reason_rework(self, node, max_attempts: int = 1) -> "str | None":
        """g-reason: 单节点 LLM 判断+补推理链——只喂该节点 claim, 无树上下文。
        D 12-12: 判断该不该有推理链 = LLM (claim 是否断言了需要依据的名词/量),
        不用机械数字正则。needs=false → 返回 None (节点不动)。"""
        from harness_backend import call_llm as _cll
        p = (
            "你是严谨的研究员。判断下面的节点 claim 是否需要推理链: "
            "claim 断言了某个名词/量的具体取值、关系或程度(即读者会问'凭什么') → 需要; "
            "纯定义、纯维度声明、纯定性描述(没有可被质疑的断言) → 不需要。"
            "若需要, 补一句推理链: 依据什么(规格/公式/检索事实)、怎么得出的。"
            "只依据该节点自身的信息, 不要新增事实, 不要改变结论。"
            "输出 JSON: {\"needs\": true/false, \"reasoning\": \"<一句话推理链, 不需要时空串>\"}。\n\n"
            f"【节点】{node.claim}\n\n【输出】"
        )
        for _ in range(1, max_attempts + 1):
            try:
                out, _ = _cll(p, max_tokens=300, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                if not d.get("needs"):
                    return None
                r = str(d.get("reasoning") or "").strip()
                if len(r) >= self.GS_MIN_REASON_LEN:
                    return r
            except Exception as e:
                print(f"  [gs-gate] reason rework {node.id} error: {e}", flush=True)
        return None

    def _gs_mech_axes(self) -> str:
        """域机制轴文件 (PFB_GATESPLIT_AXES_FILE); 未设/缺失 = g-mech 跳过(返回空串)。
        通用层零域词汇: 轴清单由域包文件提供 (T0 = 退化轴1-4)。"""
        import os as _os
        fp = _os.environ.get("PFB_GATESPLIT_AXES_FILE")
        if not fp:
            return ""
        from pathlib import Path as _P
        p = _P(fp)
        if not p.exists():
            print(f"  [gs-gate] WARN: PFB_GATESPLIT_AXES_FILE 指向不存在文件 {fp}, g-mech 跳过",
                  file=sys.stderr)
            return ""
        return p.read_text(encoding="utf-8")

    def _maybe_gate_split(self):
        """gate 层解耦主入口 (cfg.use_gate_split 开时)。每轮 decompose+extend 后调一次。
        顺序: g-quant(公式形式) → g-reason(推理链) → g-mech(域机制轴, 父级)。
        每个 gate 独立幂等; g-mech 建的子节点直接进 self.nodes (下一轮走正常核验)。"""
        if not getattr(self.cfg, "use_gate_split", False):
            return
        from s5_core import _t26_needs_formula_rework  # g-quant 复用 T26 公式谓词
        # ── g-quant: 定量 claim 无公式形式 → 单节点 LLM 改写 ──
        q_att = self._gs_gate_attempts("gate_split_quant")
        q_flag = [n for n in self.nodes
                  if n.source != "synthesis"
                  and int(str(n.level).lstrip("L")) >= 2
                  and q_att.get(n.id, 0) < 1
                  and _t26_needs_formula_rework(n.claim, is_root=False,
                                                formula=getattr(n, "formula", ""))]
        for n in q_flag:
            new_claim = self._t26_formula_rework(n)
            if new_claim:
                old = n.claim
                n.claim = new_claim
                n.rework_count += 1
                n.evidence = f"[gs-g-quant r{n.rework_count}] {old[:40]} → {new_claim[:40]}"
                self._gs_gate_record("gate_split_quant", n.id, True, "formula-form")
                print(f"  [gs-gate] g-quant {n.id}: 公式形式改写 OK", flush=True)
            else:
                self._gs_gate_record("gate_split_quant", n.id, False)
        # ── g-reason: reasoning 缺失 → 单节点 LLM 判断该不该有 + 补 (D 12-12:
        # 机械前置只查"reasoning 空"这一便宜条件; 该不该有推理链由 LLM 判,
        # 不用数字正则——"有数字"≠"需要推理链") ──
        r_att = self._gs_gate_attempts("gate_split_reason")
        r_flag = [n for n in self.nodes
                  if n.source != "synthesis"
                  and n.status != "degraded"  # r15 修: degraded 节点不给背书 (N25 实证: 假数值+漂亮推理链)
                  and int(str(n.level).lstrip("L")) >= 2
                  and r_att.get(n.id, 0) < 1
                  and len((getattr(n, "reasoning", "") or "").strip()) < self.GS_MIN_REASON_LEN]
        for n in r_flag:
            r = self._gs_reason_rework(n)
            if r:
                n.reasoning = r
                self._gs_gate_record("gate_split_reason", n.id, True)
                print(f"  [gs-gate] g-reason {n.id}: 推理链补齐 ({r[:40]})", flush=True)
            else:
                self._gs_gate_record("gate_split_reason", n.id, False)
        # ── g-mech: 同层正交完备检查 (父级, 单 LLM 无全树上下文) ──
        # 2026-12-13 D 指令升级: 从"对照手写域轴清单"改为"LLM 主动枚举同层
        # 正交缺失项" (general 零域词汇; 域轴文件降级为可选参考 hint, 不再是
        # 唯一来源)。与例外条款的关系: 本 gate = 主动枚举 (抓模型未声明的
        # 盲区), 例外条款 = 被动收账 (抓声明了没收账的), 合起来 = 分解的
        # 正交完备闭合。
        # 触发: 所有有子节点的父节点 (不再限标称值); 成本控制 = 每轮上限
        # GS_MECH_PER_ROUND, 选取优先级 = 子节点少者优先 (更可能有缺口) +
        # 深层优先。幂等: gate_split_mech 每父节点 ≤1 次 (既有 counter)。
        axes = self._gs_mech_axes()
        from harness_backend import call_llm as _cll
        m_att = self._gs_gate_attempts("gate_split_mech")
        GS_MECH_PER_ROUND = 10

        def _child_count(pid):
            return sum(1 for c in self.nodes if pid in (c.parent_ids or []))

        cand = [p for p in self.nodes
                if p.source != "synthesis" and p.status != "degraded"
                and int(str(p.level).lstrip("L")) >= 2
                and m_att.get(p.id, 0) < 1
                and _child_count(p.id) > 0]
        cand.sort(key=lambda p: (_child_count(p.id),
                                 -int(str(p.level).lstrip("L"))))
        for p in cand[:GS_MECH_PER_ROUND]:
            children = [c for c in self.nodes if p.id in (c.parent_ids or [])]
            if not children:
                continue
            child_block = "\n".join(f"- {c.claim}" for c in children)
            hint = (f"\n【参考轴清单（域提示，仅供参考，不必穷尽，可枚举清单外的项）】\n{axes}\n"
                    if axes else "")
            pr = (
                "你是严谨的研究员。下面父节点给出定量结论，子节点是它的分解。"
                "任务：枚举该分解中应当存在、但没有被子节点实质覆盖的"
                "**同层正交分量**（与已有子节点并列、共同构成父节点结论的组成部分）。"
                "覆盖判据：子节点 claim 含该分量的量化系数/公式/数值判定才算覆盖；"
                "仅定性提及不算。不要臆造与父节点量无关的分量；不确定宁缺毋滥。"
                "只输出 JSON: {\"missing\": [\"分量名（带一句量化定义）\", ...], "
                "\"reason\": \"一句话\"}。\n\n"
                f"【父节点】{p.claim}\n\n【子节点】\n{child_block}\n{hint}\n【输出】"
            )
            try:
                out, _ = _cll(pr, max_tokens=400, temperature=0.0, retries=2)
                d = _extract_json(out or "") or {}
            except Exception as e:
                print(f"  [gs-gate] g-mech {p.id} error: {e}", flush=True)
                self._gs_gate_record("gate_split_mech", p.id, False, "llm-error")
                continue
            missing = [str(x).strip() for x in (d.get("missing") or []) if str(x).strip()]
            if not missing:
                self._gs_gate_record("gate_split_mech", p.id, True, "complete")
                continue
            # 缺轴 → 直接建子节点(定向补, 不重拆父)
            # 2026-12-13 修: 轴名不能当 query (r15 实测 9 个 stub 查了空手——
            # "轴4 竞争条件" 检索不到任何东西)。query = 父节点核心内容 + 轴名。
            # 父节点本身是 stub (claim 含 STUB_MARK 或旧格式模板短语) 时跳过——
            # 防 stub 套 stub 级联垃圾 (r15 N206-N212 的父 N87 就是旧格式 stub,
            # 子 stub 的 claim 里 "轴2 执行路径 dispatch" 是父的占位前缀不是内容)。
            if _GS_STUB_MARK in p.claim or "沿该轴的量化修正" in p.claim:
                self._gs_gate_record("gate_split_mech", p.id, False, "parent-is-stub")
                continue
            import re as _re
            _core = _re.sub(r"^轴\d+[^：:]*[：:]\s*", "", p.claim)
            _core = _core.strip()[:60]
            plv = int(str(p.level).lstrip("L"))
            made = 0
            for ax in missing[:4]:
                if len(self.nodes) >= getattr(self, "_budget_override", self.cfg.max_nodes):
                    break
                self._nid += 1
                _ax_short = str(ax).strip()[:40]  # 带量化定义的项截断, 防 claim 过长
                cn = NodeRecord(
                    id=f"N{self._nid}",
                    claim=f"{_core} — {_ax_short} {_GS_STUB_MARK}",
                    level=f"L{plv + 1}",
                    source="search",
                    parent_ids=[p.id],
                    edge_type=p.edge_type,
                    search_query=f"{_core} {_ax_short}",
                )
                self.nodes.append(cn)
                made += 1
            self._gs_gate_record("gate_split_mech", p.id, made > 0,
                                 f"missing={','.join(missing)[:60]}")
            print(f"  [gs-gate] g-mech {p.id}: 缺轴 {missing} → 建 {made} 子节点", flush=True)

    # ── g-sym: 符号纯度 gate (2026-12-13 D 指令) ──
    # 结构臂约束: 树节点只允许符号公式+变量。具体数值只允许两种归属:
    #   (a) 题面给定值 (self.question 可溯)  (b) source=param 参数表节点。
    # 机械前置 = 便宜正则抓"具体数值形态"(货币/百分比/带单位/区间), 只决定
    # 要不要问 LLM; 归属判断 = LLM (机械正则分不清"题面给的 27B"和"检索来的
    # 80GB"); 改写 = 单节点 LLM, 无树上下文。幂等: gate_sym 每节点 ≤1 次。
    GS_SYM_VALUE_RE = re.compile(
        r"[$€¥]\s?\d|\d+(?:\.\d+)?\s?(?:%|USD|美元|万元|万|TB/s|GB|MB|KB|W|kW|"
        r"TFLOPS|TOPS|token/s|tokens/s|tok/s|FLOPS|MHz|GHz|nm|ms|小时|元)")
    # r2 实证 (2026-12-13): 型号名不能当泄漏触发——T0 题面不指定候选硬件
    # ("由 subagent 自行调研"), 模型枚举 A100/H100/RTX4090 是答案本身,
    # 符号化=毁答案。真正病灶是同公式×N 硬件实例的兄弟节点笛卡尔积
    # (N369-N378: 6 节点同公式只换型号), 解法=sibling-collapse 机制,
    # 不在 g-sym 数值 gate 范围内。

    def _gs_sym_rework(self, node, max_attempts: int = 2) -> "str | None":
        """g-sym: 单节点符号化改写——只喂该节点 claim, 无树上下文。
        题面给定值保留; 非题面值 → 符号变量 + 参数表引用。返回新 claim 或 None。"""
        from harness_backend import call_llm as _cll
        q_head = self.question[:400]
        p = (
            "你是严谨的研究员。结构优先分解模式: 树节点只允许符号公式和变量, "
            "具体数值只允许两种归属: (a) 题面给定的值 (下方【题面】里出现的, 原样保留); "
            "(b) 参数表节点 (source=param) 里的待查值。其他来源的具体数值 "
            "(硬件规格/价格/功耗/基准/经验估算) 必须替换为符号变量, 并在 claim 末尾"
            "追加参数表引用: [param:<变量名>=<物理含义+单位>, to-retrieve]。"
            "符号变量命名: 小写字母+下划线, 语义化 (如 mem_cap, price_per_card, bw_gbps)。"
            "不改结论方向和公式结构, 只把数值换成符号。"
            "输出 JSON: {\"needs\": true/false, \"claim\": \"<改写后的完整 claim, 不需要时空串>\"}。\n\n"
            f"【题面】{q_head}\n\n【节点】{node.claim}\n\n【输出】"
        )
        for _ in range(1, max_attempts + 1):
            try:
                out, _ = _cll(p, max_tokens=700, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                if not d.get("needs"):
                    return None
                c = str(d.get("claim") or "").strip()
                if len(c) >= 10:
                    return c
            except Exception as e:
                print(f"  [gs-gate] g-sym rework {node.id} error: {e}", flush=True)
        return None

    def _maybe_gate_sym(self):
        """g-sym 主入口 (cfg.use_symbolic_purity 开时)。每轮 gate 层调一次。
        顺序: 机械前置(具体数值形态) → 排除 param/合成/已核验 → LLM 判归属+改写。"""
        if not getattr(self.cfg, "use_symbolic_purity", False):
            return
        att = self._gs_gate_attempts("gate_sym")
        flag = [n for n in self.nodes
                if n.source not in ("param", "synthesis")
                and n.status != "verified"
                and int(str(n.level).lstrip("L")) >= 2
                and att.get(n.id, 0) < 1
                and self.GS_SYM_VALUE_RE.search(n.claim or "")]
        for n in flag:
            new_claim = self._gs_sym_rework(n)
            if new_claim:
                old = n.claim
                n.claim = new_claim
                n.rework_count += 1
                n.evidence = (f"[gs-g-sym r{n.rework_count}] {old[:40]} → "
                              f"{new_claim[:40]}")
                self._gs_gate_record("gate_sym", n.id, True, "symbolize")
                print(f"  [gs-gate] g-sym {n.id}: 符号化改写 OK", flush=True)
            else:
                self._gs_gate_record("gate_sym", n.id, False)

    # ── g-enum: 反枚举 gate (2026-12-13 D 指令: "gate 全部移到 gate 层") ──
    # 病灶: 同一变量的离散取值各建子树 (r1: 精度轴 61 节点)。检测两层:
    #   机械层 enum_formula_groups (0 LLM): 同层+同归一化公式指纹≥3 → 公式级
    #     枚举簇 (抓已实例化的 W_bytes_fp16/int8/int4);
    #   LLM 层: 同父≥3子 → 单 LLM 判"是否同一轴的离散取值" (抓定性工作点
    #     N72/73/74, 在它们展开成子树之前掐断)。
    # 动作 = 合并成集合节点: 代表节点 (首子) 改写为集合表示, 其余兄弟
    #   wpoint=True 叶子化 (不再生子, 已生的子树保留不删——删节点会断
    #   parent_ids 引用, 叶子化是最低破坏动作)。
    # 幂等: gate_enum 每父/簇 ≤1 次; 已 wpoint 的兄弟不再重复处理。
    def _gs_enum_collapse(self, keeper, redundant: list, axis_label: str):
        """把冗余兄弟叶子化 + keeper 改写成集合节点。返回 (kept_ok, detail)。"""
        for r in redundant:
            if getattr(r, "wpoint", False):
                continue
            r.wpoint = True
            r.rework_count += 1
            r.evidence = (f"[gs-g-enum r{r.rework_count}] 枚举冗余成员 "
                          f"(轴={axis_label}), 叶子化不再生子")
        # keeper 改集合 claim: 保留原 claim, 追加集合标记 + 成员 id 列表
        new_claim = (f"{keeper.claim} —— [集合轴 {axis_label}] 取值成员: "
                     + ", ".join(f"{r.id}" for r in redundant)
                     + " (各成员的独立子树已被叶子化, 取值由参数表/机械层遍历)")
        keeper.claim = new_claim
        keeper.rework_count += 1
        keeper.evidence = (f"[gs-g-enum r{keeper.rework_count}] 合并为集合节点 "
                           f"(轴={axis_label}, 成员={[r.id for r in redundant]})")
        return True, f"{keeper.id} <- {','.join(r.id for r in redundant)}"

    def _gs_enum_axis_llm(self, parent, sibs: list) -> "tuple":
        """LLM 判一组兄弟是否为同一变量的离散取值枚举。
        返回 (轴标签, keep_id); 非枚举/无法判定 → (None, None)。
        单 LLM 无全树上下文。"""
        from harness_backend import call_llm as _cll
        items = "\n".join(f"- {s.id}: {s.claim[:80]}" for s in sibs)
        p = (
            "你是严谨的研究员。下面是一组兄弟节点（同一父节点的子节点）。"
            "判断它们是否是【同一个变量的离散取值】被逐个展开成了独立节点"
            "（例如: 精度取 FP16/INT8/INT4 各建一个节点; 硬件取 A100/H100 各建一个;"
            " 工作点取 高/中/低 各建一个）。"
            "注意区分: 真正正交的不同维度（如 权重显存 vs KV缓存 vs 吞吐量）"
            "不是枚举, 即使结构相似也不算。"
            "只有当这组节点是'同一轴的不同取值'时才判定为枚举。\n\n"
            f"【父节点】{parent.claim[:100]}\n\n【兄弟节点】\n{items}\n\n"
            "输出 JSON: {\"enumeration\": true/false, \"axis\": \"<轴名, 非枚举时空串>\", "
            "\"keep\": \"<应保留为代表节点的 id, 非枚举时空串>\"}。"
        )
        for _ in range(2):
            try:
                out, _ = _cll(p, max_tokens=300, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                if d.get("enumeration") and d.get("axis"):
                    keep = str(d.get("keep") or "").strip()
                    if keep not in {s.id for s in sibs}:
                        keep = sibs[0].id
                    return str(d["axis"]).strip()[:30], keep
            except Exception as e:
                print(f"  [gs-gate] g-enum axis LLM error: {e}", flush=True)
        return None, None

    def _maybe_gate_enum(self):
        """g-enum 主入口 (cfg.use_anti_enumeration 开时)。每轮 gate 层调一次。
        机械层: 同父+同层+同公式指纹簇 → 直接折叠 (0 LLM)。跨父簇跳过
        (r1 实证: N136/137/156 不同物理量同构公式=假阳; 且跨父时"谁是
        冗余"无定义)——跨父枚举由 LLM 层在轴源头拦。
        LLM 层: 同父≥3子 + (共享前缀≥8 OR 同构子树) 预过滤 → 单 LLM 判
        "同一轴离散取值"再折叠。前缀支在出生轮拦截 (N72/73/74 共享
        '精度选择工作点 ', 在展开成 61 节点子树之前合并); 同构子树支是
        展开后兜底。r1 标定: 29 组同父候选 → 10 组送 LLM (4 前缀 + 6
        同构), 其中仅 N22 精度轴是真轴, 其余 9 组 (前沿点/带宽链/参数表
        等正交维度) 由 LLM 判 non-enum 放行。
        各自幂等 (gate_enum 计数); 已 wpoint 成员剔除。"""
        if not getattr(self.cfg, "use_anti_enumeration", False):
            return
        from s5_core import (enum_formula_groups,
                             enum_llm_candidates)
        att = self._gs_gate_attempts("gate_enum")

        # ── 机械层: 同父同公式指纹簇 (0 LLM) ──
        for grp in enum_formula_groups(self.nodes, min_group=3):
            grp = [n for n in grp if not getattr(n, "wpoint", False)]
            if len(grp) < 3:
                continue
            pars = {tuple(sorted(n.parent_ids or [])) for n in grp}
            if len(pars) != 1:
                continue  # 跨父簇 → 不折 (r1 N136/137/156 实证: 不同物理量
                          # 同构公式是假阳, 且跨父时"谁是冗余"无定义)
            key = "grp:" + grp[0].id
            if att.get(key, 0) >= 1:
                continue
            keeper, redundant = grp[0], grp[1:]
            ok, detail = self._gs_enum_collapse(keeper, redundant, axis_label="同公式")
            self._gs_gate_record("gate_enum", key, ok, detail)
            print(f"  [gs-gate] g-enum 机械簇: {detail} (同父同公式指纹)", flush=True)

        # ── LLM 层: 同构子树兄弟判轴 ──
        for pid, sibs, reason in enum_llm_candidates(self.nodes, min_kids=3):
            sibs = [s for s in sibs if not getattr(s, "wpoint", False)]
            if len(sibs) < 3:
                continue
            if att.get(pid, 0) >= 1:
                continue
            parent = next((n for n in self.nodes if n.id == pid), None)
            if parent is None:
                continue
            axis, keep_id = self._gs_enum_axis_llm(parent, sibs)
            if not axis:
                self._gs_gate_record("gate_enum", pid, False, "non-enum")
                continue
            keeper = next((s for s in sibs if s.id == keep_id), sibs[0])
            redundant = [s for s in sibs if s.id != keeper.id]
            ok, detail = self._gs_enum_collapse(keeper, redundant, axis_label=axis)
            self._gs_gate_record("gate_enum", pid, ok, detail)
            print(f"  [gs-gate] g-enum LLM簇: {detail} (轴={axis}, {reason})", flush=True)


class GatesSynthMixin:
    """门禁+合成层: 公式门禁/端到端合成/变量闭环/弹性合成。
    """

    def _t26_formula_rework(self, node, max_attempts: int = 2) -> "str | None":
        """T26: 把含数字但无公式形式的 claim 改写为 量=表达式。
        T27 改动一（修 B 类·单次无重试）：加逻辑重试 max_attempts=2——第一次失败
        （返回 None：JSON 解析失败或改写结果仍无公式标志）时，换提示角度（追加
        "上次改写未包含公式标志，请把数值关系显式写成 量 = 表达式，例如 带宽 = 2039 GB/s"）
        再试一次，成功即返回新 claim。
        注：内部 _cll(retries=2) 是网络层重试，不是逻辑重试；max_attempts 才是逻辑重试。
        返回改写后的 claim（含公式标志）；全部尝试失败返回 None（调用方保留原 claim）。
        只改 claim 的"形式"，不重核验、不改数值结论方向（保留原 status）。"""
        from harness_backend import call_llm as _cll  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
        base_p = (
            "你是严谨的研究员。下面的事实节点 claim 是一个定量判断（含具体数字），"
            "但没写成公式形式。请把它改写为 `量 = 表达式` 或 `量 ∈ 区间` 形式，"
            "保留原有数值与含义，不要新增事实，不要改变结论方向。\n"
            "输出 JSON：{\"claim\": \"<改写后的完整 claim>\"}。\n"
            "改写后的 claim 必须包含 = 或 ≈ 或 × 或 ÷ 之一（公式形式标志）。\n\n"
            f"【原 claim】\n{node.claim}\n\n"
            "【输出】"
        )
        # T27: 第二次尝试换提示角度——显式强调"量 = 表达式"并给例子
        retry_hint = (
            "\n【重要·上次改写未包含公式标志】请把数值关系显式写成 `量 = 表达式`，"
            "例如 带宽 = 2039 GB/s、成本 = 3.5 USD/hour。"
            "输出必须含 = 或 ≈ 或 × 或 ÷ 之一。"
        )
        for attempt in range(1, max_attempts + 1):
            p = base_p + (retry_hint if attempt >= 2 else "")
            try:
                out, _ = _cll(p, max_tokens=500, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                new_claim = str(d.get("claim") or "").strip()
                if new_claim and T26_FORMULA_MARKER_RE.search(new_claim):
                    if attempt > 1:
                        print(f"  [T27-gate] rework {node.id} OK on attempt {attempt}",
                              flush=True)
                    return new_claim
            except Exception as e:
                print(f"  [T26-gate] rework {node.id} attempt {attempt} error: {e}",
                      flush=True)
        return None


    def _maybe_formula_gate(self):
        """T26/T27: 公式形式门禁（cfg.use_formula_gate 开时）。
        对每个非根(level≥L2)非合成节点，claim 含数字但无公式形式标志
        (= ≈ × ÷ \\frac，与 mech_formula_judge.has_formula 对齐) → 触发公式 rework
        （LLM 改写 claim 为 量=表达式）。
        T27 改动二（修 A 类·时序漏网 + 幂等）：
        - 非根判据从 `n.parent_ids` 改为 level≥L2。实证 A 类漏网节点 N21/N24/N108
          的 parent_ids=[]（质询 rework 改写后/检索失败路径不回填 parent），旧判据
          结构性看不见它们；level≥L2 稳健排除 L1 根维度、覆盖 L2/L3/L4 定量节点。
        - 幂等保护：已被门禁 rework 过的节点（rework_events 里 type=t26_formula_rework
          且 new_claim 已含公式标志）不重复 rework；失败尝试也计入上限，防循环内每轮
          重复 rework 同一节点烧 LLM 调用（每节点合计 ≤ T27_MAX_GATE_ATTEMPTS 次）。
        调用点：分解主循环每轮 decompose+质询完成后各调一次 + 循环结束后合成前再调
        一次（见 run()）——"分解后/合成前"语义不变，合成的 L5 锚点(source=synthesis)
        本就排除，不扰动 L3b 锚点(7/7)。默认关：不改变既有臂行为。"""
        if not getattr(self.cfg, "use_formula_gate", False):
            return
        # 幂等：统计每节点已被门禁 rework 的次数（成功/失败都计，防失败节点每轮重试）
        gate_attempts: dict[str, int] = {}
        for ev in self.rework_events:
            if ev.get("type") == "t26_formula_rework":
                nid = ev.get("node_id")
                if nid:
                    gate_attempts[nid] = gate_attempts.get(nid, 0) + 1
        flagged = [n for n in self.nodes
                   if n.source != "synthesis"
                   and int(str(n.level).lstrip("L")) >= 2
                   and gate_attempts.get(n.id, 0) < T27_MAX_GATE_ATTEMPTS
                   and _t26_needs_formula_rework(n.claim, is_root=False,
                                                formula=getattr(n, "formula", ""))]
        if not flagged:
            print("  [T27-gate] no formula rework needed", flush=True)
            return
        print(f"  [T27-gate] {len(flagged)} node(s) need formula rework: "
              f"{[n.id for n in flagged][:20]}", flush=True)
        from concurrent.futures import ThreadPoolExecutor
        def _do_rework(node):
            return node.id, self._t26_formula_rework(node)
        by_id = {n.id: n for n in flagged}
        with ThreadPoolExecutor(max_workers=min(len(flagged), 4)) as ex:
            results = list(ex.map(_do_rework, flagged))
        fixed = 0
        for nid, new_claim in results:
            node = by_id.get(nid)
            if node is None:
                continue
            old = node.claim
            if new_claim:
                node.claim = new_claim
                node.rework_count += 1
                node.evidence = (f"[t26-formula-gate r{node.rework_count}] 公式形式改写: "
                                 f"{old[:40]} → {new_claim[:40]}")
                self.rework_events.append({
                    "type": "t26_formula_rework",
                    "node_id": nid,
                    "old_claim": old[:80],
                    "new_claim": new_claim[:80],
                    "ok": True,
                })
                fixed += 1
            else:
                # 失败也落 event（幂等计数依据）：该节点已烧过 LLM，不再重试
                self.rework_events.append({
                    "type": "t26_formula_rework",
                    "node_id": nid,
                    "old_claim": old[:80],
                    "new_claim": "",
                    "ok": False,
                })
        print(f"  [T27-gate] {fixed}/{len(flagged)} node(s) reformatted to formula form",
              flush=True)


    def _closure_gate_rework(self, node, violations, max_attempts: int = 2) -> "str | None":
        """闭合一致性 rework: 把"数值≠自己公式 eval"的节点定向修复。

        定位 (D 12-12): 机械层只给出"不一致 + 因子先验"(比值 2^N 提示), 裁定
        哪边错(求值漏乘 vs 定义式本身错)是 LLM 的语义判断——所以 prompt 两边
        都留口子: 先逐因子重算求值, 若公式本身写错了(因子不该在/该在)则改公式。
        返回修复后的 claim (一致性通过) ; 失败返回 None (调用方保留原 claim)。
        """
        from harness_backend import call_llm as _cll
        vlines = "\n".join(
            f"  - {snip} → 机械求值 {lhs:.4g} vs 写值 {rhs:.4g} (比值 {ratio:.2f}; {hint})"
            for lhs, rhs, ratio, snip, hint in violations
        )
        base_p = (
            "你是严谨的研究员。下面节点 claim 里的显式等式经机械求值不自洽"
            "（公式乘积链算出的值和 claim 写的结果对不上），不一致如下：\n"
            f"{vlines}\n\n"
            "注意：机械层只能判定不一致，不能判定哪边是错。两种可能都要排查：\n"
            "A. 求值漏乘——因子写进了公式但乘的时候漏掉了（高频模式，比值常为 2 的幂）；\n"
            "B. 公式本身写错——因子不该在（多乘了）或该在的没写（少乘了）。\n"
            "请按序排查：\n"
            "1. 把公式里每个因子列出来，逐个确认都参与了乘积，重新求值；\n"
            "2. 若重算后仍与写值不符，判断是写值错还是公式错（结合该量的物理含义）；\n"
            "3. 修正错误的一边（改数值或改公式），用正确结果替换，保留原含义与结论方向。\n"
            "输出 JSON：{\"claim\": \"<修复后的完整 claim>\"}。\n"
            f"【原 claim】\n{node.claim}\n\n【输出】"
        )
        from mech_closure import closure_violations
        for attempt in range(1, max_attempts + 1):
            p = base_p + ("\n【上次修复仍未闭合，请逐因子列出后重算】" if attempt >= 2 else "")
            try:
                out, _ = _cll(p, max_tokens=500, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                new_claim = str(d.get("claim") or "").strip()
                # 接受条件: 闭合违例消失 (等式仍在且闭合, 或模型删掉了错误等式 —
                # 后者与 T26 行为一致: 无显式等式 = 无闭合义务)
                if new_claim and new_claim != node.claim and not closure_violations(new_claim):
                    return new_claim
            except Exception as e:
                print(f"  [closure-gate] rework {node.id} attempt {attempt} error: {e}",
                      flush=True)
        return None

    def _maybe_closure_gate(self):
        """闭合等价 hook（cfg.use_closure_gate 开时，默认关 = 行为不变）。

        对每个非合成节点跑 mech_closure.closure_violations（与事后工具
        verify_numeric_claims 单源判据）：显式等式算值≠写值 → 定向 rework。
        幂等保护同 T27：rework_events 里 type=closure_rework 的节点计数，
        每节点合计 ≤ T27_MAX_GATE_ATTEMPTS 次（失败也计数，防循环内重复烧 LLM）。
        调用点：与 _maybe_formula_gate 相同（每轮兜底 + 合成前），两 hook 正交：
        T26 管形式（有没有公式）、本 hook 管等价（公式算得对不对）。
        """
        if not getattr(self.cfg, "use_closure_gate", False):
            return
        from mech_closure import closure_violations
        gate_attempts: dict[str, int] = {}
        for ev in self.rework_events:
            if ev.get("type") == "closure_rework":
                nid = ev.get("node_id")
                if nid:
                    gate_attempts[nid] = gate_attempts.get(nid, 0) + 1
        flagged = []
        for n in self.nodes:
            if n.source == "synthesis":
                continue
            if gate_attempts.get(n.id, 0) >= T27_MAX_GATE_ATTEMPTS:
                continue
            v = closure_violations(n.claim)
            if v:
                flagged.append((n, v))
        if not flagged:
            print("  [closure-gate] no closure violations", flush=True)
            return
        print(f"  [closure-gate] {len(flagged)} node(s) with closure violations: "
              f"{[n.id for n, _ in flagged][:20]}", flush=True)

        def _do(nv):
            n, v = nv
            return n.id, self._closure_gate_rework(n, v)
        by_id = {n.id: n for n, _ in flagged}
        with ThreadPoolExecutor(max_workers=min(len(flagged), 4)) as ex:
            results = list(ex.map(_do, flagged))
        fixed = 0
        for nid, new_claim in results:
            node = by_id.get(nid)
            if node is None:
                continue
            old = node.claim
            if new_claim:
                node.claim = new_claim
                node.rework_count += 1
                node.evidence = (f"[closure-gate r{node.rework_count}] 闭合修复: "
                                 f"{old[:40]} → {new_claim[:40]}")
                self.rework_events.append({
                    "type": "closure_rework", "node_id": nid,
                    "old_claim": old[:80], "new_claim": new_claim[:80], "ok": True,
                })
                fixed += 1
            else:
                self.rework_events.append({
                    "type": "closure_rework", "node_id": nid,
                    "old_claim": old[:80], "new_claim": "", "ok": False,
                })
        print(f"  [closure-gate] {fixed}/{len(flagged)} node(s) closure-fixed", flush=True)

    # ── T30 (2026-12-27): 覆盖门禁（D 12-27 架构指令: 验收=环内 rework 触发器）──
    # 判"模型公式树是否覆盖 3 个顶层收口量"(c_pass/c_hour/λ_raw)。
    # 判据单源: analysis/t30-b2c-semantic-coverage.judge_quantity (importlib 加载,
    # 不复制代码); 独立性约束: rework prompt 只给语义缺口, 不给 gold 公式本体。
    _COVERAGE_GOLD_QUANTITIES = (
        ("N-0", "每个通过任务的总成本 c_pass",
         "把每小时总成本和利用率/产出速率组合成'单个通过任务花多少钱'的最终成本量"),
        ("N-1", "每小时持有成本 c_hour",
         "把一次性(资本/摊销)成本和持续性(运营/电费)成本组合成'每小时总共花多少钱'的量"),
        ("N-3", "原始产出速率 λ_raw",
         "把 prefill 时间和 decode 时间组合成'每秒/每小时能产出多少个任务'的速率量"),
    )
    _COVERAGE_GOLD_REF = Path(__file__).resolve().parents[1] / "gold-52-011367e12.json"
    _COVERAGE_B2C = Path(__file__).resolve().parents[1] / "analysis" / "t30-b2c-semantic-coverage.py"

    def _coverage_load_b2c(self):
        """importlib 加载 B2c 判据模块 (单源, 不复制)。失败返回 None。"""
        import importlib.util
        if not self._COVERAGE_B2C.is_file():
            return None
        spec = importlib.util.spec_from_file_location("_t30_b2c_gate", self._COVERAGE_B2C)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def _coverage_judge_tree(self, b2c) -> list:
        """对 3 个组合量跑 B2c 判据。返回 [{qid, qlabel, covered, node_id, confidence, reason}]。
        content 空/解析失败 → covered=None (unknown, 不计 miss 不计 covered)。"""
        gold = json.loads(self._COVERAGE_GOLD_REF.read_text(encoding="utf-8"))["nodes"]
        gold_by_id = {n["id"]: n for n in gold}
        fnodes = [(n.id, (n.formula or "").strip()) for n in self.nodes
                  if (n.formula or "").strip() and n.id != "ROOT"]
        rows = []
        for qid, qlabel, qsem in self._COVERAGE_GOLD_QUANTITIES:
            gn = gold_by_id.get(qid)
            if gn is None:
                continue
            try:
                r = b2c.judge_quantity(qid, qlabel, gn["formula"], fnodes, "gate")
            except Exception as e:
                print(f"  [coverage-gate] judge {qid} error: {e}", flush=True)
                rows.append({"qid": qid, "qlabel": qlabel, "covered": None,
                             "node_id": None, "confidence": "", "reason": f"judge_error: {e}"})
                continue
            conf = (r.get("confidence") or "").lower()
            nid = r.get("node_id")
            if not conf:  # content 空 (MTP reasoning 烧满) → unknown
                covered = None
            else:
                covered = nid is not None and conf in ("high", "medium")
            rows.append({"qid": qid, "qlabel": qlabel, "covered": covered,
                         "node_id": nid, "confidence": conf,
                         "reason": (r.get("reason") or "")[:120]})
        return rows

    def _coverage_rework_prompt(self, rows: list) -> str:
        """定向 rework prompt: 只给语义缺口 (量名+物理含义+已匹配分量), 不给 gold 公式本体。"""
        lines = []
        for r in rows:
            if r["covered"] is True:
                continue
            status = "已覆盖" if r["covered"] is True else ("未知" if r["covered"] is None else "未覆盖")
            lines.append(f"- {r['qlabel']}（{status}）: 语义={r['qlabel']}")
        gap_lines = "\n".join(
            f"- {r['qlabel']}" for r in rows if r["covered"] is not True)
        matched = [f"{r['node_id']}（{r['qlabel']} 已建模）" for r in rows if r["covered"] is True]
        matched_txt = "\n".join(matched) if matched else "（暂无）"
        return (
            "你在完善一个 LLM 生成的成本/性能建模树。机械审查发现以下顶层收口量"
            "还没有被树中任何一个节点定义（它们是把已建模的分量组合起来的最终量）：\n"
            f"{gap_lines}\n\n"
            "树中已建模的相关分量/已覆盖量（可作为组合的输入）：\n{matched_txt}\n\n"
            "请补上缺失的组合节点：用已建模的分量写出这些收口量的定义式"
            "（例如 每小时总成本=一次性成本+持续性成本 这类把分量组合成最终量的等式，"
            "按该问题的实际物理含义写，不要照抄我给的例子结构）。\n"
            "输出 JSON：{\"claims\": [{\"claim\": \"<量名 = 表达式, 含物理含义说明>\", "
            "\"formula\": \"<量名 = 表达式, 纯公式形式>\", "
            "\"parent_hint\": \"<该组合节点应挂在哪个已有节点附近, 节点 id 或 'root'>\"}]}\n"
            "【输出】"
        )

    def _maybe_coverage_gate(self):
        """T30 覆盖门禁 hook（cfg.use_coverage_gate 开时, 默认关 = 行为不变）。

        合成前判 3 个顶层收口量覆盖 (B2c 概念级语义判据)。覆盖 < coverage_gate_min
        → 定向 rework (补组合节点) → 重判, 至达标或显式放弃 (S95 无硬顶, 每轮记 cost 账)。
        幂等: rework_events type=coverage_rework 计数, 连续 3 轮覆盖无提升 → 写放弃记录停。
        """
        if not getattr(self.cfg, "use_coverage_gate", False):
            return
        b2c = self._coverage_load_b2c()
        if b2c is None:
            print("  [coverage-gate] B2c 判据模块不可用, 跳过 (不静默)", flush=True)
            return
        min_cov = float(getattr(self.cfg, "coverage_gate_min", 2.0 / 3.0))
        prev_best = None
        abandoned = False
        for rnd in range(1, 100):  # S95 无硬顶; 100 是防失控的保险丝, 不是 rework 上限
            rows = self._coverage_judge_tree(b2c)
            known = [r for r in rows if r["covered"] is not None]
            n_cov = sum(1 for r in rows if r["covered"] is True)
            denom = len(known) or len(rows)
            frac = n_cov / denom
            print(f"  [coverage-gate] r{rnd}: {n_cov}/{denom} 收口量覆盖 "
                  f"({'PASS' if frac >= min_cov else 'BLOCK'}) "
                  f"{[(r['qid'], r['node_id']) for r in rows]}", flush=True)
            if frac >= min_cov:
                print(f"  [coverage-gate] 达标 (>= {min_cov:.2f}), 放行合成", flush=True)
                return
            # 显式放弃: 连续 3 轮覆盖无提升
            if prev_best is not None and n_cov <= prev_best:
                self._coverage_no_gain = getattr(self, "_coverage_no_gain", 0) + 1
            else:
                self._coverage_no_gain = 0
            prev_best = max(prev_best or 0, n_cov)
            if self._coverage_no_gain >= 3:
                self.rework_events.append({
                    "type": "coverage_rework", "node_id": "ABANDON",
                    "old_claim": "", "new_claim": "", "ok": False,
                    "note": f"连续 3 轮覆盖无提升 ({n_cov}/{denom}), 显式放弃 (S95), "
                            f"cost 账见 coverage_rework events",
                })
                print(f"  [coverage-gate] 显式放弃: 连续 3 轮无提升, 放行合成 (回执标 degraded)",
                      flush=True)
                abandoned = True
                break
            # 定向 rework (独立性约束: 只给语义缺口, 不给 gold 公式本体)
            prompt = self._coverage_rework_prompt(rows)
            try:
                from harness_backend import call_llm as _cll
                out, usage = _cll(prompt, max_tokens=2000, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                claims = d.get("claims") or []
                added = 0
                for c in claims:
                    claim = str(c.get("claim") or "").strip()
                    if not claim:
                        continue
                    formula = str(c.get("formula") or "").strip()
                    self._nid += 1
                    rec = NodeRecord(
                        id=f"N{self._nid}", claim=claim, level="L2",
                        source="coverage_rework",
                        formula=formula,
                        parent_ids=["ROOT"],
                    )
                    self.nodes.append(rec)
                    added += 1
                self.rework_events.append({
                    "type": "coverage_rework", "node_id": f"gate-r{rnd}",
                    "old_claim": f"coverage {n_cov}/{denom}",
                    "new_claim": f"+{added} nodes", "ok": added > 0,
                    "tokens": (usage or {}).get("total_tokens", 0) if isinstance(usage, dict) else 0,
                })
                print(f"  [coverage-gate] r{rnd}: +{added} 组合节点, 重判", flush=True)
            except Exception as e:
                print(f"  [coverage-gate] r{rnd} rework error: {e}", flush=True)
                self.rework_events.append({
                    "type": "coverage_rework", "node_id": f"gate-r{rnd}",
                    "old_claim": "", "new_claim": "", "ok": False,
                    "note": f"rework_error: {e}",
                })
        if abandoned:
            self.state = getattr(self, "state", None)  # 不改状态, 放行合成, 回执标 degraded

    # ── T37-B (2026-12-12): 树级机械闭合（结构门禁）──
    # 从子节点值 + op_relation 组装父节点公式, 机械求值 vs 父节点写值。
    # 与 T36 节点级闭合正交: T36 查单节点内一致性, 本组件查跨节点组装一致性。
    # op_relation 用 S1/S2 占位符, 按该父节点子节点顺序解析。

    _TREE_OP_RE = re.compile(r"S\d+")
    _TREE_NUM_RE = re.compile(r"[\d,]+(?:\.\d+)?(?:e-?\d+)?")

    def _extract_parent_result(self, claim: str):
        """提取父 claim 的"写值"（计算结果）。r11 修 (2026-12-12): r10 实证
        取第一个 = 后的数会把定义式系数/输入参数当写值 (N46 抓 10, N68 抓 300W,
        N72 抓 860, N103 抓区间下限 0.2 → 5 flag 中 4 误报, 0/5 fixed 真因)。
        单源复用 mech_closure._EQUATION (产品链等式, 环内 closure-gate 同款判据):
        只有 claim 里存在"数字乘链 ≈/= 结果 单位"的显式计算等式才有机械写值可比;
        定义式 (右端含变量名) 无产品链等式 → None → 跳过。
        返回 [(value, unit), ...] (claim 可含多个等式, 全部返回)。"""
        from mech_closure import _EQUATION
        out = []
        for m in _EQUATION.finditer(claim):
            out.append((float(m.group("res").replace(",", "")), m.group("unit")))
        return out

    def _child_value(self, child: "NodeRecord"):
        """从子节点 formula/claim 提取数值（等式右端优先, 否则第一个数字）。"""
        txt = child.formula or child.claim
        m = re.search(r"[=≈]\s*([\d,]+(?:\.\d+)?(?:e-?\d+)?)", txt)
        if m:
            return float(m.group(1).replace(",", ""))
        m = self._TREE_NUM_RE.search(txt)
        return float(m.group(0).replace(",", "")) if m else None

    def _assemble_parent(self, parent: "NodeRecord", children: list["NodeRecord"]):
        """用子节点值 + op_relation 组装父节点数值。返回 (value, expr_str) 或 (None, None)。"""
        rel = children[0].op_relation
        if not rel:
            return None, None
        # 占位符 → 子节点顺序映射
        sid_map = {}
        for i, c in enumerate(children, 1):
            sid_map[f"S{i}"] = c
        tokens = self._TREE_OP_RE.findall(rel)
        if not tokens:
            return None, None
        vals, parts = {}, []
        for t in tokens:
            c = sid_map.get(t)
            if c is None:
                return None, None
            v = self._child_value(c)
            if v is None:
                return None, None
            vals[t] = v
            parts.append(f"{c.id}={v:g}")
        expr = rel
        for t, v in vals.items():
            expr = expr.replace(t, f"({v:g})")
        try:
            val = eval(expr, {"__builtins__": {}}, {"max": max, "min": min})
        except Exception:
            return None, None
        return float(val), ", ".join(parts)

    def _tree_closure_rework(self, parent, assembled, expr_parts, claimed, max_attempts: int = 2,
                             child_claims: list = None):
        """树级闭合 rework: 组装值 ≠ 父节点写值 → LLM 定向修复（改父 claim 或子节点值）。
        r11 修: 加 child_claims——r10 实证只给 "N53=64000" 数值碎片时 LLM 无从判断
        哪边错 (0/5 fixed, note 全空), 必须给子节点 claim 原文。"""
        from harness_backend import call_llm as _cll
        ratio = assembled / claimed if claimed else float("nan")
        child_block = ""
        if child_claims:
            child_block = "\n【子节点 claim 原文】\n" + "\n".join(child_claims) + "\n"
        base_p = (
            "你是严谨的研究员。下面父节点的数值与其子节点按运算关系组装出的值不一致：\n"
            f"  - 运算关系: {expr_parts}\n"
            f"  - 机械组装值: {assembled:.4g}\n"
            f"  - 父节点写值: {claimed:.4g} (比值 {ratio:.2f})\n"
            f"{child_block}\n"
            "机械层只能判定不一致, 不能判定哪边错。三种可能都要排查:\n"
            "A. 子节点数值错（单位/量级/漏因子）——对照子节点 claim 的数值来源;\n"
            "B. 父节点写值错（求值漏乘/单位换算错）——用组装值修正父 claim;\n"
            "C. 运算关系标注错（不该乘的乘了/该乘的没乘/根本不是算术组合）——"
            "此时父 claim 本身没错, 输出原 claim 并在 note 里说明'关系标注错, 父值正确'。\n"
            "输出 JSON: {\"claim\": \"<修复后的父节点 claim>\", \"note\": \"<一句话说明改了哪边、为什么>\"}。\n"
            f"【父节点 claim】\n{parent.claim}\n\n【输出】"
        )
        for attempt in range(1, max_attempts + 1):
            p = base_p + ("\n【上次修复后仍不一致, 请逐因子列出后重算】" if attempt >= 2 else "")
            try:
                out, _ = _cll(p, max_tokens=500, temperature=0.2, retries=2)
                d = _extract_json(out or "") or {}
                new_claim = str(d.get("claim") or "").strip()
                note = str(d.get("note") or "").strip()
                if new_claim and new_claim != parent.claim:
                    # 接受条件: 新 claim 的写值与组装值闭合（双口径, 同 mech_closure）。
                    # r11 修: 写值提取单源换 _EQUATION (同检测侧), 防定义式误抓。
                    results = self._extract_parent_result(new_claim)
                    for nc, unit in results:
                        if nc <= 0:
                            continue
                        from mech_closure import _result_scale
                        scale = _result_scale(unit, assembled)
                        ratios = [assembled / nc]
                        if scale != 1.0:
                            ratios.append(assembled / (nc * scale))
                        if any(0.5 <= r <= 2.0 for r in ratios):
                            return new_claim, note
            except Exception as e:
                print(f"  [tree-closure] rework {parent.id} attempt {attempt} error: {e}",
                      flush=True)
        return None, ""

    def _annotate_op_relations(self, parent_children: dict[str, list]):
        """T37-C: 独立 op_relation 标注 pass。

        背景: 把 op_relation 塞进分解大 prompt (16k-49k 字符) 里, 27b 不输出
        (指令稀释, r9 实测 0% 覆盖)。改为分解后单独发小 prompt 补标:
        任务聚焦、prompt 小、服从性高 (探针小 prompt 已验证 27b 能正确标注)。

        对每个有 >=2 子节点且尚未标注的父节点, 按 4 个/批发 prompt:
          父 claim + 子节点 claim 清单 → 输出 {父id: op_relation}
        回填到 children[0].op_relation (_assemble_parent 读该字段)。
        幂等: 已有标注的父节点跳过。gate 关时 _maybe_tree_closure 提前 return, 不触发。
        """
        todo = []
        for pid, children in parent_children.items():
            if len(children) < 2:
                continue
            if children[0].op_relation:
                continue
            parent = next((n for n in self.nodes if n.id == pid), None)
            if parent is None:
                continue
            todo.append((pid, parent, children))
        if not todo:
            return
        BATCH = 4
        annotated = 0
        for bi in range(0, len(todo), BATCH):
            batch = todo[bi:bi + BATCH]
            lines = []
            for pid, parent, children in batch:
                lines.append(f"父节点 {pid}: {parent.claim}")
                for i, c in enumerate(children, 1):
                    lines.append(f"  S{i}: {c.claim}")
            prompt = (
                "你是严谨的研究员。下面给出若干父节点及其子节点（S1/S2/... 按顺序）。\n"
                "对每个父节点, 判断父节点 claim 中的数值是否能由子节点 claim 中的数值经算术运算得到。\n"
                "判断要宽松: 用得上任意一个或几个子节点即可（不必全部用上）; 父值等于某一个子值也算（如 \"S2\"）;\n"
                "允许近似（约等于/数量级一致即算）; 子节点 claim 里有多个数值时取与父值匹配的那个。\n"
                "若能, 写出运算表达式, 用 S1/S2/S3... 按子节点顺序占位（如 \"S1*S2\"、\"(S1+S2)*S3\"、\"S1/S2\"、\"S2\"）。\n"
                "仅当父节点 claim 是纯定性判断（无数值）或子节点数值确实拼不出父值时, 才留空字符串 \"\"。\n\n"
                + "\n".join(lines) + "\n\n"
                '只输出 JSON: {"父id": "表达式或空串", ...}\n'
                f'例: {{"F1": "S1+S2", "F2": "S2", "F3": ""}}'
            )
            out, _ = call_llm(prompt, max_tokens=1500, temperature=0.0, retries=2)
            d = _extract_json(out or "")
            if not isinstance(d, dict):
                continue
            for pid, parent, children in batch:
                rel = d.get(pid)
                if isinstance(rel, str):
                    rel = rel.strip()
                    # 只接受算术表达式（S 占位符 + 数字 + +-*/() 与小数点）或空串;
                    # 禁逗号（eval 会把 "a, b" 解析成 tuple → float() 崩）;
                    # 禁 &/|/逻辑词（非算术, eval 语义错, r10 预检发现 N57/N58）。
                    if rel == "" or re.fullmatch(r"[S\d\s().+\-*/^%]+", rel) and re.search(r"S\d+", rel):
                        children[0].op_relation = rel
                        if rel:
                            annotated += 1
        print(f"  [op-relation] annotated {annotated}/{len(todo)} parents", flush=True)

    def _maybe_tree_closure(self):
        """T37-B: 树级机械闭合 hook（cfg.use_structure_gate 开时, 默认关 = 行为不变）。

        对每个有 op_relation 标注的父节点: 子节点值组装 vs 父节点写值,
        不一致 → 定向 rework。幂等保护同 T26/T36（rework_events type=tree_closure_rework）。
        调用点: 合成前（同 T26/T36 位置）——此时子节点值已被 T26/T36 治理过。
        """
        if not getattr(self.cfg, "use_structure_gate", False):
            return
        gate_attempts: dict[str, int] = {}
        for ev in self.rework_events:
            if ev.get("type") == "tree_closure_rework":
                nid = ev.get("parent_id")
                if nid:
                    gate_attempts[nid] = gate_attempts.get(nid, 0) + 1
        # 按父节点分组
        parent_children: dict[str, list] = {}
        for n in self.nodes:
            for pid in n.parent_ids:
                parent_children.setdefault(pid, []).append(n)
        # T37-C: 先补标 op_relation（独立小 prompt pass, 分解大 prompt 里 27b 不输出）
        self._annotate_op_relations(parent_children)
        flagged = []
        for pid, children in parent_children.items():
            parent = next((n for n in self.nodes if n.id == pid), None)
            if parent is None or len(children) < 2:
                continue
            if not children[0].op_relation:
                continue
            if gate_attempts.get(pid, 0) >= T27_MAX_GATE_ATTEMPTS:
                continue
            assembled, expr_parts = self._assemble_parent(parent, children)
            if assembled is None:
                continue
            # r11 修 (2026-12-12): 写值提取单源换 mech_closure._EQUATION (产品链等式)。
            # 旧 regex 取第一个 = 后的数, 定义式 claim 会把系数/输入参数当写值
            # (r10 实证 5 flag 中 4 误报, 0/5 fixed 真因)。无显式计算等式 → 跳过。
            results = self._extract_parent_result(parent.claim)
            if not results:
                continue
            from mech_closure import _result_scale
            any_closed = False
            for claimed, unit in results:
                if claimed <= 0:
                    continue
                scale = _result_scale(unit, assembled)
                ratios = [assembled / claimed]
                if scale != 1.0:
                    ratios.append(assembled / (claimed * scale))
                if any(0.5 <= r <= 2.0 for r in ratios):
                    any_closed = True
                    break
            if not any_closed:
                flagged.append((parent, assembled, expr_parts, results[0][0]))
        if not flagged:
            print("  [tree-closure] no tree-level closure violations", flush=True)
            return
        print(f"  [tree-closure] {len(flagged)} parent(s) with tree closure violations: "
              f"{[p.id for p, *_ in flagged][:20]}", flush=True)

        def _do(item):
            p, a, ep, c = item
            cc = [f"{ch.id}: {ch.claim}" for ch in
                  [n for n in self.nodes if p.id in (n.parent_ids or [])][:6]]
            return p.id, self._tree_closure_rework(p, a, ep, c, child_claims=cc)
        by_id = {p.id: p for p, *_ in flagged}
        with ThreadPoolExecutor(max_workers=min(len(flagged), 4)) as ex:
            results = list(ex.map(_do, flagged))
        fixed = 0
        for nid, res in results:
            node = by_id.get(nid)
            if node is None:
                continue
            new_claim, note = res
            old = node.claim
            if new_claim:
                node.claim = new_claim
                node.rework_count += 1
                node.evidence = (f"[tree-closure r{node.rework_count}] 树级闭合修复: "
                                 f"{old[:40]} → {new_claim[:40]} ({note[:40]})")
                self.rework_events.append({
                    "type": "tree_closure_rework", "parent_id": nid,
                    "old_claim": old[:80], "new_claim": new_claim[:80],
                    "note": note[:80], "ok": True,
                })
                fixed += 1
            else:
                self.rework_events.append({
                    "type": "tree_closure_rework", "parent_id": nid,
                    "old_claim": old[:80], "new_claim": "", "ok": False,
                })
        print(f"  [tree-closure] {fixed}/{len(flagged)} parent(s) tree-closure-fixed", flush=True)

    def _repair_orphans(self):
        """机械孤儿修复: level>=L2 且 parent_ids 为空或全指向不存在 id 的节点。
        0 LLM。策略: 按 level-1 层找 claim 文本重叠最高的节点挂上去;
        找不到就标 degraded + evidence 注明孤儿原因 (不静默吞)。"""
        existing = {n.id for n in self.nodes}
        by_level: dict[int, list] = {}
        for n in self.nodes:
            lv = int(str(n.level).lstrip("L"))
            by_level.setdefault(lv, []).append(n)
        repaired, marked = 0, 0
        for n in self.nodes:
            lv = int(str(n.level).lstrip("L"))
            if lv < 2:
                continue
            bad = [pid for pid in (n.parent_ids or []) if pid not in existing]
            if not bad and n.parent_ids:
                continue  # 正常
            # 孤儿: 找 level-1 层最佳父 (L2 孤儿挂 L1 根是合法的——
            # r15 N20[K_eff 定义] 就该挂某 L1 维度)
            candidates = by_level.get(lv - 1, [])
            best, best_score = None, 0.0
            for c in candidates:
                if c.id == n.id:
                    continue
                # 简单重叠: 共享 4-char shingle 比例
                shingles_n = {n.claim[i:i+4] for i in range(max(0, len(n.claim)-4))}
                shingles_c = {c.claim[i:i+4] for i in range(max(0, len(c.claim)-4))}
                if not shingles_n or not shingles_c:
                    continue
                score = len(shingles_n & shingles_c) / len(shingles_n | shingles_c)
                if score > best_score:
                    best, best_score = c, score
            if best and best_score >= 0.08:
                n.parent_ids = [best.id]
                n.evidence = (f"[orphan-repair] 原 parent_ids 无效 → 挂 {best.id} "
                              f"(Jaccard={best_score:.2f})。{n.evidence}"[:300])
                repaired += 1
            else:
                n.status = "degraded"
                n.evidence = (f"[orphan] parent_ids 无效且无合理父节点 "
                              f"(best Jaccard={best_score:.2f} < 0.08)。{n.evidence}"[:300])
                marked += 1
        if repaired or marked:
            print(f"  [orphan-repair] {repaired} repaired, {marked} marked degraded",
                  flush=True)
            self.rework_events.append({"type": "orphan_repair",
                                       "repaired": repaired, "marked": marked})

    def _maybe_end2end_synthesis(self):
        """T22: 分解跑完后补端到端数值合成（cfg.use_end2end_synthesis 开时）。
        把三主链最终点值落成新树节点（source=synthesis, parent 指对应主链根）。
        失败不抛——合成是加分项，挂了也不影响已跑完的因子树。"""
        if not getattr(self.cfg, "use_end2end_synthesis", False):
            return
        print("  [T22-synth] end2end synthesis enabled — synthesizing final point values...", flush=True)
        try:
            nodes_dicts = [{
                "id": n.id, "claim": n.claim, "level": n.level,
                "parent_ids": n.parent_ids,
            } for n in self.nodes]
            new_nodes, diag = synthesize_end2end_nodes(self.question, nodes_dicts, self.qid)
            for nd in new_nodes:
                self._nid += 1
                rec = NodeRecord(
                    id=nd["id"], claim=nd["claim"], level=nd["level"],
                    source=nd["source"], status=nd["status"],
                    evidence=nd.get("evidence", ""),
                    parent_ids=nd["parent_ids"], edge_type=nd.get("edge_type", "cartesian"),
                )
                self.nodes.append(rec)
            mm = diag.get("model_matches_canonical", {})
            print(f"  [T22-synth] added {len(new_nodes)} synthesis nodes "
                  f"{[nd['id'] for nd in new_nodes]} | model_matches_canonical={mm} "
                  f"| chain_roots={diag.get('chain_roots')}", flush=True)
            self.rework_events.append({"type": "t22_end2end_synthesis",
                                       "n_added": len(new_nodes),
                                       "model_matches_canonical": mm,
                                       "chain_roots": diag.get("chain_roots")})
        except Exception as e:
            print(f"  [T22-synth] FAILED (non-fatal, tree unchanged): {e}", flush=True)
            self.rework_events.append({"type": "t22_end2end_synthesis_failed", "error": str(e)})


    def _maybe_variable_closure_gate(self):
        """T31: 变量闭环门禁（cfg.suggested_variable_closure_gate 开时）。
        合成终态后检查 L2 闭包：对树内无定义的变量注入显式定义节点。
        0 LLM、确定性、只增节点、不改既有节点 claim（判据层 import
        mech_formula_judge，不复制逻辑）。在 T22/T24 合成之后跑，
        覆盖合成节点消费的新变量。失败不抛——门禁是加分项，挂了不影响
        已跑完的树（同 T22/T24 非致命口径）。"""
        if not getattr(self.cfg, "suggested_variable_closure_gate", False):
            return
        print("  [T31-closure] variable closure gate enabled...", flush=True)
        try:
            nodes_dicts = [{
                "id": n.id, "claim": n.claim, "level": n.level,
                "parent_ids": n.parent_ids,
            } for n in self.nodes]
            new_nodes, diag = variable_closure_gate(nodes_dicts)
            for nd in new_nodes:
                self._nid += 1
                rec = NodeRecord(
                    id=nd["id"], claim=nd["claim"], level=nd["level"],
                    source=nd["source"], status=nd["status"],
                    evidence=nd.get("evidence", ""),
                    parent_ids=nd["parent_ids"], edge_type=nd.get("edge_type", "cartesian"),
                )
                self.nodes.append(rec)
            print(f"  [T31-closure] injected {len(new_nodes)} definition nodes "
                  f"(defined={diag['n_defined']}, assumed={diag['n_assumed']}, "
                  f"still_missing={diag['n_still_missing']})", flush=True)
            self.rework_events.append({"type": "t31_variable_closure",
                                       "n_added": len(new_nodes), **diag})
        except Exception as e:
            print(f"  [T31-closure] FAILED (non-fatal, tree unchanged): {e}", flush=True)
            self.rework_events.append({"type": "t31_variable_closure_failed", "error": str(e)})


    def _maybe_elasticity_synthesis(self):
        """T24: 分解跑完后补因子弹性 + 配置排名合成（cfg.use_elasticity_synthesis 开时）。
        在 T22 端到端合成之后跑（弹性/排名依赖同一 canonical 口径）。
        让模型对关键因子算弹性 dln(c_pass)/dln(param) + 对 V100×8/3090×4 两配置
        各算 c_pass 对比排名，落成新树节点（source=synthesis, L5）。
        失败不抛——合成是加分项，挂了也不影响已跑完的因子树。"""
        if not getattr(self.cfg, "use_elasticity_synthesis", False):
            return
        print("  [T24-synth] elasticity + config-ranking synthesis enabled...", flush=True)
        try:
            nodes_dicts = [{
                "id": n.id, "claim": n.claim, "level": n.level,
                "parent_ids": n.parent_ids,
            } for n in self.nodes]
            new_nodes, diag = synthesize_elasticity_rank_nodes(
                self.question, nodes_dicts, self.qid)
            for nd in new_nodes:
                self._nid += 1
                rec = NodeRecord(
                    id=nd["id"], claim=nd["claim"], level=nd["level"],
                    source=nd["source"], status=nd["status"],
                    evidence=nd.get("evidence", ""),
                    parent_ids=nd["parent_ids"], edge_type=nd.get("edge_type", "cartesian"),
                )
                self.nodes.append(rec)
            mm = diag.get("model_matches_canonical", {})
            print(f"  [T24-synth] added {len(new_nodes)} elasticity/rank nodes "
                  f"{[nd['id'] for nd in new_nodes]} | model_matches_canonical={mm}", flush=True)
            self.rework_events.append({"type": "t24_elasticity_synthesis",
                                       "n_added": len(new_nodes),
                                       "model_matches_canonical": mm})
        except Exception as e:
            print(f"  [T24-synth] FAILED (non-fatal, tree unchanged): {e}", flush=True)
            self.rework_events.append({"type": "t24_elasticity_synthesis_failed", "error": str(e)})


