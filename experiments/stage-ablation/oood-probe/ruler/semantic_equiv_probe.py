#!/usr/bin/env python3
"""mech-judge 语义等价层 v2: 符号等价(embedding) + 数值偏离度(机械)。

架构（D 12-10 定稿）:
  dim1 符号等价: bge-m3 cosine(gold_desc, node_claim) > θ_sym → 同一物理量
  dim2 数值偏离度: |v_model - v_gold| / |v_gold| < θ_num → 数值一致
  判定: dim1∧dim2 → HIT | dim1∧¬dim2 → NUM_DEV(同名不同值) | ¬dim1 → GAP(内容缺失)

用法: python3 semantic_equiv_probe.py [--runs r1,r2,...] [--theta-sym 0.70] [--theta-num 0.20]
输出: 每 run 每 MISS 谓词的三态判定 + 翻转汇总。
"""
import json, re, sys, argparse
from sentence_transformers import SentenceTransformer

AB = "/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe"

# gold 谓词: id -> (纯物理含义定义[无数值], 核心数值列表[偏离度比较用])
# D 12-10: embedding 只比"物理含义的定义相似性"，数值走机械偏离度，两边不混
GOLD = {
 "N-3":      {"desc": "λ_raw 原始产出速率：不考虑并发和缓存的单机单流原始 token 产出速率",
              "nums": [], "note": "纯概念，无数值"},
 "N-3.2.2":  {"desc": "KV Cache 量化带来的显存占用差异（FP16 与 INT8 精度下 KV 单 token 占用之比）",
              "nums": [2.0], "note": "2 倍 = 核心数值"},
 "N-3.2.4":  {"desc": "η_bw 有效带宽利用率：多流并发条件下有效带宽相对于峰值带宽的比值",
              "nums": [0.30], "note": "0.30 = 并发下有效/峰值比"},
 "N-1.2.2":  {"desc": "电费计算公式：电价 × 功耗 × 时间",
              "nums": [], "note": "公式结构，无数值"},
 "N-1.1.1.1":{"desc": "GPU 卡购买价格（RTX 4090 单机卡售价）",
              "nums": [1600.0], "note": "$1600"},
 "N-1.1.2.4":{"desc": "折旧寿命小时数：硬件折旧年限换算成的小时数",
              "nums": [43800.0], "note": "43800h"},
}

NUM_RE = re.compile(r"(\d+(?:\.\d+)?)")

def extract_nums(text):
    """提取文本中所有数值。"""
    return [float(m.group(1)) for m in NUM_RE.finditer(text)]

def min_deviation(model_nums, gold_nums):
    """gold 每个数值找 model_nums 中最接近的，返回最小相对偏离度。
    无 gold 数值 → 返回 None（纯概念，跳过 dim2）。
    无 model 数值 → 返回 inf。
    """
    if not gold_nums:
        return None
    if not model_nums:
        return float('inf')
    best = float('inf')
    for g in gold_nums:
        if g == 0:
            continue
        for m in model_nums:
            dev = abs(m - g) / abs(g)
            best = min(best, dev)
    return best

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="sm-t0-mech5-r1,sm-t0-mech5-r2,sm-t0-mech5-r3,sm-t0-mech5-r4,sm-t0-mech5-r5,sm-t0-mech6-r2,sm-t0-mech4-r1,sm-t0-mech4-r2")
    ap.add_argument("--theta-sym", type=float, default=0.70, help="符号等价 cosine 阈值")
    ap.add_argument("--theta-num", type=float, default=0.20, help="数值偏离度阈值（相对误差）")
    args = ap.parse_args()

    runs = args.runs.split(",")
    model = SentenceTransformer("BAAI/bge-m3", device="cpu")
    print(f"θ_sym={args.theta_sym} θ_num={args.theta_num}")
    print(f"{'run':20s} {'gid':12s} {'verdict':8s} {'sym':>5s} {'dev':>6s}  evidence")
    print("-" * 95)

    total_flips = 0
    for rn in runs:
        scores_fp = f"{AB}/ruler/mech-score-{rn}.json"
        try:
            scores = json.load(open(scores_fp))
        except FileNotFoundError:
            print(f"  [skip] {rn}: no score file")
            continue
        d = json.load(open(f"{AB}/{rn}.json"))
        node_texts = [n["claim"] for n in d["nodes"]]
        node_embs = model.encode(node_texts, normalize_embeddings=True)

        for gid, res in scores["predicates"].items():
            if res["verdict"] != "MISS" or gid not in GOLD:
                continue
            g = GOLD[gid]
            gemb = model.encode([g["desc"]], normalize_embeddings=True)[0]
            sims = node_embs @ gemb
            # dim1: 找最高 sim 节点
            top_i = int(sims.argmax())
            sym_pass = sims[top_i] > args.theta_sym
            # dim2: 在 top-5 相似节点中找数值偏离最小的
            top5 = sims.argsort()[::-1][:5]
            devs = []
            for i in top5:
                mnums = extract_nums(node_texts[int(i)])
                dev = min_deviation(mnums, g["nums"])
                if dev is not None:
                    devs.append((dev, int(i)))
            if devs:
                devs.sort()
                best_dev, best_i = devs[0]
            elif g["nums"]:
                best_dev, best_i = float('inf'), -1
            else:
                best_dev, best_i = None, top_i

            # 判定
            if not sym_pass:
                verdict = "GAP"
            elif best_dev is None:
                verdict = "HIT"  # 纯概念，符号等价即 HIT
            elif best_dev <= args.theta_num:
                verdict = "HIT"
            else:
                verdict = "NUM_DEV"

            flipped = verdict == "HIT"
            total_flips += flipped
            dev_str = f"{best_dev:.3f}" if best_dev is not None and best_dev != float('inf') else ("N/A" if best_dev is None else "inf")
            ev_i = best_i if best_i >= 0 else top_i
            ev = node_texts[ev_i][:60]
            print(f"{rn:20s} {gid:12s} {verdict:8s} {sims[top_i]:5.3f} {dev_str:>6s}  {ev}")

    print(f"\n总计翻转(MISS→HIT): {total_flips}")

if __name__ == "__main__":
    main()
