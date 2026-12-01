#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H-spell-key 三臂 runner（2026-12-01）。

复用 stage-ablation 的 call_llm（内置反缓存扰动 + curl 硬超时，踩过卡死坑）。
三臂同条件：同一 endpoint(8787)/model(qwen3.8-27b-mtp)、不联网（纯先验），
唯一变量 = 脚手架 prompt（咒语 / 底座V0-baseline / 裸跑）。

用法:
  python3 run_arm.py --arm spell --n 1 [--thinking]
  python3 run_arm.py --arm baseline --n 3
  python3 run_arm.py --arm bare --n 3
产出:
  runs/arm-<arm>/run<k>.md   (每次 fresh，call_llm 自带 16-token 反缓存扰动)
  runs/meta.json             (追加记录: arm/run_id/started/ended/chars/tokens/thinking)
"""
import argparse, fcntl, json, os, sys, time

H = os.path.dirname(os.path.abspath(__file__))          # H-spell-key/runs
MOD = os.path.dirname(H)                                # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))    # pfb/
sys.path.insert(0, os.path.join(PFB, "experiments", "stage-ablation"))
from ablation_harness import call_llm  # noqa: E402

META = os.path.join(H, "meta.json")


def append_meta(record):
    # 文件锁 + 锁内 load-append-save 原子操作：三臂并行跑时防丢失更新
    lock_path = META + ".lock"
    with open(lock_path, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            if os.path.exists(META):
                with open(META) as f:
                    m = json.load(f)
            else:
                m = {"runs": []}
            m["runs"].append(record)
            with open(META, "w") as f:
                json.dump(m, f, ensure_ascii=False, indent=1)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["spell", "baseline", "bare"])
    ap.add_argument("--n", type=int, default=1, help="独立 run 次数")
    ap.add_argument("--start", type=int, default=1, help="从第几次 run 开始（续跑用，避免重跑已有）")
    ap.add_argument("--thinking", action="store_true",
                    help="开 enable_thinking（分解任务充分推理）")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--temp", type=float, default=0.7)
    ap.add_argument("--stage", default="01",
                    help="阶段: 01=分解(默认, 读 prompt.txt) / 02.5=核验(读 prompt-stage025.txt)")
    ap.add_argument("--node", default="",
                    help="节点标签（换节点重测用，如 n12）。非空时 prompt 文件加 -<node> 后缀、"
                         "输出目录加 -<node> 后缀，独立存放不覆盖上一轮节点产物")
    args = ap.parse_args()

    # 按阶段+节点选 prompt 文件与输出目录（独立存放，互不覆盖）
    stage_tag = args.stage.replace(".", "")   # 02.5 -> 025（文件名去点）
    node_suffix = f"-{args.node}" if args.node else ""   # n12 -> -n12
    if args.stage == "01":
        prompt_file = os.path.join(MOD, "arms", f"arm-{args.arm}", f"prompt{node_suffix}.txt")
        out_dir = os.path.join(H, f"arm-{args.arm}{node_suffix}")
    else:
        prompt_file = os.path.join(MOD, "arms", f"arm-{args.arm}",
                                   f"prompt-stage{stage_tag}{node_suffix}.txt")
        out_dir = os.path.join(H, f"arm-{args.arm}-s{stage_tag}{node_suffix}")
    prompt = open(prompt_file).read().strip()
    os.makedirs(out_dir, exist_ok=True)

    print(f"[H] stage={args.stage} node={args.node or '-'} arm={args.arm} n={args.n} "
          f"start={args.start} thinking={args.thinking} prompt_len={len(prompt)}", flush=True)

    for k in range(args.start, args.start + args.n):
        out_file = os.path.join(out_dir, f"run{k}.md")
        t0 = time.time()
        started = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())
        print(f"\n[H] === {args.arm}/run{k} start ===", flush=True)
        out, usage = call_llm(prompt, max_tokens=args.max_tokens,
                              temperature=args.temp, retries=2,
                              enable_thinking=args.thinking)
        elapsed = round(time.time() - t0, 1)
        ended = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())
        # 头部加 provenance（便于追溯，不污染正文）
        header = (f"<!-- stage={args.stage} arm={args.arm} run={k} model=qwen3.8-27b-mtp "
                  f"endpoint=127.0.0.1:8787 thinking={args.thinking} "
                  f"elapsed={elapsed}s chars={len(out or '')} -->\n")
        with open(out_file, "w") as f:
            f.write(header + (out or ""))
        print(f"[H] {args.arm}/run{k} done: {len(out or '')} chars, {elapsed}s "
              f"-> {out_file}", flush=True)
        run_id = (f"{args.arm}{node_suffix}/run{k}" if args.stage == "01"
                  else f"{args.arm}-s{stage_tag}{node_suffix}/run{k}")
        append_meta({
            "arm": args.arm, "run_id": run_id, "stage": args.stage,
            "started_at": started, "ended_at": ended,
            "elapsed_s": elapsed, "chars": len(out or ""),
            "thinking": args.thinking, "max_tokens": args.max_tokens,
            "temperature": args.temp,
            "usage": usage if isinstance(usage, dict) else None,
            "output_file": f"runs/{os.path.basename(out_dir)}/run{k}.md",
        })

    print(f"\n[H] 完成 arm={args.arm} n={args.n}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
