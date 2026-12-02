#!/usr/bin/env python3
"""rubric-v6 全量重判：judge prompt 追加'定量锚一致性'条款，440 判定重跑。

动机（2026-12-02 双向归因结论）:
  27b judge 命中判据=方向/概念一致性，缺'gold 定量值/结构在场'闸。
  追加条款: gold 标签含定量值时，覆盖要求输出给出兼容定量内容；
  无定量值的纯机制节点维持原口径（追加式，不删原句——替换式实测在
  无定量锚节点上引入不稳定，N-2.2 误翻 hit，追加式修回）。
探针验证（scratch/rubric-probe-additive.json）: N-2.2 修回 miss，
  N-3.1 bare-r1 保持 miss（翻对），N-3.2.4 反向保持 miss，无误伤。

口径段 = 原 NODE_PROMPT 的口径段 + 追加条款（逐字保留原句）。
输出: modules/A-eval-infra/mechanical-judgment/rubric-v6/<run>-pernode-v6.json（不碰实验数据目录）。
用法: python3 rejudge_rubric_v6.py [--sleep 1.0]
"""
import argparse, importlib.util, json, os, re, sys, time, urllib.request

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
JUDGE_URL = "http://localhost:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
MAX_TOKENS = 4000

BASE = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"
OUT_DIR = "/Users/a1-6/Desktop/workspace/pfb/modules/A-eval-infra/mechanical-judgment/rubric-v6"
RUNS = [f"sm-t0-{a}-r{r}" for a, r in [("bare",1),("bare",2),("closure",1),("closure",2),
                                        ("r5a",1),("r5a",2),("r5c",1),("r5c",2),
                                        ("r5e",1),("r5e",2)]]

# 复用原 judge 脚本的 gold 解析 + 输出渲染（口径一致，不重写）
_spec = importlib.util.spec_from_file_location("spnj", f"{BASE}/score_per_node_judge.py")
spnj = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(spnj)

OLD_SEG_END = """**方向一致性必须**：数值方向相反、结论与 gold 核心主张矛盾（包括与 gold 卡片中标注的已核验事实矛盾）= 未覆盖，并在 reason 中指出矛盾。"""
ADDITIVE = """**定量锚一致性（追加条款）**：若 gold 节点标签中含明确定量值（百分比/数值/倍数/档位），则覆盖要求模型输出给出与之兼容的定量内容（相同值、等价换算、或不矛盾的机制推导）；仅方向一致而无任何定量内容 = 未覆盖。若 gold 标签不含定量值（纯机制/结构主张），则按上述原有口径判定。"""
NEW_SEG = OLD_SEG_END + "\n" + ADDITIVE


def mk_prompt(g, model):
    p = spnj.NODE_PROMPT.replace(OLD_SEG_END, NEW_SEG)
    return p.format(gid=g["id"], kind=g["kind"], label=g["label"],
                    card=g["card"] or "（无独立卡片, 以树内标注为准）", model=model)


def judge(prompt, tries=3):
    payload = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                          "temperature": 0, "max_tokens": MAX_TOKENS}).encode("utf-8")
    last = None
    for a in range(tries):
        try:
            req = urllib.request.Request(JUDGE_URL, data=payload, headers={"Content-Type": "application/json"})
            with _NO_PROXY_OPENER.open(req, timeout=300) as r:
                d = json.loads(r.read().decode("utf-8"))
            msg = d["choices"][0]["message"]
            txt = (msg.get("content") or "") or (msg.get("reasoning") or "")
            m = re.search(r"\{.*?\}", txt, re.S)
            o = json.loads(m.group(0))
            return {"hit": bool(o.get("hit")), "matched_node_id": o.get("matched_node_id"),
                    "reason": (o.get("reason") or "").strip()}
        except Exception as e:
            last = e
            print(f"  [v6] attempt {a+1} failed: {e}; retry 5s", flush=True)
            time.sleep(5)
    return {"hit": False, "matched_node_id": None, "reason": f"JUDGE_ERROR: {last}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sleep", type=float, default=1.0)
    ap.add_argument("--runs", nargs="*", default=RUNS)
    a = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    gold = spnj.parse_gold_nodes(spnj.GOLD_TREE_MD)
    print(f"[v6] n_gold={len(gold)} n_runs={len(a.runs)} {time.strftime('%H:%M:%S')}", flush=True)
    t0 = time.time()
    for ri, run in enumerate(a.runs):
        out_fp = f"{OUT_DIR}/{run}-pernode-v6.json"
        if os.path.exists(out_fp):
            print(f"[v6] {run}: exists, skip", flush=True)
            continue
        d = json.load(open(f"{BASE}/{run}.json", encoding="utf-8"))
        model = spnj.render_model_nodes(d)
        results = []
        for i, g in enumerate(gold):
            v = judge(mk_prompt(g, model))
            results.append({"gold_id": g["id"], "kind": g["kind"], **v})
            mark = "✓" if v["hit"] else "✗"
            print(f"  [{ri+1}/{len(a.runs)}] {run} [{i+1}/{len(gold)}] {mark} {g['id']} :: {v['reason'][:50]}", flush=True)
            time.sleep(a.sleep)
        n_hit = sum(1 for r in results if r["hit"])
        json.dump({"run": run, "judge": MODEL, "mode": "per-node-rubric-v6-additive",
                   "temperature": 0, "n_gold": len(gold), "n_hit": n_hit,
                   "coverage": round(n_hit / len(gold), 4), "verdicts": results,
                   "judge_wall_sec": round(time.time() - t0, 1),
                   "judged_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")},
                  open(out_fp, "w"), ensure_ascii=False, indent=1)
        print(f"[v6] {run}: {n_hit}/{len(gold)} done {time.strftime('%H:%M:%S')}", flush=True)
    print(f"[v6] ALL DONE {len(a.runs)} runs, total {round(time.time()-t0,1)}s", flush=True)


if __name__ == "__main__":
    main()
