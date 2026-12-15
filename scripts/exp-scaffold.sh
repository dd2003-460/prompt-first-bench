#!/usr/bin/env bash
# origin: ai · 2026-12-15 · 实验骨架生成器
# 用法: exp-scaffold.sh <exp-id> <root> [arm1,arm2] [qid]
# 生成 <root>/<exp-id>/{manifest.json,scripts/,result/logs/,analysis/}
# manifest 先声明 variables grid，run.py 桩按 grid 遍历。
set -euo pipefail

EXP_ID="${1:?用法: exp-scaffold.sh <exp-id> <root> [arms] [qid]}"
ROOT="${2:?缺少 root}"
ARMS="${3:-arm_a,arm_b}"
QID="${4:-q1}"

DIR="$ROOT/$EXP_ID"
if [ -e "$DIR" ]; then echo "ERROR: $DIR 已存在，不覆盖" >&2; exit 1; fi
mkdir -p "$DIR/scripts" "$DIR/result/logs" "$DIR/analysis"

TODAY=$(date +%Y-%m-%d)
# arms "s5,cot" -> JSON 数组 ["s5","cot"]
ARMS_JSON=$(printf '%s' "$ARMS" | awk -F',' '{for(i=1;i<=NF;i++){printf "%s\"%s\"",(i>1?",":""),$i}}')
cat > "$DIR/manifest.json" <<EOF
{
  "exp_id": "$EXP_ID",
  "created": "$TODAY",
  "purpose": "TODO: 一句话——本实验验证什么",
  "variables": {
    "arm": [$ARMS_JSON],
    "question": ["$QID"],
    "round": [1]
  },
  "fixed": {"model": "qwen3.8-27b-mtp", "temp": 0.0, "max_tokens": 32000},
  "grid": "variables 笛卡尔积 = 本次要跑的全部格子",
  "output_pattern": "result/{arm}-{qid}-r{round}.json",
  "entrypoint": "scripts/run.py",
  "status": "declared"
}
EOF

cat > "$DIR/scripts/run.py" <<'EOF'
"""实验主脚本桩：从 manifest 读 grid 遍历，每格落一个 result 文件。
实验逻辑填在 run_cell()，禁止在循环外硬编码格子列表。"""
import itertools, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_ROOT = os.path.dirname(HERE)
MANIFEST = json.load(open(os.path.join(EXP_ROOT, "manifest.json")))


def run_cell(arm: str, qid: str, rnd: int) -> dict:
    """单个格子的实验逻辑。返回要落盘的 dict。"""
    raise NotImplementedError("填实验逻辑；manifest.status 由本脚本维护")


def main():
    v = MANIFEST["variables"]
    cells = list(itertools.product(*[v[k] for k in ("arm", "question", "round")]))
    print(f"[{MANIFEST['exp_id']}] grid = {len(cells)} 格: {cells}")
    for arm, qid, rnd in cells:
        out = os.path.join(EXP_ROOT, f"result/{arm}-{qid}-r{rnd}.json")
        data = run_cell(arm, qid, rnd)
        json.dump(data, open(out, "w"), ensure_ascii=False, indent=2)
        print(f"  done {arm}-{qid}-r{rnd} -> {out}")


if __name__ == "__main__":
    main()
EOF

touch "$DIR/result/logs/.gitkeep" "$DIR/analysis/.gitkeep"
echo "OK: $DIR 骨架已生成 (manifest + scripts/run.py + result/logs + analysis)"
