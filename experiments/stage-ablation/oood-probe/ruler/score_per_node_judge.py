#!/usr/bin/env python3
"""逐节点独立判官（per-node judge）——修复批量判分噪声 + 落盘判分理由。

动机（2026-12-01 地基失效登记）:
  score_gold_coverage_baseline.py 的批量匹配（30 gold × 40 模型节点一次 8000-token
  JSON 调用）在 temp=0 下仍有高方差：同一份 r4 判 4 次 = 8/30, 9/30, 13/30, 16/30。
  且判官 thinking 原文不落盘，事后无法诊断匹配对错。
  本脚本改为每个 gold 节点一次独立小调用（输出 {hit, matched_node_id, reason}），
  输出小 → temp=0 下接近确定性；reason 天然落盘。一个仪器同时解决两件事。

gold 节点定义: 从 tree.md 的 ASCII 树（## 2. 全树 代码块）解析 split/leaf 节点，
  每个节点附其卡片正文（### 卡片节，若存在）作为"核心主张"参考。

用法:
  python3 score_per_node_judge.py --run sm-q3v2-bare-r4.json --out r4-pernode.json
  # 确定性探针: 同输入跑两遍比对
  python3 score_per_node_judge.py --run sm-q3v2-bare-r4.json --out r4-pernode-A.json
  python3 score_per_node_judge.py --run sm-q3v2-bare-r4.json --out r4-pernode-B.json
"""
import argparse, json, os, re, time, urllib.request

# 2026-12-01: urllib 默认读 macOS 系统代理（ClashX 7890），localhost:8787 请求被
# 转发到代理后挂起（CPU 0% 无数据流）。显式 no-proxy opener 绕过系统代理。
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

WS = "/Users/a1-6/Desktop/workspace"
BASE = os.path.dirname(os.path.abspath(__file__))
JUDGE_URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_TOKENS = 4000  # thinking 模型: thinking + JSON 短输出; 2000 实测会截断 thinking (N-2.2/N-3.3 JUDGE_ERROR)

GOLD_TREE_MD = f"{WS}/pfb/bench/gold/tree.md"  # 2026-12-11 修正: 旧默认路径 projects/decomp/bench/gold/tree.md 已搬走(只剩 README-MOVED.md), 实际 52 节点 T0 gold 在 pfb/bench/gold/tree.md (sha256_16=b2abc6dea53e3422, 与 pernode-v6 各 run 指纹一致)


def parse_gold_nodes(md_path):
    """从 tree.md 解析 gold 节点: ASCII 树给 id/label/type, ### 卡片节给核心主张。

    返回 [{id, label, kind(split/leaf), card}], 顺序 = 树内顺序。
    """
    md = open(md_path, encoding="utf-8").read()
    # --- ASCII 树: 抓 ``` 块内含 "N-0" 的那个 ---
    blocks = re.findall(r"```\n(.*?)```", md, re.S)
    tree_block = next((b for b in blocks if "N-0" in b), None)
    if tree_block is None:
        raise RuntimeError("ASCII 树代码块未找到")
    nodes = []
    for line in tree_block.splitlines():
        mm = re.match(r"\s*[├└│─\s]*(N-\d+(?:\.\d+)*)\s+(.*)", line)
        if not mm:
            continue
        nid, rest = mm.group(1), mm.group(2).strip()
        kind = "split" if "split" in rest else "leaf"
        nodes.append({"id": nid, "label": rest, "kind": kind, "card": ""})
    # --- 卡片: ### N-x.y ... 到下一个 ### 或 ## ---
    for cm in re.finditer(r"^###\s+(N-\d+(?:\.\d+)*)\b(.*?)(?=^###\s|^##\s|\Z)", md, re.S | re.M):
        cid, cbody = cm.group(1), cm.group(2).strip()
        for n in nodes:
            if n["id"] == cid:
                n["card"] = cbody[:1200]  # 卡片截断, 防 prompt 过长
                break
    return nodes


def render_model_nodes(d):
    """sm-* 状态机 run 有结构化 nodes；ablation_harness 裸臂只有 output_text（纯文本兜底）。"""
    if "nodes" in d:
        lines = [f"题面: {d.get('question','')}"]
        for n in d["nodes"]:
            lines.append(f"{n['id']} | L{n.get('level')} | {n.get('claim')} | src={n.get('source')}")
        return "\n".join(lines)
    return f"题面: {d.get('question', d.get('qid',''))}\n【模型输出（纯文本, 未结构化）】\n{d.get('output_text','')}"


NODE_PROMPT = """你是严格的学术评审。判断【gold 节点】的核心主张是否被【模型输出节点树】覆盖。

【本次判定的口径（重要）】
本判定衡量的是**分解覆盖**：模型的分解树是否识别了这个因子，并实质刻画了它的角色/机制/在分解中的位置。
**不要求**模型给出实测数值或测量方法——那是"测量完备"，不是本判定对象。
**点名不算覆盖**：仅出现术语而无实质内容（机制/角色/方向）= 未覆盖。
**方向一致性必须**：数值方向相反、结论与 gold 核心主张矛盾（包括与 gold 卡片中标注的已核验事实矛盾）= 未覆盖，并在 reason 中指出矛盾。

【gold 节点 {gid}（{kind}）】
{label}
因子定义参考（gold 卡片, 仅用于理解该因子是什么, 其中的"完成判据"是测量操作标准, 不作为覆盖标准）:
{card}

【模型输出节点树】
{model}

【判定标准】
覆盖 = 模型输出中存在节点实质表达了该 gold 因子的核心主张（识别因子 + 刻画其角色/机制/位置, 不要求措辞相同, 不要求数值），
且方向/结论一致。split 节点: 其核心主张 = 该分支的分解逻辑/公式（不是子节点们的集合）。

只输出一个 JSON 对象:
{{"hit": true/false, "matched_node_id": "<覆盖它的模型节点 id, 未覆盖填 null>", "reason": "<≤40字判定理由, 必须指明匹配到哪个模型节点及为何一致/不一致; 若因事实矛盾判 miss 须点明矛盾>"}}
"""


# ── 检索式判分 (2026-12-15, dilution 修复) ──────────────────────────────
# 动机: 全量模型树 (400-1100 节点) 平铺进 prompt → judge 注意力稀释 (实测:
# 1118 节点合并工件 43 < 320 节点单跑 44; 760 节点 6-pool 42 < 3-pool 47) +
# thinking 模型在长上下文下烧光 max_tokens → JSON 截断 JUDGE_ERROR。
# 标准做法 (RAG 式评测): 每个 gold 节点只把 top-K 语义最相关的模型节点放进 prompt。
# 无泄漏: 检索只选模型节点, 不造节点; 模型真没覆盖 → 检索不到 → 判官照样判 miss。
def _char_grams(text, n=3):
    t = re.sub(r"\s+", "", text.lower())
    return {t[i:i+n] for i in range(max(0, len(t)-n+1))}


def retrieve_topk(gold_label, gold_card, nodes, k=24):
    """按 char-3gram Jaccard 相似度取 top-K 模型节点 (无外部依赖)。"""
    gset = _char_grams(gold_label + " " + (gold_card or ""))
    if not gset:
        return nodes[:k]
    scored = []
    for n in nodes:
        mset = _char_grams(n.get("claim", ""))
        if not mset:
            continue
        inter = len(gset & mset)
        if inter == 0:
            continue
        scored.append((inter / len(gset | mset), n))
    scored.sort(key=lambda x: -x[0])
    return [n for _, n in scored[:k]]


def judge_call(prompt, tries=3, url=None, model=None):
    # 2026-12-09: url/model 可注入 —— 异族判官交叉验证（qwen4-35b-a3b @8000 omlx）。
    # 默认仍是同族 27b @8787，向后兼容既有 run。
    u = url or JUDGE_URL
    m = model or MODEL
    payload = json.dumps({
        "model": m,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
    }).encode("utf-8")
    last_err = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(u, data=payload, headers={"Content-Type": "application/json"})
            with _NO_PROXY_OPENER.open(req, timeout=300) as r:
                d = json.loads(r.read().decode("utf-8"))
            msg = d["choices"][0]["message"]
            return (msg.get("content") or "") or (msg.get("reasoning") or "")
        except Exception as e:
            last_err = e
            print(f"  [pernode] attempt {attempt+1} failed: {e}; retry 5s", flush=True)
            time.sleep(5)
    raise RuntimeError(f"judge failed after {tries}: {last_err}")


def parse_verdict(text):
    m = re.search(r"\{.*?\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in verdict: {text[:200]!r}")
    o = json.loads(m.group(0))
    return {"hit": bool(o.get("hit")),
            "matched_node_id": o.get("matched_node_id"),
            "reason": (o.get("reason") or "").strip()}


# ── 定义对齐层 (P4, usage-gap-sweep T4) ──────────────────────────────
# 覆盖判定之后追加: 对 hit 节点检查 gold 与 model 是否用同一组变量。
# 动机: LLM judge 判"覆盖"只看主题匹配, 不看变量是否同名/同义。
# 例: gold "cost_per_hour = depreciation + electricity" vs model
#     "cost_per_hour = rental_price / h" → 覆盖=是, 对齐=否。
ALIGN_PROMPT = """你是变量对齐裁判。判断 gold 因子定义与匹配的模型节点是否使用**同一组变量**表示同一物理量。

Gold 因子: {gid} — {label}
Gold 定义: {card}
匹配的模型节点 ({mid}): {mclaim}

检查要点:
- 同一变量名或公认同义词 → aligned
- 不同变量表示同一物理量但定义不同 (如 rental_price vs purchase_price_amortized) → misaligned
- 模型多了 gold 没有的变量 → 记录但不一定 misaligned
- 模型缺少 gold 必需的变量 → misaligned

只输出 JSON:
{{"aligned": 0 或 1, "mismatches": ["<var>: gold=<X>, model=<Y>", ...], "why": "<≤30字>"}}"""


def align_check(gid, label, card, mid, mclaim, url=None, model=None):
    """对一对匹配的 (gold, model) 节点跑对齐检查。"""
    prompt = ALIGN_PROMPT.format(gid=gid, label=label,
                                 card=card or "(无独立卡片)",
                                 mid=mid, mclaim=mclaim)
    try:
        txt = judge_call(prompt, url=url, model=model)
        m = re.search(r"\{.*?\}", txt, re.S)
        if not m:
            return {"aligned": -1, "mismatches": [], "why": "PARSE_FAIL"}
        o = json.loads(m.group(0))
        return {"aligned": int(o.get("aligned", -1)),
                "mismatches": o.get("mismatches", []),
                "why": (o.get("why") or "").strip()[:50]}
    except Exception as e:
        return {"aligned": -1, "mismatches": [], "why": f"ERR:{type(e).__name__}"}


def score(run_fp, out_fp, gold_md=GOLD_TREE_MD, sleep_s=1.0, judge_url=None, judge_model=None, mech=False, align=False, retrieve_k=0):
    d = json.load(open(run_fp, encoding="utf-8"))
    gold_nodes = parse_gold_nodes(gold_md)
    # 2026-12-03 测量效度修复: r1/r2 跨轮判分 gold 集合 37→44 漂移且无迹可查
    # (判分输出不记录所用尺子)。落盘 gold 路径+sha256+节点数, 跨 run 比较前先对指纹。
    import hashlib
    _gh = hashlib.sha256(open(gold_md, "rb").read()).hexdigest()[:16]
    model = render_model_nodes(d)
    n_model = d.get('n_nodes', len(d.get('nodes', [])) or 1)
    # P3 落地（2026-12-11, usage-gap-sweep）: 机械谓词层前置短路。
    # HIT → 直接判覆盖免 LLM（精度 0.928, 24 run 对账 500 判定, 详见 mech-vs-llm-accuracy.json）;
    # MISS → 照旧走 LLM（分歧 79% 在召回侧, 机械漏了 LLM 还能捞）。默认关, 不动现有判分口径。
    mech_pred = {}
    if mech:
        from mech_predicate_layer import evaluate_run
        _m = evaluate_run(run_fp)
        mech_pred = {gid: p for gid, p in _m["predicates"].items() if p["verdict"] == "HIT"}
        print(f"[pernode] mech 层: {len(mech_pred)}/{_m['n_predicates']} 谓词 HIT (structured={_m['structured']}), 短路免 LLM", flush=True)
    print(f"[pernode] run={os.path.basename(run_fp)} n_gold={len(gold_nodes)} "
          f"n_model={n_model} {'(plain-text fallback)' if 'nodes' not in d else ''} {time.strftime('%H:%M:%S')}", flush=True)
    results = []
    t0 = time.time()
    n_shortcut = 0
    for i, g in enumerate(gold_nodes):
        mp = mech_pred.get(g["id"])
        if mp is not None:
            v = {"hit": True, "matched_node_id": None,
                 "reason": f"MECH_SHORTCUT: 谓词'{mp['desc']}'命中 ({mp['via']}): {mp['evidence'][:80]}"}
            n_shortcut += 1
            results.append({"gold_id": g["id"], "kind": g["kind"], **v})
            print(f"  [{i+1}/{len(gold_nodes)}] ✓ {g['id']} MECH :: {mp['desc']}", flush=True)
            continue
        if retrieve_k > 0 and "nodes" in d:
            topk = retrieve_topk(g["label"], g["card"], d["nodes"], k=retrieve_k)
            model_sub = "题面: " + d.get("question", "") + "\n" + "\n".join(
                f"{n['id']} | L{n.get('level')} | {n.get('claim')} | src={n.get('source')}"
                for n in topk)
            model_sub += f"\n（注: 以上为该 gold 节点语义最相关的 {len(topk)} 个模型节点, 取自全树 {len(d['nodes'])} 节点）"
        else:
            model_sub = model
        prompt = NODE_PROMPT.format(gid=g["id"], kind=g["kind"], label=g["label"],
                                    card=g["card"] or "（无独立卡片, 以树内标注为准）", model=model_sub)
        v = None
        for p_attempt in range(3):  # 2026-12-01: JSON 解析失败曾无重试直接计 miss (Q1 2/20=10% 污染); 解析层重试 3 次
            try:
                v = parse_verdict(judge_call(prompt, url=judge_url, model=judge_model))
                break
            except Exception as e:
                if p_attempt == 2:
                    v = {"hit": False, "matched_node_id": None, "reason": f"JUDGE_ERROR: {e}"}
                else:
                    print(f"    parse fail ({e.__class__.__name__}), retry {p_attempt+1}", flush=True)
                    time.sleep(3)
        assert v is not None, "judge retry loop exited without verdict"
        # P4 对齐层: 仅对 hit 节点追加一次对齐检查 (miss 无从对齐)
        if align and v["hit"] and v.get("matched_node_id"):
            mn = next((n for n in d.get("nodes", []) if n.get("id") == v["matched_node_id"]), None)
            a = align_check(g["id"], g["label"], g["card"], v["matched_node_id"],
                            mn.get("claim", "") if mn else "(节点未找到)",
                            url=judge_url, model=judge_model)
            v["alignment"] = a
            mark_a = "✓" if a["aligned"] == 1 else ("?" if a["aligned"] == -1 else "✗")
            print(f"      [align] {mark_a} {g['id']} vs {v['matched_node_id']} :: {a['why'][:40]} "
                  f"{'mismatch=' + ';'.join(a['mismatches'][:3]) if a['mismatches'] else ''}", flush=True)
            time.sleep(sleep_s)
        results.append({"gold_id": g["id"], "kind": g["kind"], **v})
        mark = "✓" if v["hit"] else "✗"
        print(f"  [{i+1}/{len(gold_nodes)}] {mark} {g['id']} {v['matched_node_id'] or '-'} :: {v['reason'][:60]}", flush=True)
        time.sleep(sleep_s)
    n_hit = sum(1 for r in results if r["hit"])
    # P4 对齐层汇总: 只对带 alignment 字段的 verdict 统计 (mech 短路节点无对齐检查)
    al = [r["alignment"] for r in results if "alignment" in r]
    n_aligned = sum(1 for a in al if a["aligned"] == 1)
    n_mis = sum(1 for a in al if a["aligned"] == 0)
    n_unk = sum(1 for a in al if a["aligned"] == -1)
    out = {
        "run": os.path.basename(run_fp), "qid": d.get("qid"), "arm": d.get("arm"),
        "judge": MODEL, "mode": "per-node-independent", "temperature": 0,
        "mech_shortcut": mech, "n_mech_shortcut": n_shortcut if mech else 0,
        "align_check": align,
        "alignment": ({"n_checked": len(al), "n_aligned": n_aligned, "n_misaligned": n_mis,
                       "n_unknown": n_unk,
                       "acc": round(n_aligned / len(al), 4) if al else None,
                       "mismatches": [m for a in al for m in a.get("mismatches", [])]}
                      if align else None),
        "n_gold": len(gold_nodes), "n_hit": n_hit,
        "coverage": round(n_hit / len(gold_nodes), 4),
        "gold_fingerprint": {"path": gold_md, "sha256_16": _gh, "n_parsed": len(gold_nodes)},
        "verdicts": results,
        "judge_wall_sec": round(time.time() - t0, 1),
        "judged_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[pernode] {os.path.basename(run_fp)}: {n_hit}/{len(gold_nodes)}={out['coverage']} "
          f"({out['judge_wall_sec']}s) → {out_fp}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--gold", default=GOLD_TREE_MD)
    ap.add_argument("--sleep", type=float, default=1.0)
    # 2026-12-09: 异族判官参数（默认同族 27b @8787 不变）
    ap.add_argument("--judge-url", default=None, help="覆盖判官 endpoint（如 http://localhost:8000/v1/chat/completions）")
    ap.add_argument("--judge-model", default=None, help="覆盖判官 model id（如 Qwen4-35B-A3B-oQ4e-mtp）")
    ap.add_argument("--mech", action="store_true",
                    help="P3 落地(2026-12-11): 机械谓词层前置短路, HIT 免 LLM 调用。默认关。")
    ap.add_argument("--align", action="store_true",
                    help="P4 落地(usage-gap-sweep T4): 定义对齐层, 对 hit 节点追加变量对齐检查。默认关。")
    ap.add_argument("--retrieve-k", type=int, default=0,
                    help="检索式判分: 每个 gold 节点只把 top-K 语义相关模型节点放进 prompt (0=全量, 默认)。")
    a = ap.parse_args()
    score(a.run, a.out, a.gold, a.sleep, judge_url=a.judge_url, judge_model=a.judge_model,
          mech=a.mech, align=a.align, retrieve_k=a.retrieve_k)


if __name__ == "__main__":
    main()
