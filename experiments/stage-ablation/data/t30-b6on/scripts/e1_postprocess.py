"""E1 后处理: b6on 树 B2c 覆盖 vs 基线 12/30 (t30-b6on, 12-27)。

对每轮 sm-b6on-27b-r{rep}.json 跑 B2c 10 量语义判据 (tag=b6on-r{rep}, 新候选集=新缓存键, 无串扰),
与基线 sm-realtask-defclosure-27b (12/30, 冷缓存复现 8e2005211) 逐量对照。
产物: ../result/e1-coverage-delta.json (覆盖差值表 = B6 净贡献)。
用法: python3 e1_postprocess.py [rep ...]  (默认 1 2 3, 缺收据的轮跳过)
"""
import sys, os, json, importlib.util, datetime

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT = os.path.join(EXP, "result")
OOD = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"

_spec = importlib.util.spec_from_file_location("_b2c", f"{OOD}/analysis/t30-b2c-semantic-coverage.py")
b2c = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b2c)
GOLD_EQ = [n for n in json.load(open(b2c.GOLD))["nodes"]
           if b2c.is_true_equation((n.get("formula") or "").strip())]
BASE = json.load(open(f"{OOD}/t30-b2c-semantic-coverage.json"))
base_rows = {(r["rep"], r["qid"]): r for r in BASE["rows"]}


def cover_round(rep):
    fp = os.path.join(RESULT, f"sm-b6on-27b-r{rep}.json")
    if not os.path.exists(fp):
        return None
    d = json.load(open(fp))
    fnodes = [(n["id"], (n.get("formula") or "").strip())
              for n in d["nodes"] if n.get("formula") and n["id"] != "ROOT"]
    cov = 0
    rows = []
    for gn in GOLD_EQ:
        r = b2c.judge_quantity(gn["id"], gn.get("label", ""), gn["formula"], fnodes, f"b6on-r{rep}")
        covered = r["node_id"] is not None and r["confidence"] in ("high", "medium")
        cov += int(covered)
        b = base_rows.get((rep, gn["id"]), {})
        rows.append({"qid": gn["id"], "qlabel": gn.get("label", ""),
                     "b6on_covered": covered, "b6on_node": r["node_id"],
                     "b6on_conf": r["confidence"], "b6on_reason": r["reason"][:80],
                     "baseline_covered": b.get("covered"), "baseline_node": b.get("node_id"),
                     "delta": "gain" if covered and not b.get("covered")
                              else ("loss" if not covered and b.get("covered") else "same")})
    print(f"[r{rep}] b6on 覆盖 {cov}/{len(GOLD_EQ)} (候选 {len(fnodes)} 节点)", flush=True)
    for x in rows:
        mark = {"gain": "+GAIN ", "loss": "-LOSS ", "same": "  same"}[x["delta"]]
        print(f"  {mark} {x['qid']:10s} b6on={x['b6on_covered']}({x['b6on_node']}) "
              f"base={x['baseline_covered']}({x['baseline_node']})", flush=True)
    return {"n_candidates": len(fnodes), "covered": cov, "rows": rows}


def main():
    reps = sys.argv[1:] or ["1", "2", "3"]
    out = {"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "judge": "same_family_relative (B2c, 27b 判 27b, 自指环残留)",
           "baseline": {"source": "t30-b2c-semantic-coverage.json (冷缓存复现 8e2005211)",
                        "total": BASE["total_covered"], "per_run": BASE["per_run"]},
           "per_round": {}, "summary": {}}
    tot = gain = loss = 0
    for rep in reps:
        rc = cover_round(rep)
        if rc is None:
            out["per_round"][rep] = {"status": "MISSING"}
            continue
        g = sum(1 for x in rc["rows"] if x["delta"] == "gain")
        l = sum(1 for x in rc["rows"] if x["delta"] == "loss")
        tot += rc["covered"]; gain += g; loss += l
        out["per_round"][rep] = {"status": "OK", **rc, "gains": g, "losses": l}
    n_ok = sum(1 for v in out["per_round"].values() if v["status"] == "OK")
    out["summary"] = {"b6on_total": tot, "baseline_total": BASE["total_covered"],
                      "net_delta": tot - BASE["total_covered"],
                      "gains": gain, "losses": loss, "rounds_ok": n_ok,
                      "verdict": "IMPROVE" if tot > BASE["total_covered"] else
                                 ("FLAT" if tot == BASE["total_covered"] else "REGRESS")}
    json.dump(out, open(os.path.join(RESULT, "e1-coverage-delta.json"), "w"),
              ensure_ascii=False, indent=1)
    print(f"\n[summary] b6on {tot}/30 vs base {BASE['total_covered']}/30 "
          f"net={tot - BASE['total_covered']:+d} (+{gain}/-{loss}) → {out['summary']['verdict']}")


if __name__ == "__main__":
    main()
