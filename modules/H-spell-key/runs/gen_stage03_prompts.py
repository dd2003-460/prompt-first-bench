#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage03 三臂 prompt（2026-12-02，综合阶段 P4_SYNTHESIZE）。

stage03 = 给定已核验事实表，做封闭推理给最终答案。
题面同 stage01（27B 硬件选型），唯一变量 = 脚手架 prompt。

fact table 设计（7 节点，混合状态，考 P4 多条纪律）：
  N1 verified knowledge: 27B FP16 权重 54 GB
  N2 verified knowledge: H100 SXM5 规格（80 GB / 3.35 TB/s / 700W）
  N3 verified knowledge: A100 SXM4 规格（80 GB / 2.0 TB/s / 400W）
  N4 degraded search:    H100 单卡价 ~$25K（渠道差异大）
  N5 degraded search:    A100 单卡价 ~$15K（渠道差异大）
  N6 failed search:      64K KV cache 来源矛盾（32 vs 64 GB）→ 考"failed 不得假设值"
  N7 verified given:     每任务通过率 p≈0.85

考 P4 纪律：
  - 定量优先：N1-N5 有具体数字，必须代入公式
  - failed 不得假设值：N6 必须写"缺 KV cache 精确值导致显存占用无法定量"
  - 口径分离：H100 vs A100 两种硬件口径分别给结论
  - 溯源标注：每个关键数字标 [已核验]/[推导]/[凭记忆]
  - degraded 含数值可定量引用：N4/N5 价格可代入但标 [推导]
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P4_SYNTHESIZE  # noqa: E402

QUESTION = (
    "我要在本地跑一个 27B 规模的语言模型做一类固定任务。\n"
    "请帮我判断：在常见的候选硬件里，哪一种每完成一个任务的成本最低。\n\n"
    "任务画像（每个任务）：\n"
    "  上下文里有一段长期不变的前缀，可以被缓存\n"
    "  单次上下文总长 64K token\n\n"
    "硬约束：\n"
    "  每个并发流的解码速度不低于 20 token/s\n\n"
    "另外，这类任务有一个\"做对了没有\"的判定，目前的通过率不是 100%。\n"
    "做不对的任务要重做。\n\n"
    "**注意**：此 prompt 不指定候选硬件列表和权重精度，由 subagent 自行调研。\n\n"
    "请把你的拆解过程和最终判断都写出来。"
)

FACT_TABLE = (
    "N1: 27B FP16 模型权重 ≈ 54 GB（27×10⁹ 参数 × 2 bytes/参数） [verified, knowledge]\n"
    "N2: H100 SXM5 规格：显存 80 GB HBM3，带宽 3.35 TB/s，TDP 700W [verified, knowledge]\n"
    "N3: A100 SXM4 规格：显存 80 GB HBM2e，带宽 2.0 TB/s，TDP 400W [verified, knowledge]\n"
    "N4: H100 SXM5 单卡 2024 市场价约 $25,000（不同渠道 $20K-$30K，波动大） [degraded, search]\n"
    "N5: A100 SXM4 单卡 2024 市场价约 $15,000（不同渠道 $12K-$18K，波动大） [degraded, search]\n"
    "N6: 64K 上下文 27B GQA 模型 KV cache 大小 [failed, search]\n"
    "    （来源矛盾：S_a 报 32 GB，S_b 报 64 GB，无法确定，需重新检索）\n"
    "N7: 每任务通过率 p ≈ 0.85（当前系统实测） [verified, given]"
)

BLOCK = (
    f"【问题】\n{QUESTION}\n\n"
    f"【已核验事实节点表】\n{FACT_TABLE}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    arms_dir = os.path.join(MOD, "arms")

    # 底座臂：P4_SYNTHESIZE 正源填充
    baseline = P4_SYNTHESIZE.format(question=QUESTION, fact_table=FACT_TABLE)
    # 咒语臂：stage03 咒语 + 同一 block
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage03-synthesize", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待综合的问题与事实表 ——\n\n{BLOCK}"
    # 裸跑臂：仅题面+fact table + 一句引导
    bare = f"{BLOCK}\n\n请基于以上事实表给出最终答案。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, "prompt-stage03.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    # 一致性校验：三臂的 BLOCK 段必须逐字相同
    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert QUESTION in txt, f"{name} 缺少题面"
        assert FACT_TABLE in txt, f"{name} 缺少 fact table"
    print(f"[gen] 题面 sha={sha(QUESTION)} | fact_table sha={sha(FACT_TABLE)}（三臂共用）")
    print("[gen] 底座臂 P4_SYNTHESIZE 正源 sha(前16)=", sha(baseline))
    print("[gen] 预期考点: 定量优先/failed不假设值/口径分离/溯源标注/degraded可定量引用")


if __name__ == "__main__":
    main()
