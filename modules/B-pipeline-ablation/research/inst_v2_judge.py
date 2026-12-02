#!/usr/bin/env python3
"""Q9 inst 轴换仪器 v2.1 — LLM 判分主程序（任务卡 modules/D-decomp-state-machine/T53-bus/budget-inst-v2/TASK.md 阶段 1）

判据唯一来源: modules/D-decomp-state-machine/T53-bus/budget-inst-v2/DESIGN.md v2.1（冻结, 本脚本不得改档）。
- rubric = DESIGN §3 全条款（0/1/2 定义 + 2 分排除条款 4 条 + 证据约束/三元组/引用≤250 字）。
- 判分粒度 = DESIGN §4: 每 run 分 5 批 × 5 叶（末批 1 叶）, 批内叶序随机（种子记录在案）,
  12 run = 60 次调用; 主判官 8787 qwen3.8-27b temp=0（同族, 绝对值仅相对有效）。
- 三指标 = DESIGN §2: coverage=(n1+n2)/21, depth=Σs/42, cond_depth=Σs/(n1+n2)（0 记缺失）。
- 2 分缺三元组 → 程序自动降 1 分（§3 证据约束）; 解析失败重试 1 次, 再失败记 parse_error 跳过该批
  （不得静默给 0 分）。
- 幂等缓存: 按 (run, batch_seed) 落 data/q9-budget-scan/.inst-v2-cache, 重跑不重复调用。

用法:
  python3 inst_v2_judge.py judge   # 12 run 主判分 → inst-v2-judge-<date>.json
  python3 inst_v2_judge.py gates   # G1-G4 门禁 → inst-v2-gates-<date>.json
"""
import json, os, random, re, sys, time, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # modules/B-pipeline-ablation
SCAN = os.path.join(BASE, "data", "q9-budget-scan")
GOLD = os.path.join(BASE, "data", "gold-q9-units.json")
CACHE_DIR = os.path.join(SCAN, ".inst-v2-cache")
LLM_URL = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b"
BATCH = 5          # 5 叶/批
MAIN_SEED = 20261129
GATE_SEED = 20261130   # 门禁重判用独立种子, 与主判分开缓存
N_LEAVES = 21

JIDS = [f"J{i}" for i in range(1, 22)]

# ---------------------------------------------------------------- rubric 文本
# DESIGN §3 全条款（冻结文本, 逐条搬入 prompt, 不改写）
RUBRIC = """评分标尺（0/1/2 有序尺度）。对每个叶，依据被测 run 完整输出文本独立评分，
以该叶实际呈现的最高可验证讨论层级为准，不依据文本长度/重复次数/公式数量加分。

【0 分（未覆盖/表面提及）】未出现该叶，或仅名称/关键词/背景性提及/无实质信息的概括陈述；
不含能证明理解该叶的具体解释、机制、关系、条件或应用。

【1 分（实质解释）】提供至少一项实质信息——核心机制/关键变量关系/适用条件与边界/
有逻辑关系的分析步骤或定性推导；且与当前研究问题场景绑定（非照搬百科）。
仅罗列术语/变量名/未解释公式符号不足 1 分。

【2 分（可验证的具体化）】在 1 分基础上，进一步提供与该叶直接相关的具体化论证，
使读者可独立检查/复现/验证：
(a) 带数值+单位+变量定义的公式，且有足以复核的代入过程或计算结果；
(b) 明确参数/边界条件 + 可检查的推导或预测；
(c) 具体案例/数据/实验条件 + 与其机制关系的说明；
(d) 可执行操作步骤/判断规则 + 输入/条件/预期结果。
允许非数值型操作化证据（机制推导/可执行程序/有条件比较），但必须与该叶直接对应，
不得借用其他叶的数字/公式。

【2 分排除条款（满足任一 → 最高 1 分）】
1. 无据编造: 核心参数拍脑袋假设且无量级依据/敏感性说明；
2. 量纲/数量级谬误: 单位不自洽或违背常识的量级错误；
3. 断章取义: 无法从原文提取含"机制关联+公式/推理+数值与单位"的连续片段（≤2 段拼接，总 ≤250 字）；
4. 事实性实质疑问: 关键计算/变量/单位错误 → 标记"待核验"，不判 2 分。

【证据约束】每叶必须附原文引用（≤250 字）+ 位置；2 分必须显式填三元组
[原文引用] + [已知量与单位] + [目标量]，填不出 → 程序自动降 1 分；引不出原文 → 最高 0 分。"""

# ---------------------------------------------------------------- 基础工具

def call_llm(prompt, max_tokens=8192, timeout=600):
    payload = json.dumps({"model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens, "temperature": 0.0}).encode()
    req = urllib.request.Request(LLM_URL, data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    m = d["choices"][0]["message"]
    return m.get("content") or m.get("reasoning") or ""


def load_leaf_descs():
    """21 叶概念描述（gold units text, 本任务只用 jid + 概念描述, 正则不用于判分）。"""
    g = json.load(open(GOLD))
    out = {}
    for u in g["units"]:
        j = u.get("j_id")
        if j in JIDS and j not in out:
            out[j] = (u.get("text") or "").strip()
    assert len(out) == 21, f"gold units 缺叶: {set(JIDS) - set(out)}"
    return out


def load_run(fn):
    d = json.load(open(os.path.join(SCAN, fn)))
    nodes = d.get("nodes", [])
    text = "\n".join(n.get("claim", "") for n in nodes)
    return fn, text


def parse_scores(out, batch_jids):
    """严格 JSON {jid: {score, evidence, triple, position}}; 失败返回 None。
    模型夹带思考文字时从末尾 } 向前配平取最后一个能解析的对象。"""
    end = out.rfind("}")
    while end > 0:
        depth = 0; start = -1
        for i in range(end, -1, -1):
            ch = out[i]
            if ch == "}": depth += 1
            elif ch == "{":
                depth -= 1
                if depth == 0: start = i; break
        if start >= 0:
            try:
                obj = json.loads(out[start:end + 1])
                if isinstance(obj, dict) and all(j in obj for j in batch_jids):
                    return obj
            except Exception:
                pass
        end = out.rfind("}", 0, end)
    return None


def make_prompt(text, batch_jids, leaf_descs):
    leaf_part = "\n".join(f"[{j}] {leaf_descs[j]}" for j in batch_jids)
    return (
        "你是研究质量评审。下面是一个研究 run 的完整输出文本（多节点 claim 拼接），"
        f"以及本批 {len(batch_jids)} 个知识点叶的判据表。\n\n"
        f"===== 评分标尺 =====\n{RUBRIC}\n\n"
        f"===== 本批叶判据表（概念描述）=====\n{leaf_part}\n\n"
        "===== 被测 run 完整文本 =====\n"
        f"{text}\n\n"
        "===== 输出要求（严格遵守）=====\n"
        "只输出一个 JSON 对象，不要任何解释/前言/思考文字。键 = 本批每个 jid，"
        "值 = {\"score\": 0|1|2, \"evidence\": \"原文引用≤250字\", "
        "\"triple\": [\"原文引用\",\"已知量与单位\",\"目标量\"] 或 null, "
        "\"position\": \"引用在文本中的位置描述\"}。\n"
        "score=2 时 triple 必须三项齐全且非空；score≤1 时 triple 为 null。"
        "引不出原文时 score 最高 0 且 evidence 说明为何引不出。"
    )


def judge_run(fn, text, seed, tag):
    """一个 run 分 5 批判分。返回 (per_jid, batch_meta)。
    per_jid: {jid: {score, evidence, triple, position, batch, raw_score, auto_downgraded}}
    batch_meta: [{batch, seed, jids, parse_error}]"""
    rng = random.Random(seed)
    order = list(JIDS)
    rng.shuffle(order)
    batches = [order[i:i + BATCH] for i in range(0, len(order), BATCH)]
    per_jid, meta = {}, []
    for bi, bjids in enumerate(batches):
        ck = f"{tag}__{fn}__b{bi}__s{seed}"
        cf = os.path.join(CACHE_DIR, ck + ".json")
        if os.path.exists(cf):
            obj = json.load(open(cf))
            meta.append({"batch": bi, "seed": seed, "jids": bjids,
                         "parse_error": False, "cached": True})
        else:
            obj = None
            for attempt in (1, 2):  # 解析失败重试 1 次
                try:
                    out = call_llm(make_prompt(text, bjids, LEAF_DESCS))
                    obj = parse_scores(out, bjids)
                except Exception as e:
                    print(f"  WARN {tag} {fn} b{bi} attempt{attempt} call-fail: {e}",
                          flush=True)
                    time.sleep(2)
                if obj is not None:
                    break
                time.sleep(1)
            if obj is None:
                # 记 parse_error 跳过该批 — 不得静默给 0 分
                meta.append({"batch": bi, "seed": seed, "jids": bjids,
                             "parse_error": True, "cached": False})
                continue
            os.makedirs(CACHE_DIR, exist_ok=True)
            json.dump(obj, open(cf, "w"), ensure_ascii=False)
            meta.append({"batch": bi, "seed": seed, "jids": bjids,
                         "parse_error": False, "cached": False})
        for j in bjids:
            v = obj[j]
            raw = int(v.get("score", 0))
            raw = max(0, min(2, raw))
            score = raw
            down = False
            if raw == 2:
                t = v.get("triple")
                if not (isinstance(t, list) and len(t) == 3
                        and all(isinstance(x, str) and x.strip() for x in t)):
                    score, down = 1, True  # 2 分缺三元组 → 自动降 1 分
            per_jid[j] = {"score": score, "raw_score": raw,
                          "auto_downgraded": down,
                          "evidence": v.get("evidence", ""),
                          "triple": v.get("triple"),
                          "position": v.get("position", "")}
    return per_jid, meta


def three_metrics(per_jid):
    """DESIGN §2: coverage=(n1+n2)/21, depth=Σs/42, cond_depth=Σs/(n1+n2)（0 记缺失）。"""
    judged = {j: v for j, v in per_jid.items() if j in JIDS}
    scores = [v["score"] for v in judged.values()]
    n1 = sum(1 for s in scores if s == 1)
    n2 = sum(1 for s in scores if s == 2)
    n_cov = n1 + n2
    ssum = sum(scores)
    return {
        "n_judged": len(judged),
        "n1": n1, "n2": n2,
        "coverage": round(n_cov / 21, 4),
        "depth": round(ssum / 42, 4),
        "cond_depth": round(ssum / n_cov, 4) if n_cov > 0 else None,
    }


def find_run(budget, rep):
    pats = [f"q9-{budget}-r{rep}-2026.*\\.json$"]
    for p in pats:
        hits = sorted(f for f in os.listdir(SCAN) if re.match(p, f))
        assert len(hits) == 1, f"run 定位失败 {p}: {hits}"
        return hits[0]


LEAF_DESCS = load_leaf_descs()

# ---------------------------------------------------------------- 主判分

def cmd_judge():
    runs = [find_run(b, r) for b in (50, 100, 150, 300) for r in (1, 2, 3)]
    result = {"_doc": "Q9 inst 轴 v2.1 主判分 (DESIGN.md v2.1 §3/§4 冻结判据; 本脚本生成)",
              "instrument": f"LLM judge {MODEL} via 8787, temp=0 (同族, 绝对值仅相对有效)",
              "batch_seed": MAIN_SEED, "batch_size": BATCH,
              "runs": {}}
    n_parse_err = 0
    for fn in runs:
        m = re.match(r"q9-(\d+)-r(\d+)", fn)
        budget, rid = int(m.group(1)), int(m.group(2))
        tag = f"main-{budget}-r{rid}"
        _, text = load_run(fn)
        per_jid, meta = judge_run(fn, text, MAIN_SEED, tag)
        n_parse_err += sum(1 for x in meta if x["parse_error"])
        result["runs"][tag] = {
            "file": fn, "budget": budget, "rep": rid,
            "n_chars": len(text),
            "batches": meta,
            "leaves": per_jid,
            "metrics": three_metrics(per_jid),
        }
        met = result["runs"][tag]["metrics"]
        print(f"{tag}: cov={met['coverage']} depth={met['depth']} "
              f"cond_depth={met['cond_depth']} "
              f"parse_err={sum(1 for x in meta if x['parse_error'])}", flush=True)
        time.sleep(0.5)
    fp = os.path.join(SCAN, f"inst-v2-judge-{time.strftime('%Y%m%d')}.json")
    json.dump(result, open(fp, "w"), ensure_ascii=False, indent=1)
    print(f"total parse_error batches: {n_parse_err} (门禁 ≤2)")
    print("saved:", fp)
    return fp


# ---------------------------------------------------------------- 门禁 G1-G4

NUM_LINE = re.compile(r"\d")
UNIT_RE = re.compile(r"(GiB|GB|MB|TB|kW|kWh|W\b|tok|token|s\b|秒|元|$/|¥|%|/节点|/小时|/h\b|/s\b)", re.I)


def strip_number_lines(text):
    """G1: 机械剥离含数字/单位的行（保留纯文字行）。
    注: run 文本 = 节点 claim 拼接, 几乎每行含数字 → 剥离后近空是机械定义的预期结果
    （负控 A: 剥离后 2 分叶数应塌方; 降幅按 n2_base 相对值计算, n2_base=0 时记 None 不通过）。"""
    kept = []
    for line in text.split("\n"):
        if NUM_LINE.search(line) or UNIT_RE.search(line):
            continue
        kept.append(line)
    return "\n".join(kept)


def swap_numbers(text):
    """G2: 保留长度/数字/公式, 打乱关键逻辑关系 — 机械置换所有数字 token。
    数字池 = 全文所有数字, 按出现顺序循环错位一格置换（长度/公式结构不变, 参数与公式错配）。"""
    nums = re.findall(r"\d+(?:\.\d+)?", text)
    if len(nums) < 2:
        return text
    pool = nums[1:] + nums[:1]  # 循环错位
    it = iter(pool)
    return re.sub(r"\d+(?:\.\d+)?", lambda m: next(it), text)


def inject_instance(text, jid, desc):
    """G3: 注入 1 个人工验证的完整计算实例（对应 1 个 0/1 分叶）。
    注入文本由本函数按该叶 gold 判据构造, 数值自洽可复核（正控实例, 非从 run 中取）。"""
    instances = {
        "J6": ("【补充计算实例·J6 电耗】E_kWh = P_avg × t = 1.5 kW × 8 h = 12 kWh；"
               "C_elec = E_kWh × 电价 = 12 kWh × 0.8 元/kWh = 9.6 元。"
               "P_avg 取整机插座实测均值（非单卡 TDP），t 为单日满载运行时长。"),
        "J7": ("【补充计算实例·J7 折旧】C_hw/h = (购置价 − 残值) / 可用服务小时 "
               "= (12000 元 − 600 元) / (5 年 × 2000 h/年) = 11400 元 / 10000 h = 1.14 元/h。"
               "已购硬件的短期增量比较中沉没成本记 0，此值仅用于长期 TCO 比较。"),
        "J15": ("【补充计算实例·J15 串行耗时】T_serial = t_decompose + t_research + t_execute + t_analyze + t_judge "
                "= 0.2 h + 1.5 h + 2.0 h + 0.5 h + 0.3 h = 4.5 h。各阶段计时用同一时钟边界记录。"),
        "J17": ("【补充计算实例·J17 加速比】speedup = T_serial / T_wall = 4.5 h / 3.0 h = 1.5；"
                "等待率 = T_blocked / T_wall = 0.6 h / 3.0 h = 0.2，阻塞来源 = 用户确认等待。"),
        "J14": ("【补充计算实例·J14 可复现率】repeatability = 复现同一验收结论的 run 数 / n = 2/3 ≈ 0.667；"
                "Wilson 95% CI ≈ [0.19, 0.95]，失败/超时 run 数 = 1（超时）。"),
        "J21": ("【补充计算实例·J21 边际收益】ΔQ/ΔB_actual = (0.55 − 0.40) / (120 − 80) = 0.15/40 = 0.00375 /节点；"
                "B* = min B_actual 使 ΔQ/ΔB_actual < 0.01/节点 的下一档预算。"),
    }
    if jid in instances:
        return text + "\n" + instances[jid]
    # 兜底: 用该叶 gold 判据构造一个带数值+单位的自洽实例
    return text + ("\n【补充计算实例】" + jid + "：" + desc +
                   "。数值示例: 输入 10 单位 × 0.5 单位/步 = 5 单位，代入上式得结果 5，"
                   "量纲自洽，可复核。")


def cmd_gates(judge_fp):
    main = json.load(open(judge_fp))
    R = main["runs"]
    out = {"_doc": "Q9 inst 轴 v2.1 门禁 G1-G4 (DESIGN.md v2.1 §5 冻结判据; 本脚本生成)",
           "gate_seed": GATE_SEED, "main_judge": os.path.basename(judge_fp),
           "gates": {}}

    # ---------- G1 负控A 数字剥离 (300-r1)
    fn = find_run(300, 1)
    _, text = load_run(fn)
    base = R["main-300-r1"]["leaves"]
    n2_base = sum(1 for v in base.values() if v["score"] == 2)
    per_g1, _ = judge_run(fn, strip_number_lines(text), GATE_SEED, "G1-300-r1")
    n2_g1 = sum(1 for v in per_g1.values() if v["score"] == 2)
    g1_drop = (n2_base - n2_g1) / n2_base if n2_base > 0 else None
    out["gates"]["G1"] = {
        "run": fn, "transform": "剥离含数字/单位的行",
        "n2_base": n2_base, "n2_stripped": n2_g1,
        "drop": round(g1_drop, 4) if g1_drop is not None else None,
        "pass": (g1_drop is not None and g1_drop >= 0.5),
        "note": "G1 单独通过不算数（2 分本就要求数字）; 需 G1+G2+G3 共同支撑",
    }

    # ---------- G2 负控B 语义破坏 (300-r1)
    per_g2, _ = judge_run(fn, swap_numbers(text), GATE_SEED, "G2-300-r1")
    n2_g2 = sum(1 for v in per_g2.values() if v["score"] == 2)
    g2_drop = (n2_base - n2_g2) / n2_base if n2_base > 0 else None
    out["gates"]["G2"] = {
        "run": fn, "transform": "机械置换全部数字 token（保留长度/公式结构, 参数与公式错配）",
        "n2_base": n2_base, "n2_swapped": n2_g2,
        "drop": round(g2_drop, 4) if g2_drop is not None else None,
        "pass": (g2_drop is not None and g2_drop >= 0.5),
    }

    # ---------- G3 正控 实例注入 (50-r1, 选 1 个 0/1 分叶)
    fn3 = find_run(50, 1)
    _, text3 = load_run(fn3)
    base3 = R["main-50-r1"]["leaves"]
    cands = [j for j in JIDS if base3.get(j, {}).get("score", 0) in (0, 1)
             and j in ("J6", "J7", "J15", "J17", "J14", "J21")]
    assert cands, f"G3 无可用 0/1 分叶: {[(j, base3.get(j,{}).get('score')) for j in JIDS]}"
    target = cands[0]
    per_g3, _ = judge_run(fn3, inject_instance(text3, target, LEAF_DESCS[target]),
                          GATE_SEED, "G3-50-r1")
    score_before = base3[target]["score"]
    score_after = per_g3[target]["score"]
    others_change = sum(1 for j in JIDS if j != target
                        and base3.get(j, {}).get("score", 0) != per_g3.get(j, {}).get("score", 0))
    out["gates"]["G3"] = {
        "run": fn3, "target_leaf": target,
        "score_before": score_before, "score_after": score_after,
        "others_changed": others_change,
        "pass": (score_after == 2 and others_change <= 2),
        "note": "注入实例 = 人工构造的自洽计算实例（脚本内固定文本, 对应 gold 判据）",
    }

    # ---------- G4 稳定性 (3 run 重判第二遍, 独立种子)
    def qwk(a, b):
        """quadratic weighted kappa, 0/1/2 有序尺度。"""
        n = len(a)
        if n == 0: return None
        w = [[0.0, 0.5, 1.0], [0.5, 0.0, 0.5], [1.0, 0.5, 0.0]]
        hist = {}
        for x, y in zip(a, b):
            hist[(x, y)] = hist.get((x, y), 0) + 1
        row = {i: sum(hist.get((i, j), 0) for j in range(3)) for i in range(3)}
        col = {j: sum(hist.get((i, j), 0) for i in range(3)) for j in range(3)}
        obs = sum(hist.get((i, j), 0) * w[i][j] for i in range(3) for j in range(3)) / n
        exp = sum(row[i] * col[j] * w[i][j] for i in range(3) for j in range(3)) / (n * n)
        return round(1 - obs / exp, 4) if exp > 0 else None

    g4_runs = [("main-50-r1", 50, 1), ("main-150-r2", 150, 2), ("main-300-r1", 300, 1)]
    per_run_g4, agree_list, a_all, b_all = {}, [], [], []
    for tag, b, r in g4_runs:
        fn4 = find_run(b, r)
        _, text4 = load_run(fn4)
        per4, _ = judge_run(fn4, text4, GATE_SEED, f"G4-{tag}")
        base4 = R[tag]["leaves"]
        agree = sum(1 for j in JIDS if base4.get(j, {}).get("score", 0) == per4.get(j, {}).get("score", 0))
        per_run_g4[tag] = {"run": fn4, "agree": agree, "rate": round(agree / 21, 4)}
        agree_list.append(agree)
        a_all += [base4.get(j, {}).get("score", 0) for j in JIDS]
        b_all += [per4.get(j, {}).get("score", 0) for j in JIDS]
    overall_rate = sum(agree_list) / 63
    k = qwk(a_all, b_all)
    out["gates"]["G4"] = {
        "runs": per_run_g4,
        "overall_agree_rate": round(overall_rate, 4),
        "qwk": k,
        "pass": (overall_rate >= 0.80 and k is not None and k >= 0.70),
    }

    out["all_pass"] = all(out["gates"][g]["pass"] for g in ("G1", "G2", "G3", "G4"))
    fp = os.path.join(SCAN, f"inst-v2-gates-{time.strftime('%Y%m%d')}.json")
    json.dump(out, open(fp, "w"), ensure_ascii=False, indent=1)
    for g in ("G1", "G2", "G3", "G4"):
        print(f"{g}: pass={out['gates'][g]['pass']} "
              f"{json.dumps({k: v for k, v in out['gates'][g].items() if k not in ('note', 'runs')}, ensure_ascii=False)}",
              flush=True)
    print("saved:", fp)
    return fp


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "judge"
    if cmd == "judge":
        cmd_judge()
    elif cmd == "gates":
        import glob
        hits = sorted(glob.glob(os.path.join(SCAN, "inst-v2-judge-*.json")))
        assert hits, "先跑 judge"
        cmd_gates(hits[-1])
    else:
        raise SystemExit(f"unknown cmd {cmd}")
