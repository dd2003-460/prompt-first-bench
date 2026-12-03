#!/usr/bin/env python3
"""Q9 预算扫描 per-node 重判（T18, 2026-12-03）。

动机: inst-v2 批量判官（5 叶/批, 一次塞入 run 全文）受 32K 输入上限/长度偏倚影响
（G6 截断对照已实锤: 49k→6.6k 截断使 coverage 0.667→0.476）。本脚本换仪器:
每个 gold 叶 × 每个 run 一次独立小调用（per-node 判分范式, 仿
experiments/stage-ablation/oood-probe/score_per_node_judge.py），输出
{hit, matched_node_id, reason}。零新 rollout, 只重判已存输出。

gold 口径: 与 inst-v2 完全相同 = data/gold-q9-units.json 的 21 个 leaf（J1-J21,
inst_v2_judge.py 的 GOLD 常量所指文件）。换 gold = 换口径, 故不动。

并发纪律（硬约束）: 8787 上另有 T17 全量 run 在跑 → 串行 concurrency=1 +
每次调用间隔 2s。checkpoint 每 50 次调用落盘, 断点续跑（已判 (run,jid) 跳过）。

截断: run 全文 = 节点 claim+evidence 拼接（带节点 id, 便于 matched_node_id）。
超 30K 字符截到 30K（meta 里记录原长/保留比例, 回执披露）。

用法:
  setsid nohup python3 q9-pernode-rescan.py >> q9-pernode-rescan.log 2>&1 &
  echo $! > q9-pernode-rescan.pid
"""
import json, os, re, time, urllib.request

# 2026-12-01 实证: urllib 默认读 macOS 系统代理（ClashX 7890）, localhost 请求被
# 转发后挂起。显式 no-proxy opener 绕过（score_per_node_judge.py 同款坑, 必须保留）。
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

BASE = os.path.dirname(os.path.abspath(__file__))          # data/q9-budget-scan
GOLD = os.path.join(BASE, "..", "gold-q9-units.json")      # 与 inst-v2 同 gold
CKPT = os.path.join(BASE, "q9-pernode-rescan-checkpoint.json")
SUMMARY = os.path.join(BASE, "q9-pernode-rescan-summary-20261203.json")
LOG = os.path.join(BASE, "q9-pernode-rescan.log")

JUDGE_URL = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_TOKENS = 4000      # thinking 模型: thinking + 短 JSON; 2000 实测截断 thinking
TEMPERATURE = 0
SLEEP_BETWEEN = 2.0    # 并发纪律: 不抢 T17 吞吐
TEXT_LIMIT = 30000     # run 全文截断阈值（字符）
CKPT_EVERY = 10        # 每 10 次调用落一次 checkpoint（抗进程被 kill 丢进度; 原 50）


def load_gold():
    g = json.load(open(GOLD, encoding="utf-8"))
    leaves = [u for u in g["units"] if u.get("j_id")]
    assert len(leaves) == 21, f"gold 叶数异常: {len(leaves)}"
    return [{"jid": u["j_id"], "unit_id": u["unit_id"], "kind": u.get("kind", "leaf"),
             "text": (u.get("text") or "").strip()} for u in leaves]


def find_runs():
    """12 run: 50/100/150/300 × r1-r3（以实际 ls 为准, 缺档 assert 报错）。"""
    runs = {}
    for b in (50, 100, 150, 300):
        for r in (1, 2, 3):
            hits = sorted(f for f in os.listdir(BASE)
                          if re.match(rf"q9-{b}-r{r}-2026.*\.json$", f))
            assert len(hits) == 1, f"run 定位失败 q9-{b}-r{r}: {hits}"
            runs[f"main-{b}-r{r}"] = hits[0]
    return runs


def render_run_text(d):
    """节点 claim+evidence 拼接（带 id/level, 供 matched_node_id 定位）。"""
    lines = []
    for n in d.get("nodes", []):
        line = f"{n.get('id','?')} | L{n.get('level','?')} | {n.get('claim','')}"
        ev = (n.get("evidence") or "").strip()
        if ev:
            line += f"\n  证据: {ev}"
        lines.append(line)
    return "\n".join(lines)


NODE_PROMPT = """你是严格的学术评审。判断【gold 知识点叶】的核心主张是否被【模型研究输出】实质覆盖。

【本次判定的口径（重要）】
本判定衡量的是**分解覆盖**：模型的研究输出是否识别了这个知识点，并实质刻画了它的角色/机制/在分解中的位置。
**不要求**模型给出实测数值或测量方法——那是"测量完备"，不是本判定对象。
**点名不算覆盖**：仅出现术语而无实质内容（机制/角色/方向）= 未覆盖。
**方向一致性必须**：数值方向相反、结论与 gold 核心主张矛盾 = 未覆盖，并在 reason 中指出矛盾。

【gold 知识点叶 {jid}（{kind}）】
{text}

【模型研究输出（节点树, 节点 id | 层级 | claim [+证据]）】
{model}

【判定标准】
覆盖 = 模型输出中存在节点实质表达了该 gold 叶的核心主张（识别该知识点 + 刻画其角色/机制/位置,
不要求措辞相同, 不要求数值），且方向/结论一致。

只输出一个 JSON 对象:
{{"hit": true/false, "matched_node_id": "<覆盖它的模型节点 id, 未覆盖填 null>", "reason": "<≤40字判定理由, 必须指明匹配到哪个模型节点及为何一致/不一致; 若因事实矛盾判 miss 须点明矛盾>"}}
"""


def judge_call(prompt, tries=3):
    payload = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
    }).encode("utf-8")
    last_err = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(JUDGE_URL, data=payload,
                                         headers={"Content-Type": "application/json"})
            with _NO_PROXY_OPENER.open(req, timeout=300) as r:
                d = json.loads(r.read().decode("utf-8"))
            msg = d["choices"][0]["message"]
            return (msg.get("content") or "") or (msg.get("reasoning") or "")
        except Exception as e:
            last_err = e
            print(f"    [call] attempt {attempt+1} failed: {e}; retry 5s", flush=True)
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


def load_ckpt():
    if os.path.exists(CKPT):
        d = json.load(open(CKPT, encoding="utf-8"))
        return d.get("completed", {}), d.get("meta", {})
    return {}, {}


def save_ckpt(completed, meta, n_calls):
    tmp = CKPT + ".tmp"
    json.dump({"completed": completed, "meta": meta, "n_calls": n_calls,
               "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
              open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, CKPT)


def main():
    # 批处理上限: BATCH_SIZE 环境变量(次判分调用后干净退出, 走末尾 save_ckpt)。
    # 用途: 前台 terminal(timeout=600) 分批跑, 避免长跑后台进程被会话回收杀在半途
    # (2026-12-03 实证: 后台/setsid/监督器/launchd 四条路全被杀, 前台分批=工具生命周期内解法)。
    batch_limit = int(os.environ.get("BATCH_SIZE", "0"))
    # stdout 安全化: 若 stdout 非 tty（含 gateway external-supervisor 复活时剥离
    # shell 重定向导致的 PIPE 无读者），直接把 stdout 指向 log 文件，避免 print
    # 写满 PIPE 阻塞（2026-12-03 实证: 孤儿进程 stdout=PIPE 卡死 %cpu=0）。
    import sys
    if not sys.stdout.isatty():
        try:
            sys.stdout = open(LOG, "a", buffering=1)
        except Exception:
            pass
    gold = load_gold()
    runs = find_runs()
    completed, meta = load_ckpt()
    n_calls = 0
    t0 = time.time()
    print(f"[rescan] start {time.strftime('%H:%M:%S')} n_runs={len(runs)} "
          f"n_gold={len(gold)} already_done={len(completed)}", flush=True)

    for tag, fn in runs.items():
        if batch_limit and n_calls >= batch_limit:
            break
        d = json.load(open(os.path.join(BASE, fn), encoding="utf-8"))
        full = render_run_text(d)
        truncated = len(full) > TEXT_LIMIT
        text = full[:TEXT_LIMIT] if truncated else full
        meta[tag] = {"file": fn, "n_nodes": len(d.get("nodes", [])),
                     "n_chars_full": len(full), "n_chars_used": len(text),
                     "truncated": truncated,
                     "retained_frac": round(len(text) / len(full), 4) if full else 1.0}
        print(f"[rescan] {tag}: nodes={meta[tag]['n_nodes']} "
              f"text={len(text)}/{len(full)} chars truncated={truncated}", flush=True)
        for g in gold:
            if batch_limit and n_calls >= batch_limit:
                break
            key = f"{tag}__{g['jid']}"
            if key in completed:
                continue
            prompt = NODE_PROMPT.format(jid=g["jid"], kind=g["kind"],
                                        text=g["text"], model=text)
            v = None
            for p_attempt in range(3):  # 解析层重试 3 次（同 score_per_node_judge.py）
                try:
                    v = parse_verdict(judge_call(prompt))
                    break
                except Exception as e:
                    if p_attempt == 2:
                        v = {"hit": False, "matched_node_id": None,
                             "reason": f"JUDGE_ERROR: {e}"}
                    else:
                        print(f"    [parse] fail ({e.__class__.__name__}), retry {p_attempt+1}",
                              flush=True)
                        time.sleep(3)
            assert v is not None
            completed[key] = {"gold_id": g["jid"], "unit_id": g["unit_id"],
                              "run": tag, **v}
            n_calls += 1
            mark = "✓" if v["hit"] else ("!" if v["reason"].startswith("JUDGE_ERROR") else "✗")
            print(f"  [{n_calls}] {mark} {tag} {g['jid']} {v['matched_node_id'] or '-'} :: {v['reason'][:60]}",
                  flush=True)
            time.sleep(SLEEP_BETWEEN)
            if n_calls % CKPT_EVERY == 0:
                save_ckpt(completed, meta, n_calls)
                el = time.time() - t0
                eta = el / n_calls * (len(runs) * len(gold) - len(completed))
                print(f"  [ckpt] {n_calls} calls, done={len(completed)}/{len(runs)*len(gold)}, "
                      f"elapsed={el/60:.1f}m eta={eta/60:.1f}m", flush=True)

    save_ckpt(completed, meta, n_calls)
    if len(completed) >= len(runs) * len(gold):
        write_summary(completed, meta, runs)
    else:
        print(f"[rescan] PARTIAL {len(completed)}/{len(runs)*len(gold)} — batch done, rerun to continue", flush=True)
    print(f"[rescan] DONE {time.strftime('%H:%M:%S')} total_calls={n_calls} "
          f"wall={(time.time()-t0)/60:.1f}m → {SUMMARY}", flush=True)


def write_summary(completed, meta, runs):
    """汇总: 每 run hit 数/21 + 每档均值±σ + 与 inst-v2 并排 + 趋势判决。"""
    inst = json.load(open(os.path.join(BASE, "inst-v2-judge-20261129.json"), encoding="utf-8"))
    per_run = {}
    for tag in runs:
        verdicts = [v for k, v in completed.items() if k.startswith(tag + "__")]
        assert len(verdicts) == 21, f"{tag} 判分不全: {len(verdicts)}/21"
        n_hit = sum(1 for v in verdicts if v["hit"])
        n_err = sum(1 for v in verdicts if v["reason"].startswith("JUDGE_ERROR"))
        per_run[tag] = {
            "n_hit": n_hit, "n_gold": 21, "coverage": round(n_hit / 21, 4),
            "judge_errors": n_err,
            "inst_v2_coverage": inst["runs"][tag]["metrics"]["coverage"],
            "truncated": meta[tag]["truncated"],
            "n_chars_used": meta[tag]["n_chars_used"],
            "n_chars_full": meta[tag]["n_chars_full"],
            "verdicts": sorted(verdicts, key=lambda v: int(v["gold_id"][1:])),
        }
    tiers = {}
    for b in (50, 100, 150, 300):
        covs = [per_run[f"main-{b}-r{r}"]["coverage"] for r in (1, 2, 3)]
        inst_covs = [per_run[f"main-{b}-r{r}"]["inst_v2_coverage"] for r in (1, 2, 3)]
        mean = sum(covs) / 3
        var = sum((c - mean) ** 2 for c in covs) / 2  # 样本 σ (ddof=1)
        tiers[b] = {"n_rep": 3, "coverage_mean": round(mean, 4),
                    "coverage_sigma": round(var ** 0.5, 4),
                    "per_rep": covs,
                    "inst_v2_mean": round(sum(inst_covs) / 3, 4),
                    "inst_v2_per_rep": inst_covs}
    # 趋势判决: 50→300 均值差 vs 两档合并 σ（任务书判据: 差 > σ 才算趋势成立）
    m50, m300 = tiers[50]["coverage_mean"], tiers[300]["coverage_mean"]
    pooled_var = ((tiers[50]["coverage_sigma"] ** 2 * 2 + tiers[300]["coverage_sigma"] ** 2 * 2) / 4)
    pooled_sigma = pooled_var ** 0.5
    diff = m300 - m50
    if diff > pooled_sigma:
        trend = "趋势成立: 300 档均值显著高于 50 档（差 > 合并σ）"
    elif diff < -pooled_sigma:
        trend = "趋势反转: 300 档均值显著低于 50 档（差 < -合并σ）"
    else:
        trend = "不确定: 50→300 均值差在合并σ之内, 新仪器下看不到随预算上升的 coverage 趋势"
    mono = all(tiers[a]["coverage_mean"] <= tiers[b]["coverage_mean"]
               for a, b in ((50, 100), (100, 150), (150, 300)))
    summary = {
        "_doc": "Q9 预算扫描 per-node 重判汇总 (T18, 2026-12-03; 零新 rollout, 换仪器重判已存输出)",
        "instrument": f"per-node 独立判分 {MODEL} via 8787, temp=0, 串行+2s间隔, 每(run,叶)一次调用",
        "gold": "data/gold-q9-units.json 21 leaves (与 inst-v2 同 gold)",
        "runs": per_run, "tiers": tiers,
        "trend": {"mean_50": m50, "mean_300": m300, "diff": round(diff, 4),
                  "pooled_sigma": round(pooled_sigma, 4), "monotonic_50_to_300": mono,
                  "verdict": trend},
        "judge_errors_total": sum(v["judge_errors"] for v in per_run.values()),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    json.dump(summary, open(SUMMARY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[summary] tiers: " + ", ".join(
        f"{b}:{tiers[b]['coverage_mean']:.3f}±{tiers[b]['coverage_sigma']:.3f}" for b in tiers), flush=True)
    print(f"[summary] trend: {trend} (diff={diff:.4f} vs pooled σ={pooled_sigma:.4f})", flush=True)


if __name__ == "__main__":
    main()
