"""sm-balanced-v3b 判分管线: run 产物 -> 150 节点/块 chunk .run.json -> 6-worker 并行判分。

用法:
  python3 chunk_and_judge.py            # 切块 + 起 4 worker 判分
  python3 chunk_and_judge.py --chunk-only  # 只切块

chunk 格式与 sm-balanced-frontier 完全一致 (同 judge 脚本/同 gold/同 150 节点切法),
保证跨臂 delta 可比 (scoring-calib: 同版本对照)。
"""
import argparse, glob, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
AB = os.path.dirname(os.path.dirname(EXP))
S1 = os.path.join(AB, "oood-probe")
RUN_PY = os.path.join(S1, "ruler", "score_per_node_judge.py")
GOLD = "/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
CHUNK_SIZE = 150
TAG = "balv3b"


def chunk_only():
    run_files = sorted(glob.glob(os.path.join(EXP, "result", "t0-balv3b-t0-r*.json")))
    if not run_files:
        print("NO RUN FILE YET:", run_files)
        sys.exit(1)
    run_path = run_files[0]
    d = json.load(open(run_path))
    nodes = d["nodes"]
    n_chunks = (len(nodes) + CHUNK_SIZE - 1) // CHUNK_SIZE
    print(f"run={run_path} nodes={len(nodes)} -> {n_chunks} chunks of {CHUNK_SIZE}")
    outs = []
    for i in range(n_chunks):
        part = nodes[i * CHUNK_SIZE:(i + 1) * CHUNK_SIZE]
        chunk = dict(d)
        chunk["nodes"] = part
        chunk["n_nodes"] = len(part)
        chunk["qid"] = f"{d['qid']}-chunk{i}"
        out = os.path.join(S1, f"pernode56-{TAG}-chunked.json.chunk{i}.run.json")
        json.dump(chunk, open(out, "w"), ensure_ascii=False)
        outs.append(out)
        print(f"  chunk{i}: {len(part)} nodes -> {os.path.basename(out)}")
    return outs


def judge(outs):
    log = os.path.join(EXP, "result", "logs", "judge.log")
    procs = []
    for w in range(6):
        for i in range(w, len(outs), 4):
            out_json = outs[i].replace(".run.json", ".json")
            cmd = [sys.executable, "-u", RUN_PY, "--run", outs[i],
                   "--gold", GOLD, "--out", out_json, "--sleep", "0.5", "--align"]
            p = subprocess.Popen(cmd, stdout=open(log, "a"), stderr=subprocess.STDOUT)
            procs.append((outs[i], p))
    print(f"launched {len(procs)} judge workers, log={log}")
    for f, p in procs:
        rc = p.wait()
        print(f"  {'OK ' if rc==0 else 'FAIL'} {os.path.basename(f)} rc={rc}", flush=True)
    print("ALL_JUDGE_DONE", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk-only", action="store_true")
    a = ap.parse_args()
    outs = chunk_only()
    if not a.chunk_only:
        judge(outs)
