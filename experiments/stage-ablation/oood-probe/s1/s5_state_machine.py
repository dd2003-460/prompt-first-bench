# -*- coding: utf-8 -*-
"""T53 目标函数驱动的 decomp 状态机（成璐 2026-11-09 中期目标）。

核心区别 vs v17 (s5_hierarchy.py)：
- v17: 无限预算 BFS, R1 饱和停止, S_α 单调增 → Goodhart 刷分 (1930 nodes)
- T53: 显式目标函数裁决每个状态转移, 冗余惩罚, 边际信息增益停止, 防泄漏审计

状态集合: {IDLE, DECOMPOSE, VERIFY, REWORK, STOP}
转移条件全部由目标函数 J_* 机器裁决，不靠 LLM 自觉。

防泄漏: 所有 prompt/日志/中间产物不得包含题目原文关键实体。
leak_check() 每轮输出后执行，命中即 raise LeakError 中止。
"""
import json
import prompts  # prompt 单一来源（常量 + 模板函数）
from prompts import EDGE_TYPE_PROMPT, EDGE_PREDICT_PROMPT
import math
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from harness_backend import call_llm  # 2026-12-11: 可插拔后端 (默认 Local=ablation_harness.call_llm, 零行为变化)
from s5_pipeline import (
    _extract_json, _perturb, decompose, gap_check,
    search_node, verify_node,
)

# AC7 可复现（2026-11-16）：SM_SEED 环境变量固定随机采样（默认 -1 = 不固定，向后兼容）。
# random 是单例模块，这里 seed 后 line 355 局部 `import random` 拿到的也是同一全局状态。
import os  # 2026-12-20: 模块级 os——1116/222/339/494 等处裸 os.environ/os.path 依赖它
# (12-19 fd261246f 只加了 `import os as _os`, verify 分块路径首次执行即 NameError)
import os as _os
import random as _random
_SM_SEED = int(_os.environ.get("SM_SEED", "-1"))
if _SM_SEED >= 0:
    _random.seed(_SM_SEED)


# ─────────────────────────────────────────────
# 防泄漏
# ─────────────────────────────────────────────


# M 层拆分 (2026-12-11): 纯函数+数据类已抽到 s5_core.py, 此处 re-export 保持接口冻结 (M2)。
# 外部脚本 `from s5_state_machine import X` 全部不受影响。
from s5_core import (  # noqa: F401
    LeakError, extract_entities, leak_check,
    ObjectiveConfig, _ngram_overlap, marginal_gain,
    classify_inst_proc, is_admission_exempt, strict_admission_exempt,
    _t26_exempt, _t26_needs_formula_rework, sku_family_set,
    _wp_head, is_workpoint, _skeleton, _wp_quant_tier,
    find_wp_merge_groups, make_wp_table_record,
    judge_necessary_batch, judge_necessary, classify_edge, classify_edge_var,
    redundancy_score, S_alpha_corrected, balanced_frontier_select,
    formula_has_threshold_structure,
    State, NodeRecord, SMResult,
    _gate_h_audit_reason, GATE_H_ASSIGNED_RE,
)

# M 层拆分② (2026-12-11): 类方法按职责拆到 s5_mixins.py, 此处 re-export 保持接口冻结 (M2)。
from s5_mixins import (  # noqa: F401
    DecomposeMixin, VerifyReworkMixin, GatesSynthMixin, GateSplitMixin,
)

class DecompStateMachine(DecomposeMixin, VerifyReworkMixin, GatesSynthMixin, GateSplitMixin):
    """目标函数驱动的 decomp 状态机。
    
    用法:
        sm = DecompStateMachine(question, qid="gpu", cfg=ObjectiveConfig())
        result = sm.run()
    """

    def __init__(self, question: str, qid: str = "gpu",
                 cfg: Optional[ObjectiveConfig] = None):
        self.question = question
        self._nid = 0  # C3: 全局唯一节点 id（旧逻辑按 len(self.nodes)+1 编号，同轮 batch 内互相覆盖 → 跨 level 撞号）
        self.qid = qid
        self.cfg = cfg or ObjectiveConfig()
        self.entities = extract_entities(question)
        self.nodes: list[NodeRecord] = []
        self.confirmed: list[tuple] = []  # [(id, claim, status)]
        self.rounds_log: list[dict] = []
        self.state = State.IDLE
        self.leak_hits_total = 0
        self.challenge_log: list[dict] = []  # D-质询审计（2026-11-16）：各层反方质询记录
        self.rework_events = []
        self.contradiction_events: list[dict] = []  # D33: 全局矛盾扫描事件（喂回 decompose + 度量）
        self._gain_history: list[float] = []
        self.dropped_redundant = 0
        self.objective: Optional[dict] = None  # Decision 19: 模型自估计终点目标函数（L1 轮产出）
        self.objective_mode: str = "formula"  # #31 消融臂: formula=P1_L1_SKELETON(公式版) / text=P1_L1_TEXT(文字版)
        self.ckpt_round = 0  # 2026-11-16: resume 时记录 ckpt round（verify-only 批次号基准）
        self._no_ness_streak = 0
        self.network_degraded = False  # E8: 出口探针结果，run() 开头设置
        self._recon_cache: Optional[str] = None  # 2026-12-11: 候选族侦察检索结果（全程一次，喂分解 prompt）
        # 2026-12-11: general 思考动作分阶段注入开关线程到模块级（供 verify_node/synthesize_answer 独立函数读）
        from general_stages import set_enabled as _gs_set
        _gs_set(getattr(self.cfg, "use_general_stages", False))
        # 2026-12-11: 跨阶段回退信号累积（verify 阶段模型可选 return_to="decompose"，
        # 主循环每轮 drain 模块级缓冲到这里，_decompose_layer 下一轮喂回分解 prompt）。
        self._pending_returns: list[dict] = []
        # 2026-12-19: g-tier strict 模式的题面值豁免集——run 开始时从题面解析
        # 数值常量，等式里的题面给定常数不需 param_table 声明。
        if getattr(self.cfg, "use_evidence_tier", False):
            import evidence_tier as _et
            _qv = _et.register_question_values(question)
            if _qv:
                print(f"  [SM] tier: 题面值注册 {len(_qv)} 个: {_qv[:12]}", flush=True)
        # 防御：模块级缓冲跨实例共享，开关关时清掉残留，防上个开着的实例留下的
        # return 信号被无关实例意外消费（开关是实例级，缓冲是模块级）。
        if not getattr(self.cfg, "use_general_stages", False):
            from general_stages import drain_returns as _dr_clear
            _dr_clear()

    def _safe_prompt(self, template: str, **kwargs) -> str:
        """填充 prompt 后做 leak check。
        注意: prompt 本身需要引用题目才能让模型拆——但产出（nodes）不能回显题目。
        所以这里检查的是"产出"而非"prompt"。
        """
        return template.format(**kwargs) + _perturb()

    def _check_output_leak(self, text: str, context: str):
        """检查 LLM 输出是否泄漏题目实体到产出中。"""
        hits = leak_check(text, self.entities)
        if hits:
            self.leak_hits_total += len(hits)
            raise LeakError(f"[{context}] LEAK DETECTED: {hits[:5]}... "
                           f"(total {len(hits)} entities matched)")

    def _save_checkpoint(self, rnd: int):
        """每轮结束把当前树状态落盘。resume 时读回继续。

        树形目录结构（2026-11-18）：
        checkpoints/sm-{qid}-r{rnd}/
          meta.json              # 全局状态
          N1/                    # 根节点文件夹
            node.md              # 可读文档
            node.json            # 机器解析
            N2/                  # N1 的子节点
              node.md
              node.json
              N4/                # N2 的子节点
                node.md
                node.json
            N3/
              node.md
              node.json

        每个父节点文件夹 = 一个索引，打开就能看到所有子节点。
        原子写：meta.json 先写 tmp 再 os.replace。"""
        import os
        # 2026-11-23: SM_CKPT_DIR 环境变量可重定向 checkpoint 输出目录 (默认 checkpoints, 行为不变)。
        # 动机: 去脚手架实验等并行 run 不能覆盖原始 sm-{qid}-r1 数据 (15:53 事故: smoke 覆盖 39 个已跟踪文件, git 恢复)。
        ckpt_dir = os.environ.get("SM_CKPT_DIR", "checkpoints")
        base = os.path.join(ckpt_dir, f"sm-{self.qid}-r{rnd}")
        os.makedirs(base, exist_ok=True)

        # 写 meta.json（原子）
        meta = {
            "qid": self.qid,
            "question": self.question,
            "round": rnd,
            "state": self.state.value,
            "dropped_redundant": self.dropped_redundant,
            "leak_hits_total": self.leak_hits_total,
            "network_degraded": self.network_degraded,
            "objective": self.objective,
            "objective_mode": self.objective_mode,
            "challenge_log": self.challenge_log,
            "rework_events": self.rework_events,
            "contradiction_events": self.contradiction_events,
            "n_nodes": len(self.nodes),
        }
        meta_path = os.path.join(base, "meta.json")
        meta_tmp = meta_path + ".tmp"
        with open(meta_tmp, "w") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(meta_tmp, meta_path)

        # 构建树：node_id -> node, parent_id -> [child_ids]
        node_map = {n.id: n for n in self.nodes}
        children = {}  # parent_id -> [child_ids]
        roots = []
        for n in self.nodes:
            if not n.parent_ids:
                roots.append(n.id)
            for pid in n.parent_ids:
                if pid not in children:
                    children[pid] = []
                children[pid].append(n.id)

        # 层级编号：node_id -> "1", "1.1", "1.1.3"
        # 按 parent_ids 排序，保证兄弟节点顺序稳定
        def sort_key(nid):
            # N1 < N2 < ... < N10（数字排序，不是字典序）
            num = int(str(nid).lstrip("N"))
            return num

        level_ids = {}  # node_id -> "1.1.3"
        _visited = set()  # 环检测：防止 parent_ids 有环导致无限递归
        def assign_level_ids(node_id, prefix):
            if node_id in _visited:
                return  # 检测到环，跳过
            _visited.add(node_id)
            level_ids[node_id] = prefix
            kids = sorted(children.get(node_id, []), key=sort_key)
            for i, kid in enumerate(kids, 1):
                assign_level_ids(kid, f"{prefix}.{i}" if prefix else str(i))

        for i, root_id in enumerate(sorted(roots, key=sort_key), 1):
            assign_level_ids(root_id, str(i))

        # 递归写树（用层级编号做目录名）
        _write_visited = set()  # 环检测：同 assign_level_ids
        def write_node_tree(node_id, current_dir):
            if node_id in _write_visited or node_id not in level_ids:
                return  # 环或环检测时跳过的节点，不写
            _write_visited.add(node_id)
            node = node_map[node_id]
            dir_name = level_ids[node_id]  # "1", "1.1", "1.1.3"
            node_dir = os.path.join(current_dir, dir_name)
            os.makedirs(node_dir, exist_ok=True)

            # 写 node.json
            node_json_path = os.path.join(node_dir, "node.json")
            node_json_tmp = node_json_path + ".tmp"
            with open(node_json_tmp, "w") as f:
                json.dump(vars(node), f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(node_json_tmp, node_json_path)

            # 写 node.md（可读）
            node_md_path = os.path.join(node_dir, "node.md")
            md_lines = [
                f"# {node.id}: {node.claim[:80]}",
                "",
                f"- **status**: {node.status}",
                f"- **level**: {node.level}",
                f"- **source**: {node.source}",
                f"- **edge_type**: {node.edge_type}",
                f"- **rework_count**: {node.rework_count}",
                f"- **parent_ids**: {', '.join(node.parent_ids) if node.parent_ids else '(root)'}",
                "",
                "## Claim",
                "",
                node.claim,
                "",
            ]
            if node.corrected_claim:
                md_lines += ["## Corrected Claim", "", node.corrected_claim, ""]
            if node.evidence:
                md_lines += ["## Evidence", "", node.evidence, ""]
            if node.search_query:
                md_lines += ["## Search Query", "", node.search_query, ""]
            if node.retrieval_sources:
                md_lines += ["## Retrieval Sources", ""]
                for src in node.retrieval_sources:
                    md_lines.append(f"- {src}")
                md_lines.append("")

            with open(node_md_path, "w") as f:
                f.write("\n".join(md_lines))
                f.flush()
                os.fsync(f.fileno())

            # 递归写子节点
            for child_id in children.get(node_id, []):
                write_node_tree(child_id, node_dir)

        # 从根节点开始写
        for root_id in roots:
            write_node_tree(root_id, base)

    # 2026-12-19 D 指令"流式记录，checkpoint 多做点"：轮内流式快照。
    # 轮末 _save_checkpoint 之外，每 SM_MID_CKPT_EVERY(默认 100) 个新节点写一份
    # 扁平快照 sm-{qid}-r{rnd}.mid.json 到 ckpt 目录根。崩溃时 resume 优先读它
    # （mtime 新于轮末 ckpt 即用），最坏损失从"一整轮(~5h)"降到 ~100 节点。
    # 轮末正常落盘后轮 ckpt 更新 → resume 自动忽略 mid（mtime 旧），无需清理。
    def _save_mid_checkpoint(self, rnd: int):
        import os, time
        ckpt_dir = os.environ.get("SM_CKPT_DIR", "checkpoints")
        mid_path = os.path.join(ckpt_dir, f"sm-{self.qid}-r{rnd}.mid.json")
        # meta 字段与轮末 ckpt 对齐（resume 时 mid 可完整替代轮末 ckpt）
        payload = {
            "mid": True,
            "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "qid": self.qid,
            "question": self.question,
            "round": rnd,
            "state": self.state.value,
            "dropped_redundant": self.dropped_redundant,
            "leak_hits_total": self.leak_hits_total,
            "network_degraded": self.network_degraded,
            "objective": self.objective,
            "objective_mode": self.objective_mode,
            "challenge_log": self.challenge_log,
            "rework_events": self.rework_events,
            "contradiction_events": self.contradiction_events,
            "n_nodes": len(self.nodes),
            "nodes": [vars(n) for n in self.nodes],
        }
        tmp = mid_path + ".tmp"
        os.makedirs(ckpt_dir, exist_ok=True)
        with open(tmp, "w") as f:
            json.dump(payload, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, mid_path)
        print(f"  [SM] mid-ckpt r{rnd}: {len(self.nodes)} nodes → {mid_path}", flush=True)

    def _load_checkpoint(self, path: str):
        """从树形目录结构加载 checkpoint。兼容旧单文件 JSON 和旧 nodes/ 格式。

        path 可以是：
        - 树形目录（新格式）：checkpoints/sm-soc-r3/（含 1/, 1.1/, 1.1.3/ 等子目录）
        - 旧 nodes/ 目录：checkpoints/sm-soc-r3/（含 nodes/ 子目录）
        - 单文件（旧格式）：checkpoints/sm-soc-r3.json
        返回 (meta_dict, nodes_list)
        """
        import os
        if os.path.isdir(path):
            meta = json.load(open(os.path.join(path, "meta.json")))

            # 检查是树形目录还是旧 nodes/ 格式
            nodes_subdir = os.path.join(path, "nodes")
            if os.path.isdir(nodes_subdir):
                # 旧 nodes/ 格式
                nodes = []
                for fn in sorted(os.listdir(nodes_subdir)):
                    if fn.endswith(".json") and not fn.endswith(".tmp"):
                        nodes.append(json.load(open(os.path.join(nodes_subdir, fn))))
                return meta, nodes
            else:
                # 新树形目录格式：递归读（目录名是 1, 1.1, 1.1.3 等）
                nodes = []
                def read_node_tree(current_dir):
                    for fn in sorted(os.listdir(current_dir)):
                        fn_path = os.path.join(current_dir, fn)
                        if os.path.isdir(fn_path) and fn[0].isdigit():
                            node_json = os.path.join(fn_path, "node.json")
                            if os.path.exists(node_json):
                                nodes.append(json.load(open(node_json)))
                            # 递归读子节点
                            read_node_tree(fn_path)
                read_node_tree(path)
                return meta, nodes
        else:
            # 旧格式：单文件
            # 2026-11-19 诊断员修复：路径不存在时显式报错（原 json.load 直接抛
            # FileNotFoundError，调用方拿不到"哪个文件丢了"的上下文；r04/r05 事故
            # 里 driver 传相对路径被 chdir 后双重前缀，3 次 resume 全浪费）。
            if not os.path.exists(path):
                raise FileNotFoundError(
                    f"checkpoint 不存在: {path}（cwd={os.getcwd()}）——"
                    f"检查 driver 是否传了相对路径（SM 入口 os.chdir 到 stage-ablation/）"
                )
            d = json.load(open(path))
            return d, d.get("nodes", [])

    def _probe_network(self):
        """E8.2: 出口健康探针。
        本机网络是"代理模式"（ClashX 7890），Python 直连被拒是常态——
        先试直连，失败再经系统代理（scutil 读出的 HTTPProxy）试一次；
        两次都失败才判 degraded。探的是 Python 侧通道（wiki/arXiv API）；
        ego-browser 通道的失败由 research_hook 内部降级兜底。"""
        import urllib.request, subprocess, re
        url = "https://en.wikipedia.org"
        hdr = {"User-Agent": "pfb-sm-probe/1.0"}
        try:
            req = urllib.request.Request(url, method="HEAD", headers=hdr)
            urllib.request.urlopen(req, timeout=8)
            self.network_degraded = False
            return
        except Exception:
            pass
        try:
            out = subprocess.run(["scutil", "--proxy"],
                                  capture_output=True, text=True, timeout=5).stdout
            host = re.search(r"HTTPProxy\s*:\s*(\S+)", out)
            port = re.search(r"HTTPPort\s*:\s*(\d+)", out)
            if host and port:
                proxy = f"http://{host.group(1)}:{port.group(1)}"
                opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({"https": proxy, "http": proxy}))
                req = urllib.request.Request(url, method="HEAD", headers=hdr)
                opener.open(req, timeout=8)
                self.network_degraded = False
                return
        except Exception:
            pass
        # E8.2b: Python 通道降级 ≠ ego-browser 通道死了（后者走 ego lite 自己的网络栈）。
        # 快速探一次 ego-browser；能活就继续用，不能才整体降级。
        try:
            from research_hook import _run_ego_browser
            r = _run_ego_browser(
                '(async () => { const t = await taskSpace("sm-probe"); '
                'const p = t.page("x"); '
                'console.log(JSON.stringify({alive: !!p})); })();', timeout=20)
            if "alive" in (r or ""):
                self.network_degraded = False
                print("  [SM] python channel degraded but ego-browser alive — continuing", flush=True)
                return
        except Exception as e:
            print(f"  [SM] ego-browser probe failed: {e}", flush=True)
        self.network_degraded = True
        print("  [SM] network probe FAILED (all channels) — retrieval degraded", flush=True)

    def _incomplete_leaves(self) -> list:
        """定义闸门机械判据 (2026-12-13, D: 停止=定义分解是否完全):
        定量 claim 的叶子, 无公式形式 且 无 evidence → 分解未完成 (stub/悬空)。
        有 evidence 的查表叶子 (硬件规格/实测) 允许终止。纯正则, 0 LLM。
        r15 校准: 15 个定量无公式叶子 = 8 查表(有evidence, 合法) + 7 g-mech 模板 stub(无evidence, 真缺口)。
        """
        from s5_core import (T26_NUMBER_RE, T26_FORMULA_MARKER_RE,
                             EXCLUSION_DECL_RE, EXCEPTION_BOUND_RE)
        child_parents = {p for n in self.nodes for p in (n.parent_ids or [])}
        out = []
        for n in self.nodes:
            if n.source == "synthesis":
                continue
            if n.id in child_parents:
                continue
            if not T26_NUMBER_RE.search(n.claim):
                continue
            if T26_FORMULA_MARKER_RE.search(n.claim) or (
                    getattr(n, "formula", "") and T26_FORMULA_MARKER_RE.search(n.formula)):
                # 例外条款 (2026-12-13): 叶子自标排除 (未计入/未含/...) 但无
                # 数值界 → 没收账 = 分解未完成。收账后 (建子节点变非叶子, 或
                # claim 带 "<5%" 类界) 自动脱离。纯正则, 0 LLM。
                # 声明查 claim+formula (不查 reasoning: 定性分析/引用他节点
                # "未考虑X" 不是本节点漏项, r16 N288 边界案例), 数值界只查
                # 声明 ±40 字邻域 (远处的无关百分比不算收账)。
                # 标定勘误 (2026-12-13 二次标定, r16 400 节点全树):
                # 初版声明表含"忽略"→ r16 命中 12 中 11 误伤 ("不可忽略"=
                # 很重要被当排除; "可忽略不计"是定性重述) → "忽略"出局;
                # 界表补 "<N" ("<0.5ms" 已是收账)。修正后 r15/r16 命中 0-1
                # (r16 N288: 引用他节点"未考虑效率因子"的边界案例)。
                # 另: 首轮报的"N266 命中"经复核不存在 (N266 无任何排除
                # 声明), 该标定作废。
                _stmt = ((n.claim or "") + " " + (getattr(n, "formula", "") or "")
                         + " " + (getattr(n, "reasoning", "") or ""))
                for _m in EXCLUSION_DECL_RE.finditer(_stmt):
                    _lo = max(0, _m.start() - 40)
                    _hi = min(len(_stmt), _m.end() + 40)
                    if not EXCEPTION_BOUND_RE.search(_stmt[_lo:_hi]):
                        out.append(n)
                        break
                continue
            if (getattr(n, "evidence", "") or "").strip():
                continue
            out.append(n)
        return out

    def _final_verify_drain(self, batch_size: int = 40, max_batches: int = 3):
        """终态验证 drain (W0, 2026-12-13, D: 连跑分解好的规划也没做到):
        主循环 STOP 后, 历史 pending 积压 (r13/r15/r16 实测 74-86 个) 从未被
        验证 — _verify_batch 每轮只吃当轮新节点, 无回收通道。此处把 pending
        过一遍 verify 拿终态判定。有界: 单批 batch_size, 最多 max_batches 批,
        某批零进展即停。不触发 rework 级联 (只判不改), 不消耗主循环预算。
        """
        total = 0
        for bi in range(max_batches):
            pend = [n for n in self.nodes if n.status == "pending"]
            if not pend:
                break
            batch = pend[:batch_size]
            before = {n.id: n.status for n in batch}
            self._verify_batch(batch)
            progressed = sum(1 for n in batch if before[n.id] != n.status)
            total += progressed
            print(f"  [SM] final-verify-drain 批{bi+1}: {len(batch)} 个 pending → "
                  f"{progressed} 个获终态判定 (累计 {total})", flush=True)
            if progressed == 0:
                print("  [SM] final-verify-drain: 零进展 → 停 (剩余 pending 维持原状)",
                      flush=True)
                break
        rem = sum(1 for n in self.nodes if n.status == "pending")
        print(f"  [SM] final-verify-drain 完成: 剩 {rem} 个 pending", flush=True)

    def _stale_value_nodes(self) -> list:
        """值传播一致性判据 (2026-12-13, 咨询级 — 未校准不硬拦, K3 教训):
        树内值被求和修订 (A+B=T) 后, 旧值 A 仍在下游被消费 / 声明节点结论
        未更新 → 列出 stale 节点。纯正则 + SI 前缀归一, 0 LLM。
        r16 标定: N331 (stale_consumer) + N180 (self_stale), 误伤 0, 负对照 2/2。
        只进日志不进 frontier, 不改停止判定 (治好=rework 触发, 待校准后另开)。
        """
        try:
            from value_prop_stale_scan import scan_tree
        except ImportError:
            import os
            import sys
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from value_prop_stale_scan import scan_tree
        tree = {"nodes": [vars(n) for n in self.nodes]}
        res = scan_tree(tree)
        out = []
        seen = set()
        for h in res["hits"]:
            nid = h["node_id"]
            if nid in seen:
                continue
            seen.add(nid)
            for n in self.nodes:
                if n.id == nid:
                    out.append(n)
                    break
        return out

    def run(self, skip_l1: bool = False, verify_only: bool = False) -> SMResult:
        """主循环。skip_l1=True 用于 --resume：L1 已在 checkpoint 里，不重拆。"""
        self._probe_network()
        self.state = State.DECOMPOSE
        self._decompose_l1(skip_if_seeded=skip_l1)
        # ── g-layer L1 门禁 (2026-12-13 D 指令, cfg.use_layer_gate, 默认关) ──
        # 顶层骨架正交+完备(含例外) 检查; 失败带矫正反馈重拆 (最多 2 次)。
        # 只对本次新拆的 L1 动作 (_l1_fresh_this_run), resume 不清旧树。
        self._gate_l1_layer()
        # ── 因子完备性门禁 (2026-12-14 lead, cfg.use_factor_gate, 默认关) ──
        # 对照模型自声明 objective 因子检查 L1 覆盖 + 比值型目标分母一等公民化。
        self._gate_factor_completeness()
        # 定义闸门: 修复额度 (max_nodes 放宽 25%, 只给不完备叶子定向补全)
        self._repair_budget = int(self.cfg.max_nodes * 1.25)
        self._repair_streak = 0
        self._prev_incomplete = None
        self._frontier_forced = False
        self._budget_override = self.cfg.max_nodes
        self._stopped_incomplete = False
        # g-layer (2026-12-13): 层门禁回退的父节点强制下轮重拆队列。
        # 门禁在候选进树前回退某父的子节点 → 该父必须下轮重新分解 (带矫正反馈),
        # 否则回退白费 (子没了, 下轮 frontier 还会重拆但无反馈定向)。
        self._layer_gate_forced: list = []
        self._layer_gate_forced_ids: set = set()

        if verify_only:
            # --verify-only: 树结构已完整，跳过 decompose 直接核验所有 pending + degraded 节点
            n_pending = sum(1 for n in self.nodes if n.status == 'pending')
            n_degraded = sum(1 for n in self.nodes if n.status == 'degraded')
            print(f"  [SM] verify-only mode: {n_pending} pending + {n_degraded} degraded nodes to verify", flush=True)
            self.state = State.VERIFY
            to_verify = [n for n in self.nodes if n.status in ('pending', 'degraded')]
            # 重置 degraded 节点为 pending，让 _verify_batch 重新核验
            for n in to_verify:
                if n.status == 'degraded':
                    n.status = 'pending'
            # 2026-11-16 落盘修复：verify-only 每批落盘一次，且文件名带批次号
            # （sm-{qid}-r{base}-{k}.json）。旧逻辑用 len(self.rounds_log) 当 rnd，
            # verify-only 下 rounds_log 永远为空 → 每批都覆写同一个 sm-{qid}-r0.json，
            # 而 resume 读的是 sm-{qid}-r1.json（启动时的 ckpt）→ 进度全丢，
            # 下次 resume 又从头验一遍（1h 白跑，见 runs-s5-sm-soc-verifyonly.log）。
            # 批次号从 ckpt round 递增，resume 时取 checkpoints/ 里最大的 r{base}-{k} 续跑。
            base_rnd = self.ckpt_round  # resume 时 = ckpt 的 round；无 resume = 0
            n_batches = (len(to_verify) + 2) // 3  # 每批 3 节点
            for i in range(0, len(to_verify), 3):
                batch = to_verify[i:i+3]
                self._verify_batch(batch)
                k = i // 3 + 1
                if k % 10 == 0:
                    self._scan_contradictions(rnd=base_rnd + k)  # D33: verify-only 也扫矛盾
                self._save_checkpoint(rnd=base_rnd + k)
                print(f"  [SM] verified {i+len(batch)}/{len(to_verify)} "
                      f"(batch {k}/{n_batches}) → ckpt r{base_rnd + k}", flush=True)
            self.state = State.STOP
            return SMResult(
                nodes=list(self.nodes), rounds_log=self.rounds_log,
                final_state="verified", leak_hits_total=self.leak_hits_total,
                rework_events=list(self.rework_events),
            )

        low_gain_streak = 0
        rnd = 0
        while self.state != State.STOP:
            rnd += 1
            frontier = []  # 定义闸门修复模式或正常路径都会赋值; 初始化防 pyright unbound
            if len(self.nodes) >= self.cfg.max_nodes:
                # 定义闸门 (2026-12-13): 预算命中 ≠ 分解完成。
                # 有不完备叶子 (定量无公式无evidence的叶子) → 定向修复模式:
                # 修复额度 (1.25x) + 只修这些叶子, 不探索新分支。
                _inc = self._incomplete_leaves()
                if _inc and len(self.nodes) < self._repair_budget:
                    self._repair_streak = 0
                    print(f"  [SM] max_nodes={self.cfg.max_nodes} hit, 但 {len(_inc)} 个叶子分解未完成 "
                          f"{[n.id for n in _inc][:12]} → 定向修复模式 (额度 {self._repair_budget})",
                          flush=True)
                    # 定向 frontier: 只放不完备叶子 (即使不在最大层也放)
                    _inc_ids = {n.id for n in _inc}
                    _lv = max(int(str(n.level).lstrip("L")) for n in self.nodes)
                    frontier = [n for n in self.nodes
                                if n.id in _inc_ids
                                or int(str(n.level).lstrip("L")) == _lv]
                    self._budget_override = self._repair_budget  # 本轮 budget-clamp 用修复额度
                    self._frontier_forced = True
                    # 继续走本轮 decompose (frontier 已定向)
                else:
                    # 防死循环: 连续 3 轮不完备数不降 → 真停, 标 incomplete
                    if self._prev_incomplete is not None and len(_inc) >= self._prev_incomplete:
                        self._repair_streak += 1
                    else:
                        self._repair_streak = 0
                    self._prev_incomplete = len(_inc)
                    if self._repair_streak >= 3 or not _inc:
                        print(f"  [SM] max_nodes={self.cfg.max_nodes} hit, "
                              f"未完备叶子 {len(_inc)} 个 (修复额度耗尽或不降) → STOP (incomplete)",
                              flush=True)
                        self.state = State.STOP
                        self._stopped_incomplete = True
                        break
                    # 额度耗尽但未完备数在降 → 放宽额度再修一轮
                    self._repair_budget = max(self._repair_budget, len(self.nodes) + 20)
                    print(f"  [SM] max_nodes hit, {len(_inc)} 个叶子未完备且在减少 → 额度放宽至 "
                          f"{self._repair_budget}", flush=True)
                    _lv = max(int(str(n.level).lstrip("L")) for n in self.nodes)
                    _inc_ids = {n.id for n in _inc}
                    frontier = [n for n in self.nodes
                                if n.id in _inc_ids
                                or int(str(n.level).lstrip("L")) == _lv]
                    self._budget_override = self._repair_budget
                    self._frontier_forced = True
            else:
                self._budget_override = self.cfg.max_nodes

            lv_max = max(int(str(n.level).lstrip("L")) for n in self.nodes)
            if lv_max >= self.cfg.max_depth:
                if getattr(self.cfg, "use_gain_depth_gate", False):
                    # TASK-SM-GOLD-FULL-DESIGN #1: 深度墙关闭。
                    # 不再 break；深层节点的去留由内生机制裁决：
                    # Q4 压缩判据（子集增益 < 0.3 丢弃）+ no_ness_streak（连续
                    # 低增益轮）+ saturation（无新节点）——增益低的自然退出，
                    # 增益高的继续深挖。
                    print(f"  [SM] gain-depth-gate: lv_max={lv_max} >= max_depth="
                          f"{self.cfg.max_depth}, 墙关闭, 由边际增益裁决", flush=True)
                else:
                    print(f"  [SM] max_depth={self.cfg.max_depth} hit", flush=True)
                    break

            # 正常路径 frontier (修复模式未强制时)
            if not self._frontier_forced:
                if (getattr(self.cfg, "use_balanced_frontier", False)
                        and getattr(self.cfg, "balanced_frontier_k", 0) > 0):
                    # TASK-SM-GOLD-FULL-DESIGN #3: 分支均衡选择替代"最大层全展开"。
                    # 候选不限于最大层（薄分支的开放叶子往往在浅层），
                    # 后续 T20 INST/工作点过滤照常生效。
                    frontier = balanced_frontier_select(
                        self.nodes, self.cfg.balanced_frontier_k,
                        getattr(self.cfg, "balanced_gap_weight", 0.5),
                        l1_quota=getattr(self.cfg, "l1_quota", 0))
                    print(f"  [SM] balanced-frontier r{rnd}: top-{len(frontier)} "
                          f"{[(n.id, n.level) for n in frontier][:12]}", flush=True)
                else:
                    frontier = [n for n in self.nodes
                                if int(str(n.level).lstrip("L")) == lv_max]
            self._frontier_forced = False

            # ── T20b 改动2-ii: 实例化层分离（"实例化是叶子不是分支"）──
            # INST 节点（SKU 名+规格值双命中）= 参数叶子：留在树里但不进 frontier，
            # 不再生子（每卡一个子树 = O(a*b) 乘积展开被压成叶子）。
            # 准入/约束子树豁免（edge_type 非 cartesian 或 claim 含准入词）→ 正常递归。
            # 默认关 = 不过滤，行为字节级不变。
            if getattr(self.cfg, "use_inst_layer_sep", False):
                # T20c 规则 E: use_workpoint_rule 开时豁免收窄（strict：只认 claim 词汇，
                # 删 edge_type!=cartesian 整支豁免——RC1 豁免洞）；否则沿用 T20b 原豁免。
                _exempt_fn = (strict_admission_exempt
                              if getattr(self.cfg, "use_workpoint_rule", False)
                              else is_admission_exempt)
                _inst_leaves = [n for n in frontier
                                if classify_inst_proc(n.claim) == "INST"
                                and not _exempt_fn(n.claim, n.edge_type)]
                if _inst_leaves:
                    _inst_ids = {n.id for n in _inst_leaves}
                    frontier = [n for n in frontier if n.id not in _inst_ids]
                    print(f"  [SM] inst-leaf-sep r{rnd}: {len(_inst_ids)} INST 节点作叶子不进 frontier "
                          f"{sorted(_inst_ids)}", flush=True)
            # ── T20c 规则 W+B: 工作点叶子化（"SKU 名 + 计算结果"混合节点是叶子不是分支）──
            # W: is_workpoint 三条件（单 SKU 族 + SKU 主语位 + 计算痕迹）；
            # B: 出生轮打标 nn.wpoint（本轮 extend 前打，存量节点现场重算 is_workpoint，
            #    确定性零成本，不依赖 ckpt 是否带新字段）→ 修 RC2 出生滞后。
            # 豁免用 T20c 收窄口径（RC1 豁免洞堵死后 W 命中不再有 quotient 豁免可钻）。
            # 默认关 = 不过滤，行为字节级不变。
            if getattr(self.cfg, "use_workpoint_rule", False):
                _wp_leaves = [n for n in frontier
                              if (getattr(n, "wpoint", False) or is_workpoint(n.claim))
                              and not strict_admission_exempt(n.claim, n.edge_type)]
                if _wp_leaves:
                    _wp_ids = {n.id for n in _wp_leaves}
                    frontier = [n for n in frontier if n.id not in _wp_ids]
                    print(f"  [T20c] wp-leaf r{rnd}: {len(_wp_ids)} 工作点节点作叶子不进 frontier "
                          f"{sorted(_wp_ids)}", flush=True)

            # ── gate(h): 叶子审计（2026-12-12, cfg.use_leaf_audit, 默认关 = 行为不变）──
            # 实现见 DecomposeMixin._gate_h_audit_batches（s5_mixins.py）。
            _audit_batches = self._gate_h_audit_batches(rnd, lv_max)

            # ── g-layer 强制重拆注入 (2026-12-13, cfg.use_layer_gate, 默认关) ──
            # 上轮层门禁回退的父节点: 独立成批 (同 gate(h) 审计批机制, 防混批
            # 层级错标) + 其矫正反馈已在 _pending_returns (下轮 decompose 消费)。
            # 只强制一次 (消费即清), 防与门禁互锁死循环 (门禁侧另有每父 2 次上限)。
            if getattr(self.cfg, "use_layer_gate", False) and self._layer_gate_forced:
                # node_map 非实例属性 → 直接按 id 从 self.nodes 找
                _fid_set = set(self._layer_gate_forced)
                _forced_nodes = [n for n in self.nodes if n.id in _fid_set]
                # gain-depth-gate 开时不按 max_depth 过滤（墙已关闭，深层父也可重拆）
                if not getattr(self.cfg, "use_gain_depth_gate", False):
                    _forced_nodes = [n for n in _forced_nodes
                                     if int(str(n.level).lstrip("L")) < self.cfg.max_depth]
                if _forced_nodes:
                    _audit_batches.extend([_forced_nodes[i:i+3]
                                           for i in range(0, len(_forced_nodes), 3)])
                    print(f"  [layer-gate] r{rnd}: 强制重拆 {len(_forced_nodes)} 个上轮回退父 "
                          f"{sorted(_fid_set)}", flush=True)
                # 本轮强制父 id 保留到建批时: 强制父仍在最大层, 会从普通 frontier
                # 再进一次批 → 同一父一轮拆两次。建批时剔除, 防重复分解。
                self._layer_gate_forced_ids = {n.id for n in _forced_nodes}
                self._layer_gate_forced = []

            # ── DECOMPOSE ──
            self.state = State.DECOMPOSE
            new_nodes = []

            # ── 三边分类：对 frontier 中 edge_type 未定的节点做 LLM 判定 ──
            # cartesian → 正常展开; quotient → frontier 采样（限 2-4 子）;
            # stochastic → 记录共享源（限 1 源 + N 投影）
            for p in frontier:
                if p.edge_type == "cartesian" and int(str(p.level).lstrip("L")) >= 2:
                    # L2+ 的 cartesian 节点在首次进入 frontier 时做一次边复核
                    # （L1 是模型自估的骨架，默认 cartesian 可信）
                    pass  # 复核留到下一版；当前先信任继承值
            # 对 L1 节点（首次拆出的顶层维度）做边分类——这是 v17 爆炸的入口
            # T20b 改动3: contrib_all_depth=True 时 contribution 闸门从 L1-only 扩到全 frontier
            # （辅助闸，复用 E2 不确定度感知判据 mean+λ·std<θ；默认关 = 仅 L1，行为不变）。
            if getattr(self.cfg, "contrib_all_depth", False):
                l1_frontier = list(frontier)
            else:
                l1_frontier = [p for p in frontier if str(p.level) == "L1"]
            low_contrib_nodes = []  # idea #45: 贡献低于阈值的节点不展开
            if self.cfg.use_mechanical_filters:
              use_var = self.cfg.contrib_samples > 1  # E2: 多采样启用方差感知
              for p in l1_frontier:
                if use_var:
                    et, reason, contrib_mean, contrib_std, high_var = classify_edge_var(p.claim, [], self.cfg)
                    # E2 剪枝判据：mean + λ·std < θ → 即使最乐观估计也不够 → 才剪
                    # （方差大 = LLM 不确定 = 保守保留，防误剪）
                    optimistic = contrib_mean + self.cfg.lambda_uncertainty * contrib_std
                    prune_signal = optimistic
                    contrib_display = f"{contrib_mean:.2f}±{contrib_std:.2f}"
                else:
                    et, reason, contrib, high_var = classify_edge(p.claim, [], self.cfg)
                    optimistic = contrib
                    prune_signal = contrib
                    contrib_display = f"{contrib:.2f}"
                if et != "cartesian":
                    print(f"  [SM] edge-classify {p.id}: {et} ({reason[:50]})", flush=True)
                    p.edge_type = et
                # idea #45 + E2: 贡献阈值过滤（极小概率极大不稳定期望豁免；E2 用不确定度感知判据）
                if prune_signal < self.cfg.contribution_threshold and not high_var:
                    print(f"  [SM] contribution-filter {p.id}: {contrib_display} < {self.cfg.contribution_threshold} — skip expansion", flush=True)
                    p.status = "degraded"  # 标记为不再展开
                    low_contrib_nodes.append(p)
            # 从 frontier 中移除低贡献节点
            if low_contrib_nodes:
                low_ids = {p.id for p in low_contrib_nodes}
                frontier = [p for p in frontier if p.id not in low_ids]

            # gate(h): batch 序列 = 主 frontier 批 + 审计批（审计批按层级单独成批，
            # 防止 _decompose_layer 用 batch 内 max level 把浅层叶子的孩子错标成深层）。
            # 两套批共用同一套后处理（edge 复核/fanout cap/wp-merge/Q2），行为一致。
            # g-layer: 本轮强制重拆父已从 frontier 剔除（它们独立成批在 _audit_batches,
            # 带矫正反馈定向重拆）, 防同一父一轮进两个批拆两次。
            if getattr(self.cfg, "use_layer_gate", False) and self._layer_gate_forced_ids:
                _fids = self._layer_gate_forced_ids
                frontier = [p for p in frontier if p.id not in _fids]
            _all_batches = [frontier[i:i+3] for i in range(0, len(frontier), 3)]
            _all_batches.extend(_audit_batches)
            for batch in _all_batches:
                try:
                    kids = self._decompose_layer(batch)
                    # ── 三边复核：子节点出来后，用实际 children 确认父节点的 edge_type ──
                    for p in batch:
                        p_children = [c.claim for c in kids if p.id in (c.parent_ids or [])]
                        if p_children and len(p_children) >= 2:
                            et, reason, contrib, high_var = classify_edge(p.claim, p_children, self.cfg)
                            if et != p.edge_type:
                                print(f"  [SM] edge-reclassify {p.id}: {p.edge_type}→{et} ({reason[:50]})", flush=True)
                                p.edge_type = et
                                for c in kids:
                                    if p.id in (c.parent_ids or []):
                                        c.edge_type = et
                    # 单父节点扇出上限：超过的按 n-gram 与已有 claim 距离排序保留最近的，
                    # 防止 LLM 把一层铺成 20+ 个近义变体（r2 ckpt 实测 L1 各 18 子、L2 最高 21 子）。
                    # 三边分类 (idea #43): quotient/stochastic 用更紧的 cap——
                    #   cartesian: max_kids_per_parent (默认 8)
                    #   quotient:  min(4, cap) — frontier 采样只需 2-4 个代表工作点
                    #   stochastic: min(5, cap) — 1 个共享源 + ≤4 个下游投影
                    if self.cfg.use_mechanical_filters:
                      base_cap = self.cfg.max_kids_per_parent
                      for p in batch:
                          if p.edge_type == "quotient":
                              cap = min(4, base_cap)
                          elif p.edge_type == "stochastic":
                              cap = min(5, base_cap)
                          else:
                              cap = base_cap
                          pk = [k for k in kids if p.id in (k.parent_ids or [])]
                          if len(pk) > cap:
                              base = [n.claim for n in self.nodes] + [p.claim]
                              def dist(k):
                                  return min((_ngram_overlap(k.claim, c) for c in base), default=0.0)
                              pk.sort(key=dist, reverse=True)
                              dropped = pk[cap:]
                              kids = [k for k in kids if k not in dropped]
                              print(f"  [SM] fanout cap {cap}: parent {p.id} kept {cap}/{len(pk)+len(dropped)}, dropped {len(dropped)}", flush=True)
                    new_nodes.extend(kids)
                    # ── T20c 规则 M: per-SKU 兄弟归并（fanout cap 后、Q2 前）──
                    # 同父下 ≥2 个 W 工作点兄弟 + 同参数轴（量化档位分组 + 骨架 Jaccard ≥ 阈值）
                    # → 归并成一个"工作点表"叶子节点（每卡一行），原兄弟移除。
                    # 归并在 Q2 之前 = 减少兄弟对，Q2 少做无用功；在 necessary-judge 之前 =
                    # 表节点只判一次。默认关（或 use_workpoint_rule 关时无 W 判定）= 不触发。
                    if (getattr(self.cfg, "merge_workpoint_siblings", False)
                            and getattr(self.cfg, "use_workpoint_rule", False)):
                        _groups = find_wp_merge_groups(kids, self.cfg.wp_merge_jac_threshold)
                        if _groups:
                            _drop_ids = set()
                            for _grp, _mj in _groups:
                                _tab = make_wp_table_record(self, _grp, _mj)
                                new_nodes.append(_tab)
                                _drop_ids.update(s.id for s in _grp)
                            new_nodes = [nn for nn in new_nodes if nn.id not in _drop_ids]
                            print(f"  [T20c] wp-merge r{rnd}: {len(_groups)} 组归并完成 "
                                  f"(removed {len(_drop_ids)} 兄弟, +{len(_groups)} 表节点)", flush=True)
                except LeakError as e:
                    # AC2 零容忍：任何产出回显题目 = 验收 fail，整轮中止。
                    # 不跳过继续跑——那只是把失败推迟到 bench 阶段才暴露。
                    print(f"  [SM] LEAK in decompose r{rnd}: {e} — ABORT (AC2 zero-tolerance)", flush=True)
                    raise

            # ── 2026-12-11: 跨阶段回退信号 consume-once ──
            # 本轮 decompose 已把 _pending_returns 喂进各 batch 的 prompt，消费完即清，
            # 防同一信号在后续轮次重复注入变陈旧指令（与 contradiction 每轮重算同精神）。
            if getattr(self, "_pending_returns", None):
                self._pending_returns = []

            # ── Q2: 正交性判据（2026-11-18）──
            # 同一父节点下的子节点两两 n-gram 重叠 > 0.5 的对，调 LLM 判"B 能否从 A 推出"。
            # 能推出 → 丢弃 B（redundant）。防 Goodhart：拆出来的如果是同义变体，S_α 不涨。
            n_orthogonal_dropped = 0
            if self.cfg.use_mechanical_filters and new_nodes:
                # 按 parent 分组
                by_parent: dict[str, list[NodeRecord]] = {}
                for nn in new_nodes:
                    for pid in (nn.parent_ids or []):
                        by_parent.setdefault(pid, []).append(nn)
                ortho_drop_ids: set[str] = set()
                for pid, siblings in by_parent.items():
                    if len(siblings) < 2:
                        continue
                    # 找重叠对
                    pairs = []
                    for i in range(len(siblings)):
                        for j in range(i + 1, len(siblings)):
                            ov = _ngram_overlap(siblings[i].claim, siblings[j].claim)
                            if ov > 0.5:
                                pairs.append((i, j, ov))
                    if not pairs:
                        continue
                    # 批量 LLM 判推
                    pair_block = "\n".join(
                        f"[{k}] A={siblings[pi].claim[:100]} B={siblings[pj].claim[:100]}"
                        for k, (pi, pj, _ov) in enumerate(pairs))
                    ortho_prompt = prompts.ortho_pair_prompt(pair_block, len(pairs))
                    try:
                        mtok = min(200 * len(pairs) + 200, 4096)
                        out, _ = call_llm(ortho_prompt, max_tokens=mtok, temperature=0.0, retries=2)
                        for k, (pi, pj, _ov) in enumerate(pairs):
                            # 解析每行
                            line_pat = rf'"pair"\s*:\s*{k}\s*,\s*"redundant"\s*:\s*(true|false)'
                            m = re.search(line_pat, out or "")
                            if m and m.group(1) == "true":
                                # B 冗余 → 丢弃 B（j 侧）
                                ortho_drop_ids.add(siblings[pj].id)
                                n_orthogonal_dropped += 1
                    except Exception as e:
                        print(f"  [SM] Q2 orthogonality LLM error: {e}", flush=True)
                if ortho_drop_ids:
                    new_nodes = [nn for nn in new_nodes if nn.id not in ortho_drop_ids]
                    print(f"  [SM] Q2 orthogonality: dropped {n_orthogonal_dropped} redundant nodes", flush=True)

            # ── Q4: 可压缩复杂度判据（2026-11-18）──
            # 对每个父节点，算 marginal_gain(子节点 claims, [父节点 claim])。
            # gain < 0.3 → 子节点集合相对父节点几乎没有新信息 → 膨胀，丢弃所有子节点。
            n_compression_dropped = 0
            if self.cfg.use_mechanical_filters and new_nodes:
                by_parent2: dict[str, list[NodeRecord]] = {}
                for nn in new_nodes:
                    for pid in (nn.parent_ids or []):
                        by_parent2.setdefault(pid, []).append(nn)
                comp_drop_ids: set[str] = set()
                for pid, siblings in by_parent2.items():
                    if not siblings:
                        continue
                    parent_claim = next((n.claim for n in self.nodes if n.id == pid), "")
                    if not parent_claim:
                        continue
                    gain = marginal_gain([s.claim for s in siblings], [parent_claim])
                    if gain < 0.3:
                        for s in siblings:
                            # TASK-SM-LEVERAGE: 公式含阈值/量化/条件结构的节点
                            # 是杠杆层 (决策可达域内有悬崖), 局部增益低 ≠ 不敏感,
                            # 豁免 Q4 压缩丢弃。
                            if (getattr(self.cfg, "use_leverage_protection", False)
                                    and formula_has_threshold_structure(s.formula)):
                                continue
                            comp_drop_ids.add(s.id)
                        n_compression_dropped += len(comp_drop_ids & {s.id for s in siblings})
                        print(f"  [SM] Q4 compression: parent {pid} gain={gain:.3f} < 0.3 — dropped {len(comp_drop_ids & {s.id for s in siblings})} kids (inflation)", flush=True)
                if comp_drop_ids:
                    new_nodes = [nn for nn in new_nodes if nn.id not in comp_drop_ids]

            # gap_check 补充（需要 id 字段）
            # 2026-12-13 修 (D 裁决, 严格单父树): 补充节点必须指定单一父 (parent_id,
            # 校验 ∈ 本轮父节点+新节点 id 集合; "ROOT" = 缺全新顶层维度, 建 L1 根)。
            # 非法 parent_id → 丢弃该节点 (宁可丢一个错位的, 不破坏树不变量)。
            # 无"全局前提/跨父共享"概念: 同一事实被多个父需要时各自独立成节点
            # (独立 copy), 不引入共享节点或链接。
            # 旧版挂本轮全部父 (广播) → 同一事实出现在多父下 → 破坏递归可达 + 污染
            # 逐父检查 (r5/r6 实证: L2 大半是 gap 广播节点)。
            # 2026-12-25: gap_check 是 prompt gate 之外的自动完备补充（LLM 补漏），
            # 归入防御层总开关——"只有 prompt gate" 臂里完备性由 gate 的想例外承担。
            if self.cfg.use_mechanical_filters and new_nodes:
                _par_nodes = [p for b in _all_batches for p in b]
                added_extra, _miss, _rawb = gap_check(
                    self.question,
                    [{"id": n.id, "claim": n.claim, "level": n.level} for n in _par_nodes]
                    + [{"id": n.id, "claim": n.claim, "level": n.level} for n in new_nodes])
                _allowed = {n.id for n in _par_nodes} | {n.id for n in new_nodes}
                _id2lvl = {n.id: n.level for n in _par_nodes}
                for ae in added_extra[:5]:
                    _pid = ae.get("parent_id") if isinstance(ae, dict) else None
                    _claim = ae.get("claim", "") if isinstance(ae, dict) else str(ae)
                    if _pid == "ROOT":
                        # 缺全新顶层维度 → 建 L1 根 (与 _decompose_l1 同构: 无父)
                        self._nid += 1
                        new_nodes.append(NodeRecord(
                            id=f"N{self._nid}",
                            claim=_claim,
                            level="L1", source="search",
                            parent_ids=[]))
                        print(f"  [SM] gap ROOT node +N{self._nid}: {_claim[:60]}", flush=True)
                        continue
                    if _pid not in _allowed:
                        print(f"  [SM] gap node dropped: invalid parent_id={_pid!r} "
                              f"({_claim[:60]})", flush=True)
                        continue
                    self._nid += 1
                    try:
                        _child_lvl = f"L{int(str(_id2lvl.get(_pid, 'L1')).lstrip('L')) + 1}"
                    except ValueError:
                        _child_lvl = f"L{lv_max + 1}"
                    new_nodes.append(NodeRecord(
                        id=f"N{self._nid}",
                        claim=_claim,
                        level=_child_lvl, source="search",
                        parent_ids=[_pid]))

            # 去重（n-gram 相似度 > 0.7 = 重复）
            # existing_claims 无条件定义：下游 J_decomp 边际增益计算（记录用）也要用
            existing_claims = [n.claim for n in self.nodes]
            if self.cfg.use_mechanical_filters:
                deduped = []
                for nn in new_nodes:
                    is_dup = any(
                        _ngram_overlap(nn.claim, ec) > 0.7
                        for ec in existing_claims[-80:]
                    )
                    if not is_dup:
                        deduped.append(nn)
            else:
                deduped = list(new_nodes)

            # ── J_precision: necessary 过滤（T-PR-15 修法核心，批量版）──
            # 每个候选节点必须通过"引入新变量/新约束/新可检索事实"裁决才进树。
            # 这是 recall 型 S_α 的 precision 项：不通过 = 同义变体，直接丢弃。
            # 2026-12-25: 防御层总开关关时直通（deduped 保持原样）。
            if self.cfg.use_mechanical_filters:
              id2claim = {n.id: n.claim for n in self.nodes}  # parent_ids 是 "N5" 形式，直接查表
              cand_list = []
              for nn in deduped:
                  par_claims = [id2claim[pid] for pid in nn.parent_ids if pid in id2claim]
                  cand_list.append((nn.claim, par_claims))
              verdicts = judge_necessary_batch(cand_list, self.confirmed, self.cfg)
              necessary_nodes = []
              for nn, v in zip(deduped, verdicts):
                  if isinstance(v, bool) and v:
                      necessary_nodes.append(nn)
                  else:
                      self.dropped_redundant += 1
              deduped = necessary_nodes

            # ── 硬预算钳制 (2026-11-23): max_nodes 逐轮强制 ──
            # 原 max_nodes 只在 route_after_checkpoint (轮后) 检查, 单轮 decompose 能
            # 一次性 extend 一批节点 → realized 节点数跨档重叠, 预算轴不干净 (K7 15-run
            # 的 50/100/150/300/719 档 realized 数互相渗透)。这里在 extend 前截断本轮
            # 新增, 保证 len(nodes) 永不超 max_nodes。remaining<=0 → 本轮不加节点。
            _remaining = self._budget_override - len(self.nodes)
            if len(deduped) > _remaining:
                if _remaining > 0:
                    print(f"  [SM] budget-clamp: 保留 {_remaining}/{len(deduped)} 个节点 (预算顶={self._budget_override})", flush=True)
                    deduped = deduped[:_remaining]
                else:
                    print(f"  [SM] budget-hit: 预算顶={self._budget_override} 已达 — 本轮不加节点", flush=True)
                    deduped = []
            # ── T20c 规则 B: 出生轮打标（extend 前）──
            # 本轮存活候选逐个打 wpoint = is_workpoint(claim)（表节点已在 M 里打 True，
            # 不覆盖）。下一轮 frontier 计算时排除 wpoint 非豁免节点（修 RC2 出生滞后）；
            # 存量节点在 frontier 处现场重算 is_workpoint，不依赖 ckpt 是否带新字段。
            # ── T20c 规则 F（可选加固）: 公式父降级——父的全部子都是工作点叶子 且
            # 父自身嵌入单 SKU 计算值（W 条件 1+3 满足、仅 2 不满足）→ 父也叶子化。
            # 默认关 = 不触发。
            if getattr(self.cfg, "use_workpoint_rule", False):
                for nn in deduped:
                    if not getattr(nn, "wpoint", False):
                        nn.wpoint = is_workpoint(nn.claim)
                if getattr(self.cfg, "demote_formula_parents", False):
                    _kid_by_parent: dict[str, list] = {}
                    for nn in deduped:
                        for pid in (nn.parent_ids or []):
                            _kid_by_parent.setdefault(pid, []).append(nn)
                    for pid, klist in _kid_by_parent.items():
                        if len(klist) < 1 or not all(getattr(k, "wpoint", False) for k in klist):
                            continue
                        pnode = next((n for n in self.nodes if n.id == pid), None)
                        if pnode is None or getattr(pnode, "wpoint", False):
                            continue
                        if len(sku_family_set(pnode.claim)) == 1 and T20C_CALC_TRACE_RE.search(pnode.claim):
                            pnode.wpoint = True
                            print(f"  [T20c] wp-demote-parent r{rnd}: {pid} 全部子为工作点叶子 "
                                  f"+ 父嵌入单 SKU 计算值 → 父叶子化", flush=True)
            # ── g-layer L2+ 门禁 (2026-12-13 D 指令, cfg.use_layer_gate, 默认关) ──
            # 候选池进树前逐父检查正交+完备(含例外); 失败的父: 子从候选移除 +
            # 矫正反馈喂 _pending_returns (下轮消费) + 父进强制重拆队列 (下轮
            # 独立成批重拆)。回退发生在进树前 → 零悬空引用。
            if getattr(self.cfg, "use_layer_gate", False) and deduped:
                # 父列表 = frontier + 本轮强制重拆父 (强制父已从 frontier 剔除防
                # 重复分解, 但它们的候选子仍须过门禁, 否则强制批漏检)。
                _lg_parents = frontier
                if self._layer_gate_forced_ids:
                    _lg_parents = frontier + [n for n in self.nodes
                                              if n.id in self._layer_gate_forced_ids]
                _lg_reverted = self._maybe_gate_layer(deduped, _lg_parents)
                if _lg_reverted:
                    self._layer_gate_forced.extend(sorted(_lg_reverted))

            self.nodes.extend(deduped)

            # ── 2026-12-19 D 指令"流式记录，checkpoint 多做点"：轮内流式快照 ──
            # 每跨过 SM_MID_CKPT_EVERY(默认100) 个节点边界写一份扁平 mid ckpt。
            # 崩溃时 resume 优先读 mid（mtime 新于轮末 ckpt），最坏损失 ~100 节点。
            import os as _os_mid
            try:
                _mid_every = int(_os_mid.environ.get("SM_MID_CKPT_EVERY", "100"))
            except ValueError:
                _mid_every = 100
            if _mid_every > 0 and deduped and \
                    (len(self.nodes) - len(deduped)) // _mid_every != len(self.nodes) // _mid_every:
                self._save_mid_checkpoint(rnd)
            # SIGUSR1 手动快照（2026-12-19 D 指令"不打断就存"）：
            # kill -USR1 <pid> 置位，这里消费 → 落一份 mid 快照，进程不停。
            if getattr(self, "_sigusr1_save", False):
                self._sigusr1_save = False
                self._save_mid_checkpoint(rnd)
                print("  [SM] SIGUSR1 manual snapshot done", flush=True)

            # ── J_decomp: 边际信息增益（记录用）──
            gain = marginal_gain(
                [n.claim for n in deduped],
                existing_claims,
            )
            self._gain_history.append(gain)

            # ── 停止判据：necessary 通过率 ──
            # 本轮新增冗余数 = dropped_redundant - 上轮累计值（dropped_redundant 是跨轮累计计数器）
            # E14b: 防御式 — dropped_redundant 可能是 []（旧 ckpt 残留），取 int 值再算
            _dr = self.dropped_redundant if isinstance(self.dropped_redundant, int) else 0
            n_new_dropped = _dr - (getattr(self, '_prev_dropped', 0) if isinstance(getattr(self, '_prev_dropped', 0), int) else 0)
            n_candidates = len(deduped) + n_new_dropped
            pass_rate = len(deduped) / max(n_candidates, 1)
            self._prev_dropped = _dr
            # ── T20b 改动2-iii: 停止判据换边际信息密度 ──
            # stop_by_density=True 时：本轮新增节点里 PROC（过程因子）占比 < density_stop_threshold
            # 且连续 stop_rounds 轮 → 停（内生刹车，不再只靠 max_depth 墙）。
            # 默认关 = 沿用 pass_rate<0.3 判据，行为字节级不变。
            if getattr(self.cfg, "stop_by_density", False):
                if deduped:
                    _proc_cnt = sum(1 for nn in deduped
                                    if classify_inst_proc(nn.claim) == "PROC")
                    proc_frac = _proc_cnt / len(deduped)
                    self._density_frac = proc_frac
                    if proc_frac < self.cfg.density_stop_threshold:
                        # 同 pass_rate 路径：gain 方差大 = 还在探索，不触发停止计数
                        _win = self._gain_history[-5:]
                        _gstd = (sum((g - sum(_win)/len(_win))**2 for g in _win)/len(_win)) ** 0.5 if len(_win) >= 2 else 0.0
                        if _gstd <= self.cfg.stop_std_max:
                            low_gain_streak += 1
                        else:
                            low_gain_streak = 0
                            print(f"    [SM] high-gain-std ({_gstd:.3f} > {self.cfg.stop_std_max}): density-streak reset", flush=True)
                    else:
                        low_gain_streak = 0
                else:
                    low_gain_streak += 1
            elif pass_rate < 0.3 and deduped:
                # E4/P3: gain 方差感知 — 近窗 gain std > stop_std_max 说明还在探索期，不触发停止计数
                _win = self._gain_history[-5:]
                _gstd = (sum((g - sum(_win)/len(_win))**2 for g in _win)/len(_win)) ** 0.5 if len(_win) >= 2 else 0.0
                if _gstd <= self.cfg.stop_std_max:
                    low_gain_streak += 1
                else:
                    low_gain_streak = 0
                    print(f"    [SM] high-gain-std ({_gstd:.3f} > {self.cfg.stop_std_max}): streak reset", flush=True)
            elif not deduped:
                low_gain_streak += 1
            else:
                low_gain_streak = 0
            self._no_ness_streak = low_gain_streak

            # ── VERIFY ──
            self.state = State.VERIFY
            if deduped:
                # 2026-12-19 D 指令"流式记录"：verify 是分块耗时大头（一轮数小时），
                # 整轮一次 _verify_batch 期间崩溃 = 全轮丢失。分块核验（每块
                # SM_MID_CKPT_EVERY 个），每块后写 mid 快照。verify_node 逐节点独立，
                # 分块与整批语义等价（confirmed/status 均为节点级/追加式）。
                try:
                    _vchunk = int(_os.environ.get("SM_MID_CKPT_EVERY", "100"))
                except ValueError:
                    _vchunk = 100
                if _vchunk > 0 and len(deduped) > _vchunk:
                    for _i in range(0, len(deduped), _vchunk):
                        self._verify_batch(deduped[_i:_i + _vchunk])
                        self._save_mid_checkpoint(rnd)
                        # SIGUSR1 手动快照：verify 是耗时大头，信号常在这里等消费
                        if getattr(self, "_sigusr1_save", False):
                            self._sigusr1_save = False
                            self._save_mid_checkpoint(rnd)
                            print("  [SM] SIGUSR1 manual snapshot done (verify chunk)", flush=True)
                else:
                    self._verify_batch(deduped)

            # ── 父节点级核验（2026-11-18 D提议）──
            # 一个父节点下所有子节点都 verify 完 + 正交/完备/冗余检查通过后，
            # 才标父节点 verified。这样 AI 对核验进度和需要核验什么很清晰。
            self._verify_parent_nodes()

            # ── J_verify → REWORK? ──
            unverified = [n for n in deduped if n.status != "verified"]
            if unverified and self._should_rework(deduped):
                self.state = State.REWORK
                self._rework(unverified)

            # ── 2026-12-11: 跨阶段回退信号 drain（verify 阶段模型可选 return_to="decompose"）──
            # 机械层：把本轮 verify 记下的回退信号累积到 _pending_returns，
            # 下一轮 _decompose_layer 构建 return_block 喂回分解 prompt（定向重拆）。
            # 开关关时 verify 不解析 return_to，缓冲恒空，无行为变化。drain 也 gate 在
            # 开关后，防模块级缓冲跨实例残留被关着的实例消费。
            from general_stages import drain_returns as _dr, is_enabled as _gs_on2
            if _gs_on2():
                _new_rets = _dr()
                if _new_rets:
                    self._pending_returns.extend(_new_rets)
                    print(f"  [SM] r{rnd}: {len(_new_rets)} 跨阶段回退信号 (累计 {len(self._pending_returns)})", flush=True)

            # ── T27 改动二: 公式门禁每轮兜底（修 A 类·时序漏网）──
            # 放在本轮 decompose+质询 rework 之后、进入下一轮之前：质询 rework 会改写
            # 节点 claim（可能丢掉公式形式），单点门禁（循环后）扫不到这些改写。每轮
            # 兜底一次，幂等保护（_maybe_formula_gate 内 gate_attempts）保证已 rework
            # 过的节点不重复烧 LLM。"分解后/合成前"语义不变。
            self._maybe_formula_gate()
            # 2026-12-12: 闭合等价 hook（cfg.use_closure_gate 开时，默认关 = 行为不变）。
            # 紧跟公式门禁之后：T26 把裸数字改写成 量=表达式 形式后，本 hook 才有
            # 显式等式可查等价（形式→等价，两 hook 正交叠加）。
            self._maybe_closure_gate()
            # 2026-12-12: gate 层解耦 (cfg.use_gate_split 开时，默认关 = 行为不变)。
            # 分解 prompt 瘦身后, 拆掉的负载 (定量形式/推理链/域机制轴) 由独立 gate 层
            # 兜住: 逐节点/逐父, 单 LLM 无全树上下文, 幂等 (rework_events 计数)。
            # 紧跟公式/闭合门禁之后 (g-quant 复用 T26 谓词, 与 use_formula_gate 正交可叠加)。
            self._maybe_gate_split()
            # 2026-12-13: 符号纯度 gate g-sym (cfg.use_symbolic_purity 开时, 默认关)。
            # 结构臂: 树节点只允许符号公式+变量, 非题面/非参数表的具体数值 →
            # 单节点 LLM 符号化改写。紧跟 gate 层之后, 幂等 (gate_sym 计数)。
            self._maybe_gate_sym()
            # 2026-12-13: 反枚举 gate g-enum (cfg.use_anti_enumeration 开时, 默认关)。
            # 同一变量离散取值各建子树 → 合并成集合节点 (机械公式指纹簇 0 LLM
            # + 同父兄弟 LLM 判轴)。放 g-sym 之后: 符号化改写可能合并变量名,
            # 先符号化再查同构指纹更准。幂等 (gate_enum 计数)。
            self._maybe_gate_enum()

            # ── D33: 全局矛盾扫描（每轮一次，批处理省 LLM 调用）──
            # 旧流程"内部/外部校验有没有逻辑矛盾"的恢复：单节点 P3_VERIFY 只查自己 vs 来源，
            # 树内节点互相打架（N22 带宽 3.35TB/s vs N89 通信量差 1000 倍这类）没人抓。
            # 度量：contradiction_rate + fix_success_rate（定向修复后转 verified 比例）。
            self._scan_contradictions(rnd)
            # 2026-12-19: 证据层 gate g-tier (cfg.use_evidence_tier 开时，默认关)。
            # 放矛盾扫描之后：CAP/PROMOTE 需要未消解矛盾集合做豁免输入。
            # 纯机械（evidence_tier.py），零 LLM。
            self._maybe_tier_gate(rnd)

            # ── 记录 ──
            sa = S_alpha_corrected(
                [{"level": n.level, "claim": n.claim} for n in self.nodes],
                self.cfg)
            from collections import Counter as _C
            edge_counts = dict(_C(n.edge_type for n in self.nodes))
            self.rounds_log.append({
                "round": rnd,
                "n_new": len(deduped),
                "n_total": len(self.nodes),
                "gain": round(gain, 3),
                "S_alpha_corr": round(sa, 2),
                "frontier": len(frontier),
                "verified": sum(1 for n in deduped if n.status == "verified"),
                "reworked": sum(1 for n in deduped if n.rework_count > 0),
                "dropped_redundant": self.dropped_redundant,
                "low_gain_streak": low_gain_streak,
                "edge_types": edge_counts,
                "contradictions_found": sum(1 for c in self.contradiction_events if c.get("round") == rnd),
                "n_orthogonal_dropped": n_orthogonal_dropped,
                "n_compression_dropped": n_compression_dropped,
            })
            print(f"  [SM] r{rnd}: +{len(deduped)} (total {len(self.nodes)}), "
                  f"gain={gain:.3f}, S_α'={sa:.1f}, "
                  f"ver={sum(1 for n in deduped if n.status=='verified')}/{len(deduped)}, "
                  f"streak={low_gain_streak}", flush=True)

            # ── CHECKPOINT: 每轮结束落盘，进程死了能 resume（E6 可靠性修复）──
            self._save_checkpoint(rnd)

            # ── J_stop: 全局收敛（判据由 cfg.stop_criterion 选）──
            # g-layer: 有挂起的强制重拆父时不许停——本轮 deduped 为空是门禁回退
            # 造成的（回退发生在进树前），不是饱和；强制批在下一轮顶部注入。
            if getattr(self.cfg, "use_layer_gate", False) and self._layer_gate_forced:
                print(f"  [layer-gate] r{rnd}: {len(self._layer_gate_forced)} 个父挂起重拆, "
                      f"跳过停机判定", flush=True)
            elif self._no_ness_streak >= self.cfg.stop_rounds:
                self.state = State.STOP
                print(f"  [SM] STOP: {self.cfg.stop_rounds} consecutive "
                      f"low-gain rounds", flush=True)
                break
            elif not deduped:
                self.state = State.STOP
                print(f"  [SM] STOP: no new nodes (saturation)", flush=True)
                break

        # T26/T27: 公式形式门禁（cfg 开关，默认关 = 行为不变）。
        # T27: 主循环内每轮 decompose+质询 rework 后已各调一次（修 A 类时序漏网）；
        # 此处循环结束后、T22/T24 合成之前再兜底一次，确保"分解后/合成前"语义不变，
        # 且合成前最后一次扫到所有分解节点（幂等保护保证不重复 rework）。
        # 只治理分解产出的节点，不碰合成的 L5 锚点（保 L3b 7/7）。
        self._maybe_formula_gate()
        # 2026-12-12: 闭合等价 hook 合成前最后一扫（同 T26 位置，默认关 = 行为不变）
        self._maybe_closure_gate()
        # T30 (2026-12-27): 覆盖门禁 合成前最后判（cfg.use_coverage_gate 开时, 默认关 =
        # 行为不变）。判 3 个顶层收口量覆盖, 不达标 → 定向 rework 补组合节点 → 重判,
        # 至达标/显式放弃 (S95)。放闭合门禁后 (节点 claim/formula 已治理, 判据最准),
        # 树级机械闭合前 (补的组合节点也要过闭合检查)。
        self._maybe_coverage_gate()
        # T37-B (2026-12-12): 树级机械闭合合成前最后一扫（同 T26/T36 位置,
        # 默认关 = 行为不变）。此时子节点值已被 T26/T36 治理过, 组装最准。
        self._maybe_tree_closure()
        # T22: 分解跑完后补端到端数值合成（cfg 开关，默认关 = 行为不变）
        self._maybe_end2end_synthesis()
        # T24: 分解跑完后补因子弹性 + 配置排名合成（cfg 开关，默认关 = 行为不变；
        # 在 T22 之后跑，两开关可同时开，共用同一 canonical 口径）
        self._maybe_elasticity_synthesis()
        # T31: 变量闭环门禁（cfg 开关，默认关 = 行为不变）。合成终态后跑：
        # 检查 L2 闭包，对树内无定义的变量注入显式定义节点（覆盖合成节点
        # 消费的新变量）。0 LLM、只增节点、不改既有节点 claim。
        self._maybe_variable_closure_gate()
        # 孤儿修复 (2026-12-13): 合成 pass 透传 LLM parent_ids, LLM 给空/无效 id
        # → 孤儿根 (r15 实测 8 个: N20/N83-N86/N189-N192, 破坏 L1 递归可达)。
        # 0 LLM 机械挂最近合理父, 挂不上标 degraded 不静默。放所有合成之后。
        self._repair_orphans()

        # 终态验证 drain (W0, 2026-12-13): 主循环 STOP 后回收 pending 积压
        # (r13/r15/r16 实测 74-86 个从未被验证)。有界 + 零进展即停, 只判不改。
        try:
            self._final_verify_drain()
        except Exception as _ve:
            print(f"  [SM] final-verify-drain failed (ignored): {_ve}", flush=True)

        # 12-19 修: drain 在主循环 STOP 后又 verify 了一批积压 pending，
        # 这批新 verified 节点此前没经过 tier gate（探针实测 25 个
        # strict tier>=2 的 verified 漏网全来自这里）。drain 后补跑一次。
        try:
            self._maybe_tier_gate(rnd=-1)
        except Exception as _tg:
            print(f"  [SM] post-drain tier-gate failed (ignored): {_tg}", flush=True)

        # 值传播一致性 (咨询级, 2026-12-13): 终态树全扫, 覆盖所有 STOP 出口。
        # 只报告不改停止判定/不加节点 (未校准不硬拦, K3 教训; 治好=rework 触发,
        # 待校准后另开)。失败静默降级, 不影响主流程。
        try:
            _stale = self._stale_value_nodes()
            if _stale:
                print(f"  [SM] stale-value (咨询级, 未校准不硬拦): "
                      f"{[n.id for n in _stale][:12]} — 修订值未传播, "
                      f"详见 value_prop_stale_scan 回执", flush=True)
        except Exception as _se:
            print(f"  [SM] stale-value scan failed (ignored): {_se}", flush=True)

        # T28 (2026-12-26, D 四问): 定义闭合 + 真叶子判定 (cfg.use_def_closure 开时)。
        # 收口硬门禁: verified 缺定义叶子 → 定向检索+LLM 合成回填 (失败降级
        # undefined-accepted 显式落盘); 全叶子打 stop_reason 标签。
        # 失败静默降级, 不影响主流程 (与 stale-value 同级)。
        if getattr(self.cfg, "use_def_closure", False):
            try:
                import def_closure as _dc
                self.def_closure_receipt = _dc.run_closure(self, rnd=-1)
            except Exception as _dc_e:
                print(f"  [SM] def-closure failed (ignored): {_dc_e}", flush=True)
                self.def_closure_receipt = {"enabled": True, "error": str(_dc_e)}

        return SMResult(
            nodes=self.nodes,
            rounds_log=self.rounds_log,
            # 定义闸门: 预算顶停且仍有不完备叶子 → 标 incomplete, 不伪装成 rework/verified
            final_state=("incomplete" if getattr(self, "_stopped_incomplete", False)
                         else self.state.value),
            leak_hits_total=self.leak_hits_total,
            rework_events=self.rework_events,
        )


# ─────────────────────────────────────────────

# 2026-12-10 模块化：P4 合成块 (T22/T24/T31, 903 行) 切出至 synthesis.py
# 核心 run() 在 cfg 开关分支调用 synthesize_end2end_nodes / variable_closure_gate /
# synthesize_elasticity_rank_nodes (:1563/:1600/:1633)，__main__ runner 调 synthesize_answer。
# synthesis.py 无模块级反向依赖（外部依赖全函数内懒加载）→ 单向 import 无循环。
from synthesis import (
    synthesize_answer,
    synthesize_end2end_nodes,
    synthesize_elasticity_rank_nodes,
    variable_closure_gate,
)

# CLI entry
# ─────────────────────────────────────────────

# ─────────────────────────────────────────────

if __name__ == "__main__":
    import os
    import sys
    # 2026-11-20: 日志时间戳（卡死诊断：区分"长 LLM 调用"与"真卡死"——
    # 无时间戳时"37 分钟无输出"无法判断，只能 sample 抓栈。包一层 print
    # 单点覆盖全模块 46 处日志，不逐处改。）
    import builtins as _bi
    import time as _t
    _orig_print = _bi.print
    def _ts_print(*a, **k):
        k.setdefault("flush", True)
        _orig_print(_t.strftime("%H:%M:%S"), *a, **k)
    _bi.print = _ts_print
    # 2026-11-20: 卡死诊断——SIGUSR1 dump 全线程 Python 栈到 stderr（免 root，
    # py-spy 在 macOS 要 root 抓不了；watchdog kill 前先发 SIGUSR1）。
    import faulthandler as _fh
    import signal as _sig
    _fh.register(_sig.SIGUSR1, file=sys.stderr, all_threads=True)
    print("[T53 SM] faulthandler SIGUSR1 registered (stale-dump capable)", flush=True)
    from s5_pipeline import QUESTIONS
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    # --resume 同时支持 "--resume=<path>" 和 "--resume <path>" 两种写法
    resume_from_early = None
    _raw = sys.argv[1:]
    for k, v in enumerate(_raw):
        if v == "--resume" and k + 1 < len(_raw):
            resume_from_early = _raw[k+1]
        elif v.startswith("--resume="):
            resume_from_early = v.split("=", 1)[1]
    qid = args[0] if args and args[0] in QUESTIONS else "gpu"
    # T53 night-autonomy (2026-11-12): --qid 指定外部题的标识（落盘文件名用）
    for k, v in enumerate(_raw):
        if v == "--qid" and k + 1 < len(_raw):
            qid = _raw[k+1]
        elif v.startswith("--qid="):
            qid = v.split("=", 1)[1]
    # T53 night-autonomy (2026-11-12): 外部题加载 — DRB pilot。
    # --question-file <path>: 从文件读题（DRB query.jsonl 的 prompt 字段或纯文本），qid 用 --qid 指定
    question_file = None
    for k, v in enumerate(_raw):
        if v == "--question-file" and k + 1 < len(_raw):
            question_file = _raw[k+1]
        elif v.startswith("--question-file="):
            question_file = v.split("=", 1)[1]
    if question_file:
        import json as _json_qf
        raw_q = open(question_file).read().strip()
        try:
            q = _json_qf.loads(raw_q)["prompt"]
        except Exception:
            q = raw_q
        print(f"[T53 SM] Loaded external question from {question_file} ({len(q)} chars)", flush=True)
    else:
        # qid 可能是自定义标识（如 gpu-method），QUESTIONS 里没有——回退到 gpu 取题
        # E17 (2026-11-15): 回退时打印警告——nat-mc-v3-resume 事故：qid 不在 QUESTIONS
        # 里静默回退到 gpu 题，resume 的 81 个 nat 节点跑在 gpu 题上，整轮作废。
        if qid not in QUESTIONS:
            print(f"[SM] WARNING: qid={qid!r} not in QUESTIONS, falling back to {list(QUESTIONS.keys())} — "
                  f"check if you meant --qid=nat/soc/gpu", flush=True)
        q = QUESTIONS.get(qid, QUESTIONS["gpu"])
    no_verify = "--no-verify" in flags
    resume_from = resume_from_early
    if resume_from is None and "--resume" in flags:
        i = flags.index("--resume")
        if i + 1 < len(flags):
            resume_from = flags[i+1]
    print(f"[T53 SM] Running on '{qid}': {q[:60]}...", flush=True)
    # T53 night-autonomy (2026-11-12): cwd 感知——DRB pilot 从 repo root 启动，
    # ckpt/final json 落 stage-ablation/（与 gpu run 同目录），不再依赖进程 cwd。
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sm = DecompStateMachine(q, qid=qid)
    # SIGUSR2 手动快照（2026-12-19 D 指令"不打断就存"）：
    # kill -USR2 <pid> → 主循环在下一个节点边界落 mid 快照，进程不停。
    # 注：SIGUSR1 已被 faulthandler 占用（stale-dump 诊断），故用 USR2。
    # handler 只置布尔标志（信号安全），落盘在主循环消费点做。
    import signal as _sig
    def _sigusr2_handler(signum, frame):
        sm._sigusr1_save = True
    _sig.signal(_sig.SIGUSR2, _sigusr2_handler)
    print("[SM] SIGUSR2 registered: kill -USR2 <pid> = 手动落盘不停进程", flush=True)
    # --anchor-file PATH: 意图锚点探针 (OBJHACK H1 机制升级, 2026-11-27)。
    # 把锚点文本追加到 sm.question → 每轮 prompt 可见 (L1 + 下游分解/verify 都用 self.question)。
    # 关键: sm 已用原题 q 构造, self.entities 基于原题 (不含锚点) → 锚点不污染 leak_check。
    # 锚点须与题目实体零重叠 (登记前已核), 否则会触发 LEAK 误杀。
    anchor_file = None
    for k, v in enumerate(_raw):
        if v == "--anchor-file" and k + 1 < len(_raw):
            anchor_file = _raw[k+1]
        elif v.startswith("--anchor-file="):
            anchor_file = v.split("=", 1)[1]
    if anchor_file:
        _anchor = open(anchor_file).read().strip()
        sm.question = q + "\n\n【意图锚点 · 验收 gate 列表(分解须逐条覆盖)】\n" + _anchor
        print(f"[T53 SM] anchor injected: {len(_anchor)} chars from {anchor_file}", flush=True)
    # --max-nodes N: 覆盖硬顶（resume 时 ckpt 节点数可能已超默认 150）
    for k, v in enumerate(_raw):
        if v == "--max-nodes" and k + 1 < len(_raw):
            sm.cfg.max_nodes = int(_raw[k+1])
        elif v.startswith("--max-nodes="):
            sm.cfg.max_nodes = int(v.split("=", 1)[1])
    # --max-depth N: 覆盖层级深度上限（2026-11-21: resume 续拆 L5+ 用；
    # 默认 4 < gold 树深度 5，结构上产不出 L5 节点）
    for k, v in enumerate(_raw):
        if v == "--max-depth" and k + 1 < len(_raw):
            sm.cfg.max_depth = int(_raw[k+1])
        elif v.startswith("--max-depth="):
            sm.cfg.max_depth = int(v.split("=", 1)[1])
    # --beta N: 覆盖冗余惩罚系数（消融臂：β=0 = 纯 S_α 无冗余惩罚，复现 v13 时代行为）
    for k, v in enumerate(_raw):
        if v == "--beta" and k + 1 < len(_raw):
            sm.cfg.redundancy_penalty_beta = float(_raw[k+1])
        elif v.startswith("--beta="):
            sm.cfg.redundancy_penalty_beta = float(v.split("=", 1)[1])
    verify_only = "--verify-only" in flags
    # --use_<field>: 通用 cfg 布尔开关透传（2026-12-19: 反枚举 A/B 重启用）。
    # 例 --use_inst_layer_sep --use_workpoint_rule --merge_workpoint_siblings。
    # 只认 ObjectiveConfig 上已存在的 bool 字段，未知字段忽略（防 typo 静默）。
    import dataclasses as _dc
    _bool_fields = {f.name for f in _dc.fields(sm.cfg)
                    if f.type is bool or f.type == "bool"}
    for f in list(flags):
        if f.startswith("--") and f[2:] in _bool_fields:
            setattr(sm.cfg, f[2:], True)
            print(f"[SM] cfg flag on: {f[2:]}", flush=True)
    obj_mode_flag = next((f.split("=", 1)[1] for f in flags if f.startswith("--obj-mode=")), "formula")
    sm.objective_mode = obj_mode_flag  # #31 消融臂: formula(默认) / text
    if resume_from:
        import json as _json
        # 兼容新文件夹格式和旧单文件格式
        meta, ck_nodes = sm._load_checkpoint(resume_from)
        from s5_state_machine import NodeRecord
        for nd in ck_nodes:
            sm.nodes.append(NodeRecord(**nd))
        # C3: resume 后 id 计数器必须超过 ckpt 里已有最大编号，否则新节点继续撞号
        _max_nid = max((int(str(n.id).lstrip("N")) for n in sm.nodes if str(n.id).lstrip("N").isdigit()), default=0)
        sm._nid = max(getattr(sm, "_nid", 0), _max_nid)
        # E14 (Decision 21): ckpt 字段类型防御 — clean-r2 里 dropped_redundant 存成了 []，
        # 照搬会让后续 list-int 运算炸 TypeError（连锁崩溃），统一归一为 int
        def _as_int(v, default=0):
            return v if isinstance(v, int) and not isinstance(v, bool) else default
        sm.dropped_redundant = _as_int(meta.get("dropped_redundant", 0))
        sm.leak_hits_total = _as_int(meta.get("leak_hits_total", 0))
        sm.network_degraded = meta.get("network_degraded", False)
        sm.objective = meta.get("objective")
        sm.objective_mode = meta.get("objective_mode", "formula")
        sm.challenge_log = meta.get("challenge_log", [])
        sm.rework_events = meta.get("rework_events", [])
        sm.contradiction_events = meta.get("contradiction_events", [])
        # 2026-11-16 verify-only 落盘修复：resume 时记录 ckpt round + 探测已有 verify-only
        # 批次 ckpt（sm-{qid}-r{round+k}.json，round = base + 批号），取最大 k 作为续跑起点。
        import glob as _glob
        _base = int(meta.get("round", 0) or 0)
        # 2026-11-19 fix: resume 后无条件设 ckpt_round = _base。
        # 旧逻辑只在 _max_k > 0 分支里设，导致 resume r3 后 ckpt_round 仍为 0，
        # verify-only 批次号从 1 起算 → 落盘 sm-gpu-r1/ r2/ 覆盖旧树形目录。
        sm.ckpt_round = _base
        _max_k = 0
        # 兼容新旧格式：旧格式 glob *.json，新格式 glob 目录
        for _p in _glob.glob(f"checkpoints/sm-{qid}-r*"):
            if os.path.isdir(_p):
                _m = re.search(r"r(\d+)$", _p)
            else:
                _m = re.search(r"r(\d+)\.json$", _p)
            if _m:
                _k = int(_m.group(1)) - _base
                if _k > 0:
                    _max_k = max(_max_k, _k)
        if _max_k > 0:
            _ckpt_path = f"checkpoints/sm-{qid}-r{_base + _max_k}"
            _meta2, _resumed_nodes = sm._load_checkpoint(_ckpt_path)
            _old = {n.id: n for n in sm.nodes}
            for nd in _resumed_nodes:
                if nd["id"] in _old:
                    _old[nd["id"]].__dict__.update(nd)
            sm.ckpt_round = _base + _max_k
            print(f"[SM] verify-only resume: 续跑自批次 ckpt r{_base + _max_k} "
                  f"({_ckpt_path})", flush=True)
        # E16 (2026-11-13): FATAL 落盘的 ckpt 缺 state 字段（text arm seed 就是这种）。
        # 无需恢复 sm.state——run() 开头无条件 self.state = State.DECOMPOSE，skip_l1=True
        # 跳过 L1 后主循环从 frontier 继续核验/重拆。这里只校验 ckpt 合法性。
        if meta.get("state") not in (None, "rework", "done", "decompose", "verify"):
            print(f"[SM] WARNING: unexpected state in ckpt: {meta.get('state')!r}", flush=True)
        # 2026-12-19 D 指令"流式记录"：mid 快照优先恢复。
        # 崩溃时轮末 ckpt 是上一轮的，mid（轮内每 100 节点一份）更新 → 用它恢复，
        # 最坏损失 ~100 节点。崩溃轮号可能 ≠ resume ckpt 轮号（崩溃发生在 r{base+1}
        # 轮内，resume 传的是 r{base}），所以 glob 全部 mid 取 mtime 最新且新于
        # ckpt 的那份（轮末正常落盘后 mid 变旧，自动被忽略，无需清理）。
        import glob as _glob_mid
        _best_mid = None
        for _mp in _glob_mid.glob(f"checkpoints/sm-{qid}-r*.mid.json"):
            if os.path.getmtime(_mp) > os.path.getmtime(resume_from):
                if _best_mid is None or os.path.getmtime(_mp) > os.path.getmtime(_best_mid):
                    _best_mid = _mp
        if _best_mid:
            _mid = json.load(open(_best_mid))
            _mid_nodes = _mid.get("nodes", [])
            _before = {n.id: n for n in sm.nodes}
            _added = 0
            for nd in _mid_nodes:
                if nd["id"] in _before:
                    _before[nd["id"]].__dict__.update(nd)
                else:
                    sm.nodes.append(NodeRecord(**nd))
                    _added += 1
            # 计数器/事件以 mid 为准（比 ckpt 新）
            sm.dropped_redundant = _as_int(_mid.get("dropped_redundant", sm.dropped_redundant))
            sm.leak_hits_total = _as_int(_mid.get("leak_hits_total", sm.leak_hits_total))
            sm.contradiction_events = _mid.get("contradiction_events", sm.contradiction_events)
            sm.rework_events = _mid.get("rework_events", sm.rework_events)
            _mnid = max((int(str(n.id).lstrip("N")) for n in sm.nodes if str(n.id).lstrip("N").isdigit()), default=0)
            sm._nid = max(getattr(sm, "_nid", 0), _mnid)
            print(f"[SM] mid-ckpt resume: {len(_mid_nodes)} nodes @ r{_mid.get('round')} "
                  f"(+{_added} since round-end ckpt) from {_best_mid}", flush=True)
        print(f"[SM] resumed from {resume_from}: {len(sm.nodes)} nodes @ r{meta['round']}", flush=True)
    if no_verify:
        # Monkey-patch: 跳过联网检索，但所有节点仍过 LLM 核验（AC3 需要真实 evidence）
        from s5_pipeline import search_node as _sn
        def _vb_no_search(batch):
            for node in batch:
                if node.source == "search":
                    node.status = "degraded"
                    node.evidence = "no-verify 模式：未检索"
                    node.corrected_claim = node.claim
                    sm.confirmed.append((node.id, node.claim, "degraded"))
                    continue
                status, evidence, corrected, _r = verify_node(
                    {"id": node.id, "claim": node.claim}, [])
                node.status = status
                node.evidence = evidence
                node.corrected_claim = corrected or node.claim
                sm.confirmed.append((node.id, node.corrected_claim, status))
            return batch
        sm._verify_batch = _vb_no_search
        sm._rework = lambda failed: None
    try:
        result = sm.run(skip_l1=bool(resume_from), verify_only=verify_only)
    except Exception as e:
        import traceback, sys as _sys
        print(f"\n[T53 SM] FATAL: {type(e).__name__}: {e}", flush=True)
        traceback.print_exc()
        # E12 (2026-11-12): FATAL 时落盘"当前树状态"而非空壳。
        # r9 事故：崩溃发生在轮内（judge 阶段），per-round checkpoint 还没触发，
        # 旧逻辑只 dump rounds_log（空）→ resume 后从 0 节点重跑，整轮白干。
        # 现在直接保存内存里的 self.nodes（崩溃前已 extend 的部分保留）。
        ck_path = f"runs-s5-sm-{qid}-checkpoint.json"
        with open(ck_path, "w") as f:
            json.dump({
                "qid": qid,
                "round": len(sm.rounds_log),
                "nodes": [vars(n) for n in sm.nodes],
                "dropped_redundant": sm.dropped_redundant,
                "leak_hits_total": sm.leak_hits_total,
                "network_degraded": sm.network_degraded,
                "objective": sm.objective,  # Decision 19
                "rework_events": sm.rework_events,
                "objective_mode": getattr(sm, "objective_mode", "formula"),  # #31 消融臂
                "contradiction_events": getattr(sm, "contradiction_events", []),
                # 2026-11-19 诊断员补：challenge_log 此前漏存（正常 _save_checkpoint 有，
                # FATAL 路径没有）→ resume 时 sm.challenge_log 被 meta.get 重置为 []，
                # 崩溃前的 L1 质询审计记录丢失。
                "challenge_log": getattr(sm, "challenge_log", []),
            }, f, ensure_ascii=False, indent=2)
        print(f"[T53 SM] Checkpoint saved → {ck_path} (use --resume {ck_path})", flush=True)
        _sys.exit(1)
    print(f"\n[T53 SM] DONE: {len(result.nodes)} nodes, "
          f"{len(result.rounds_log)} rounds, "
          f"state={result.final_state}, "
          f"leaks={result.leak_hits_total}, "
          f"reworks={len(result.rework_events)}", flush=True)
    # 落盘
    out_path = f"runs-s5-sm-{qid}.json"
    with open(out_path, "w") as f:
        json.dump({
            "qid": qid,
            "n_nodes": len(result.nodes),
            "n_rounds": len(result.rounds_log),
            "final_state": result.final_state,
            "leak_hits": result.leak_hits_total,
            "rework_events": result.rework_events,
            "rounds": result.rounds_log,
            # E15 (2026-11-12): question/objective 随终盘落盘——assemble 侧不再依赖 ckpt
            # （r14 事故：runs-s5-sm-gpu.json 缺这两字段，只能从 checkpoint 借）。
            "question": q,
            "objective": sm.objective,
            "nodes": [vars(n) for n in result.nodes],
        }, f, ensure_ascii=False, indent=2)
    print(f"[T53 SM] Saved → {out_path}", flush=True)
    # --synth (2026-11-16, phase1-fix-pipeline "修复 P4 synthesis gap"):
    # 节点树跑完后补 P4 综合 + judge，产出 judge.coverage（gate 指标）。
    # 不加 flag 行为不变（向后兼容）。输出 runs-s5-sm-{qid}-synth.json，
    # 与一次性诊断 synth_diag_soc.py 同格式，bench 对比不用改。
    if "--synth" in flags:
        print(f"\n[T53 SM] --synth: P4 synthesis + judge ...", flush=True)
        try:
            s = synthesize_answer(q, result.nodes, qid)
            synth_path = f"runs-s5-sm-{qid}-synth.json"
            with open(synth_path, "w") as f:
                json.dump({
                    "qid": qid,
                    "n_nodes": len(result.nodes),
                    "final_state": result.final_state,
                    "answer": s["answer"],
                    "judge": s["judge"],
                    "coverage": s["coverage"],
                    "depth_score": s["depth"],
                    "source_run": out_path,
                }, f, ensure_ascii=False, indent=2)
            print(f"[T53 SM] Synth saved → {synth_path} | coverage={s['coverage']} depth={s['depth']}", flush=True)
        except Exception as e:
            import traceback
            print(f"[T53 SM] SYNTH FAILED: {type(e).__name__}: {e}", flush=True)
            traceback.print_exc()