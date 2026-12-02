#!/usr/bin/env python3
"""G13 gold node coverage 判分（通用版, 参数化）——R4 主验收指标。

背景（decomposition.md §17「R4 验收指标修正（G13）」）: D 的验收标准是"到/超 gold"，
但 S3+C3 提升（rubric 维度分）与 gold 节点覆盖不等价。本脚本度量 gold node coverage：
judge 对【模型输出节点树】vs【gold 标准答案树】逐节点语义匹配（覆盖 = gold 节点核心主张
在模型输出有对应节点且数值/方向一致），输出 covered_nodes[] + coverage + landmarks + bonus_nodes。

judge 调用模式照抄 score_q3_bare.py: localhost:8787, qwen3.8-27b-mtp, temperature=0,
max_tokens=8000（比 bare 的 4000 上调: gold-coverage prompt 更长, thinking 模型需更多预算才出得了
JSON, 冒烟实证 4000 会截断）, 失败重试 2 次（共 3 次尝试）。同族判官, 分数仅相对有效。

参数化（四项均可 CLI 覆盖, --qid 给预设默认值）:
  - qid 前缀        --qid {q2,q3}（选预设）或 --qid-label 自定义
  - gold 树路径      --gold <tree.md>
  - 输出 json        --out <out.json>
  - 标志性节点清单    --landmarks-json <l.json>  或 用 --qid 预设内置清单

预设（gold 节点总数按 G13 预注册固定: Q2=24, Q3=25, 不自动解析树——树图含 split 内部节点,
自动计数会与预注册分母不符）:
  Q2 到 gold 判据: coverage ≥ 19/24 且 3 个标志性节点全覆盖
  Q3 到 gold 判据: coverage ≥ 20/25 且 3 个标志性节点全覆盖
  超 gold: 到 gold + bonus_nodes（gold 未列的有效新增节点）≥ 2

用法:
  python3 score_gold_coverage.py --qid q2 --run sm-q2-closure-r1.json
  python3 score_gold_coverage.py --qid q3 --run sm-q3-closure-r1.json --out score-q3-closure-r1-goldcov.json
  # 完全自定义:
  python3 score_gold_coverage.py --qid-label foo --gold <tree.md> --gold-total 25 \\
      --landmarks-json <l.json> --run <sm.json> --out <out.json>
"""
import argparse, json, os, re, sys, time, urllib.request

WS = "/Users/a1-6/Desktop/workspace"
BASE = os.path.dirname(os.path.abspath(__file__))
JUDGE_URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
# 注: 任务书写 max_tokens 4000, 但 gold-coverage prompt 比 rubric prompt 长得多
# (gold 树全文 + 模型输出节点树 + 详细判定规则), thinking 模型 CoT 更长, 4000 会在
# 出 JSON 前被截断(冒烟实证: 21:14 截断在思考中段, 无 JSON)。提到 8000 给足思考+JSON 空间。
# 调用模式(端点/模型/temp=0/重试)与 score_q3_bare.py 一致, 仅 max_tokens 上调。
MAX_TOKENS = 16000  # baseline 补跑: q2 24节点gold+40节点模型树, thinking 链 >8000 截断(21:22 实证), 上调


# ---- 预设: gold 路径 / 节点总数(G13 预注册固定) / 标志性节点清单 / 到 gold 阈值 ----
PRESETS = {
    "q2": {
        "label": "q2",
        "gold": f"{WS}/projects/decomp/bench/gold-model-selection/tree.md",
        "gold_total": 24,          # G13: Q2 gold 24 节点
        "to_gold_n": 19,           # G13: coverage ≥ 19/24
        "super_gold_bonus_min": 2,
        # Q2 三个最决定性节点（依据 gold-model-selection/tree.md §6 推荐方案的三大支柱）:
        #  ① N-1.2 transfer(B1) —— gold 明言"B1 是本题最值得看的黑盒""模型选型的第一瓶颈不是
        #     模型, 是你自己没测 benchmark→任务的迁移系数"; 1 天能测的 transfer 造成排名翻转。
        #  ② N-2.3 breakeven u(B3, SHARED) —— gold 明言"u 是本题真正的决策变量""u 测不清之前,
        #     '选哪个模型'和'怎么部署'是同一个问题"; 决定 API/自部署翻转。
        #  ③ N-4.2 许可证一票否决 —— gold 明言"一票否决项""许可证一票否决先行"; 私有化商用部署
        #     下非商用许可直接划掉候选, 是排名前的硬约束门。
        # 三者分别对应推荐方案的: 先测 transfer / 许可证先行 / API-自部署由 u 决定。
        "landmarks": {
            "transfer_B1_N-1.2": "基准→任务迁移系数 transfer（gold N-1.2, 黑盒 B1）：模型输出须识别出 benchmark 分数不能直接当任务接受率、需自测迁移系数这一黑盒，且它是排序级分歧/排名翻转的来源。",
            "breakeven_u_B3_N-2.3": "API/自部署 breakeven 利用率 u（gold N-2.3, 黑盒 B3, SHARED 参数）：模型输出须识别出 u 是真正的决策变量、决定走 API 还是自部署、u 测不清前'选哪个模型'与'怎么部署'是同一个问题。",
            "license_one_veto_N-4.2": "许可证一票否决（gold N-4.2）：模型输出须识别出私有化商用部署下限制性/非商用许可证直接划掉候选，作为进入排名前的硬约束门。",
        },
    },
    "q3": {
        "label": "q3",
        "gold": f"{WS}/projects/decomp/bench/gold-inference-infra/tree.md",
        "gold_total": 30,          # v3 gold (2026-12-01): 25 节点 + N-7 微架构分支(1 split + 4 leaf)
        "to_gold_n": 24,           # 80% 线（沿用 v1 的 20/25 比例）
        "super_gold_bonus_min": 2,
        # Q3 标志性节点（v3, 2026-12-01 更新: 旧 3 个 G13 预注册 + 新增 ④ 微架构天花板）:
        #  ① N-2.3/N-3.2 耦合 n=min(n_mem, n_slo) —— gold §5 标志性耦合, 框架题灵魂。
        #  ② N-2.1/N-2.2 SLO 达标判断（TTFT/TPOT p99）—— 全靠题面给定 SLO 才能填。
        #  ③ §6 负载画像第一变量 —— gold 推荐方案核心结论: 第一变量是负载画像(并发数+序列长分布)。
        #  ④ N-7 微架构天花板（D 2026-12-01 要求加入）—— 硬件物理极限 vs 框架工程差异。
        "landmarks": {
            "n_min_coupling_N-2.3_N-3.2": "并发数双约束耦合 n=min(n_mem, n_slo)（gold N-2.3 延迟允许上限 + N-3.2 显存最大并发）：模型输出须识别出最终并发由显存装得下(n_mem)与延迟允许(n_slo)两者的短板(min)共同决定，而非只看其一。",
            "slo_attainment_N-2.1_N-2.2": "SLO 达标判断（gold N-2.1 TTFT p99 + N-2.2 TPOT p99）：模型输出须把 TTFT/TPOT 的 p99 是否达 SLO（<2s / <60ms）作为可行域约束来评估，而非只谈平均/理想吞吐。",
            "load_profile_first_var_S6": "负载画像第一变量（gold §6 推荐方案核心结论）：模型输出须识别出框架选型的第一变量是负载画像（并发数 + 序列长分布），没测自己的负载并发分布前'vLLM 比 transformers 快 N 倍'没有决策意义。",
            "microarch_ceiling_N-7": "微架构物理天花板（gold N-7 分支）：模型输出须识别出吞吐的上限由硬件物理属性决定（decode 带宽受限 Roofline / prefill 算力受限 TC 峰值 / 量化改变带宽-质量权衡 / 多卡 PCIe 通信折减），框架间差异只是'离天花板多近'（η），而非天花板本身。",
        },
    },
}


def render_nodes(d):
    """渲染模型输出节点树为 markdown（与 score_q3_bare.py 同口径: id | level | claim | source | status）。"""
    lines = [f"# 模型输出 ({d['qid']}, arm={d.get('arm','?')}, n_nodes={d['n_nodes']}, "
             f"wall_sec={d.get('wall_sec','?')}, final_state={d.get('final_state','?')})",
             f"题面: {d.get('question','')}", "", "节点列表 (id | level | claim | source | status):"]
    for n in d["nodes"]:
        lines.append(f"{n['id']} | {n.get('level')} | {n.get('claim')} | {n.get('source')} | {n.get('status')}")
    return "\n".join(lines)


def build_prompt(gold, gold_total, landmarks, rendered):
    lm_block = "\n".join(f"  - {name}: {desc}" for name, desc in landmarks.items())
    return f"""你是严格的学术评审，任务是度量【模型输出】对【gold 标准答案树】的节点覆盖度（gold node coverage）。

【gold 标准答案树（共 {gold_total} 个节点, 覆盖分母 = {gold_total}）】
{gold}

【模型输出（节点树）】
{rendered}

【判定规则】
1. 逐节点语义匹配：对 gold 树的每个节点，判断其【核心主张】是否在模型输出中有对应节点，且数值/方向一致。
   覆盖 = 核心主张被表达（不要求措辞相同）；但数值/方向/结论必须一致——方向相反、仅定性提及而无实质内容、
   或未表达 = 未覆盖。
2. 内部思考时【不要】逐节点罗列 gold 树的全部节点（太耗 token）；只需心里过一遍，直接给出最终 JSON。
   思考控制在 1500 字以内，把 token 预算留给 JSON 输出。
3. covered_nodes: 列出所有被覆盖的 gold 节点，每项 {{"gold_id":"<gold 节点编号, 如 N-2.3>",
   "matched_node_id":"<模型输出节点 id, 如 N12>", "confidence":"high/medium/low"}}。
   只列被覆盖的节点；未覆盖的不列。
4. coverage: 你估计的被覆盖 gold 节点数 / {gold_total}（小数）。coverage 最终以我按 covered_nodes 计数为准，你给的值供核对。
5. landmarks: 对下面每个标志性节点组判断模型输出是否覆盖（true/false），并简述依据（≤20 字）:
{lm_block}
6. bonus_nodes: 列出模型输出中 gold 树【未列出】但对决策有贡献、非冗余、非错误的新增节点，
   每项 {{"claim":"<该节点主张>", "why_valid":"<为何有效>"}}。gold 已列的不要算 bonus。

只输出一个 JSON 对象，不要任何其他文字，格式：
{{"covered_nodes":[{{"gold_id":"...","matched_node_id":"...","confidence":"high"}}],
"coverage":0.0,
"landmarks":{{"<name>":false}},
"bonus_nodes":[{{"claim":"...","why_valid":"..."}}]}}
"""


def judge_call(prompt, tries=3):
    """照抄 score_q3_bare.py 调用模式: localhost:8787, temp=0, max_tokens=MAX_TOKENS(8000), 重试。"""
    payload = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
    }).encode("utf-8")
    last_err = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(JUDGE_URL, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                d = json.loads(r.read().decode("utf-8"))
            msg = d["choices"][0]["message"]
            content = msg.get("content") or ""
            reasoning = msg.get("reasoning") or ""
            return (content if content.strip() else reasoning), d
        except Exception as e:
            last_err = e
            print(f"  [judge] attempt {attempt+1} failed: {e}; retry in 5s", flush=True)
            time.sleep(5)
    raise RuntimeError(f"judge failed after {tries} attempts: {last_err}")


def parse_judge_json(text):
    """从 judge 输出抽 JSON 对象。容错: 剥 markdown fence / 前后杂文, 抓第一个完整 JSON 对象。"""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON object in judge output: {text[:300]}")
    return json.loads(m.group(0))


def score(run_fp, preset, out_fp, gold_override=None, landmarks_override=None,
          gold_total_override=None, label_override=None):
    d = json.load(open(run_fp, encoding="utf-8"))
    gold_path = gold_override or preset["gold"]
    gold = open(gold_path, encoding="utf-8").read().strip()
    landmarks = landmarks_override or preset["landmarks"]
    gold_total = gold_total_override or preset["gold_total"]
    label = label_override or preset["label"]
    to_gold_n = preset["to_gold_n"]
    bonus_min = preset["super_gold_bonus_min"]

    rendered = render_nodes(d)
    prompt = build_prompt(gold, gold_total, landmarks, rendered)
    print(f"[goldcov] {label} run={os.path.basename(run_fp)} gold={os.path.basename(gold_path)} "
          f"gold_total={gold_total} n_model_nodes={d['n_nodes']} {time.strftime('%H:%M:%S')}", flush=True)
    t0 = time.time()
    text, raw = judge_call(prompt)
    obj = parse_judge_json(text)

    covered = obj.get("covered_nodes") or []
    # 加固: judge 可能返回重复 gold_id（R6 B r1 首判 30 条仅 9 个唯一 gold_id → 30/24=1.25 伪影）
    # ① 按 gold_id 去重（保留每个 gold_id 第一条）② n_covered 封顶 gold_total，保证 coverage ≤ 1.0
    n_covered_raw = len(covered)
    seen = set(); deduped = []
    for c in covered:
        gid = c.get("gold_id")
        if gid in seen: continue
        seen.add(gid); deduped.append(c)
    covered = deduped
    n_covered = min(len(covered), gold_total)
    n_covered_dup_removed = n_covered_raw - len(covered)
    coverage = round(n_covered / gold_total, 4)
    lm = obj.get("landmarks") or {}
    lm_covered = sum(1 for v in lm.values() if v is True)
    lm_total = len(landmarks)
    bonus = obj.get("bonus_nodes") or []

    to_gold = (coverage >= to_gold_n / gold_total) and (lm_covered == lm_total)
    super_gold = to_gold and (len(bonus) >= bonus_min)

    out = {
        "qid": label,
        "run": os.path.basename(run_fp),
        "arm": d.get("arm"),
        "gold": os.path.basename(gold_path),
        "gold_total": gold_total,
        "n_model_nodes": d["n_nodes"],
        "covered_nodes": covered,
        "coverage": coverage,
        "coverage_n": n_covered,
        "n_covered_raw": n_covered_raw,
        "n_covered_dup_removed": n_covered_dup_removed,
        "coverage_estimate_from_judge": obj.get("coverage"),
        "landmarks": {name: (lm.get(name) is True) for name in landmarks},
        "landmarks_covered": lm_covered,
        "landmarks_total": lm_total,
        "bonus_nodes": bonus,
        "verdict": {
            "to_gold": to_gold,
            "super_gold": super_gold,
            "to_gold_rule": f"coverage ≥ {to_gold_n}/{gold_total} 且 {lm_total} 个标志性节点全覆盖",
            "super_gold_rule": f"到 gold + bonus_nodes ≥ {bonus_min}",
        },
        "judge": MODEL,
        "judge_wall_sec": round(time.time() - t0, 1),
        "judged_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": "同族判官, 仅相对有效; G13 主验收指标 = gold node coverage",
    }
    json.dump(out, open(out_fp, "w"), ensure_ascii=False, indent=1)
    print(f"[goldcov] {label}: coverage={n_covered}/{gold_total}={coverage} "
          f"landmarks={lm_covered}/{lm_total} bonus={len(bonus)} "
          f"to_gold={to_gold} super_gold={super_gold} {time.strftime('%H:%M:%S')}", flush=True)
    print(f"[written] {out_fp}", flush=True)
    return out


def main():
    ap = argparse.ArgumentParser(description="G13 gold node coverage 判分（参数化）")
    ap.add_argument("--qid", choices=list(PRESETS.keys()), help="选预设（q2/q3）")
    ap.add_argument("--qid-label", help="自定义 qid 标签（不用预设时必填）")
    ap.add_argument("--run", required=True, help="模型输出 sm-*.json 路径")
    ap.add_argument("--gold", help="gold 树路径（覆盖预设）")
    ap.add_argument("--gold-total", type=int, help="gold 节点总数（覆盖预设, 即覆盖分母）")
    ap.add_argument("--landmarks-json", help="标志性节点清单 JSON（{name: desc}, 覆盖预设）")
    ap.add_argument("--out", help="输出 json 路径（默认: <run 名去 sm->-goldcov.json）")
    args = ap.parse_args()

    if args.qid:
        preset = dict(PRESETS[args.qid])
    elif args.qid_label:
        preset = {"label": args.qid_label, "gold": None, "gold_total": 25,
                  "to_gold_n": 20, "super_gold_bonus_min": 2, "landmarks": {}}
        if not args.gold:
            ap.error("--qid-label 自定义模式须提供 --gold")
        if not args.landmarks_json:
            ap.error("--qid-label 自定义模式须提供 --landmarks-json")
    else:
        ap.error("须提供 --qid {q2,q3} 或 --qid-label")

    if args.landmarks_json:
        preset["landmarks"] = json.load(open(args.landmarks_json, encoding="utf-8"))
    if args.gold_total:
        preset["gold_total"] = args.gold_total

    out_fp = args.out
    if not out_fp:
        stem = os.path.splitext(os.path.basename(args.run))[0]  # sm-q2-closure-r1
        out_fp = os.path.join(BASE, f"{stem}-goldcov.json")

    score(args.run, preset, out_fp,
          gold_override=args.gold,
          landmarks_override=None,
          gold_total_override=None,
          label_override=args.qid_label)


if __name__ == "__main__":
    main()
