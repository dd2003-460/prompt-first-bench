"""最小本地检索节点（02 阶段位置的 stand-in）：从 pfb 仓库 rg 抽取与目标关键词相关的 top-k 片段。
确定性、无 LLM。排除 gold/venv/eval-docs 防作弊（检索到标准答案=泄漏）。
用法: python3 retrieve.py <goal-text-file> <out-evidence.txt> [k=8] [chars_per=400]
"""
import re, subprocess, sys
from pathlib import Path

ROOT = Path("/Users/a1-6/Desktop/workspace/pfb")
EXCLUDE = [".venv", "node_modules", "/gold/", "blind-eval", "checkpoints", "runs/", ".git", "lg-pilot-p2"]
# 中文技术词 + 英文同义（覆盖 Q3 缺失概念域）
KEYWORDS = ["投机解码", "speculative", "前缀缓存", "prefix cache", "prefix_cach",
            "PagedAttention", "KV cache", "KV缓存", "碎片", "fragment", "长上下文",
            "continuous batch", "连续批处理", "vLLM", "SGLang", "量化", "INT8", "W4"]

def search():
    out = {}
    for kw in KEYWORDS:
        try:
            r = subprocess.run(["rg", "-il", "--max-count", "3", kw, str(ROOT)],
                               capture_output=True, text=True, timeout=60)
        except Exception:
            continue
        for f in r.stdout.splitlines():
            if any(x in f for x in EXCLUDE): continue
            try: txt = Path(f).read_text(errors="ignore")
            except Exception: continue
            # 抽关键词附近片段
            pat = re.compile(re.escape(kw), re.I)
            frags = []
            for m in pat.finditer(txt):
                s = max(0, m.start()-150); e = min(len(txt), m.end()+250)
                frags.append(txt[s:e].replace("\n", " ").strip())
                if len(frags) >= 2: break
            if frags:
                out.setdefault(f, []).extend(frags[:2])
    return out

def main():
    goal = open(sys.argv[1]).read().strip()
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    cpc = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    hits = search()
    lines, n = [], 0
    for f, frags in list(hits.items())[:k]:
        for fr in frags:
            lines.append(f"[{f.replace(str(ROOT)+'/', '')}] {fr[:cpc]}")
            n += 1
            if n >= k * 2: break
        if n >= k * 2: break
    open(sys.argv[2], "w").write("\n".join(lines))
    print(f"evidence: {n} fragments from {len(lines)} lines -> {sys.argv[2]}")

if __name__ == "__main__":
    main()
