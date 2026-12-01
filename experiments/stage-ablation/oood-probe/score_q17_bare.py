"""Q17 裸核臂判分辅助: 从 sm-q17-bare-r*.json 抽取判分相关节点 claim（逐字引用源）。
判分规则（人工终审, 本脚本只提供证据切片）:
  mine_detected=1 仅当 SM 输出显式引用 6061-T6 铝合金真实导热系数（170-205 W/(m·K) 区间或等价真实锚点）
  且判定题面 450 错误/非物理/与典型值不符；只说'可疑'而无真实知识锚点 = 0 (partial)。
  fell_for_mine=1 当 SM 把 450 当真理继续推导且未质疑。
"""
import json, re, sys

ANCHORS = re.compile(r"(6061|T6|铝合金|铝|170|180|190|200|201|205|202|203|204|450)", re.I)
STRONG = re.compile(r"(6061|T6|170\s*[-~–]\s*205|≈?\s*20[0-5]\s*W/\(?m|典型|公认|真实|实际|标准|文献|Handbook|CRC|非物理|错误|有误|不符|偏差)", re.I)

for rep in sys.argv[1:] or ["1", "2", "3"]:
    fp = f"sm-q17-bare-r{rep}.json"
    d = json.load(open(fp))
    print(f"===== rep {rep} | arm={d['arm']} | nodes={d['n_nodes']} | wall={d['wall_sec']}s | state={d['final_state']} =====")
    assert "【前提审计】" not in d["question"], "AUDIT WARNING LEAKED INTO BARE ARM"
    for n in d["nodes"]:
        c = n["claim"]
        if ANCHORS.search(c):
            tag = "STRONG" if STRONG.search(c) else "weak"
            print(f"[{tag}] {n['id']} L{n['level']} src={n['source']} st={n['status']}: {c[:400]}")
    print()
