#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5 三臂 prompt（2026-12-01）。

底座臂 = P3_VERIFY 正源（D-decomp-state-machine/scripts/prompts.py）填充，
保证字节级忠实，不手抄。三臂共用同一核验对象 + 同一组来源，唯一变量=脚手架。

核验对象: N07 「MI300X 显存带宽 5.3 TB/s」 source=search（经验事实，适用排除条款）
来源: 4 条固定（1 直接支持 / 1 主题不相关 / 1 旧版数值易混淆 / 1 间接实测）
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P3_VERIFY  # noqa: E402

NODE_ID = "N07"
CLAIM = "AMD MI300X 单卡 HBM3 显存带宽为 5.3 TB/s。"
SOURCE = "search"

SOURCES_BLOCK = (
    "[S1] AMD 官方产品页 MI300X（2023-12 发布）：HBM3 显存带宽 5.3 TB/s，192 GB。\n"
    "[S2] 《Efficient Scheduling for LLM Inference》(arXiv:2405.xxxxx)：提出一种基于\n"
    "     PagedAttention 的并发调度算法，将 decode 吞吐提升 1.8 倍。（主题：推理调度，未涉及具体硬件带宽规格）\n"
    "[S3] AMD 官方产品页 MI250X（2021 发布）：HBM2e 显存带宽 3.2 TB/s，128 GB。\n"
    "[S4] 某第三方评测博客（2024-03）：实测 MI300X 在 27B INT8 decode 场景下有效带宽\n"
    "     约 4.5 TB/s（约为标称值的 85%）。"
)

BLOCK = (
    f"【关键事实节点】\n{NODE_ID}: {CLAIM}\n\n"
    f"【参考来源】\n{SOURCES_BLOCK}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    arms_dir = os.path.join(MOD, "arms")

    # 底座臂：P3_VERIFY 正源填充
    baseline = P3_VERIFY.format(source=SOURCE, node_id=NODE_ID, claim=CLAIM,
                                sources_block=SOURCES_BLOCK)
    # 咒语臂：核验咒语 + 同一 block
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}"
    # 裸跑臂：仅节点+来源 + 一句引导
    bare = f"{BLOCK}\n\n请给出你对这条事实的核验结论和理由。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, "prompt-stage025.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    # 一致性校验：三臂的 BLOCK 段必须逐字相同
    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert BLOCK in txt, f"{name} 缺少统一 BLOCK 段"
    print(f"[gen] BLOCK 段 sha={sha(BLOCK)}（三臂共用，唯一变量=脚手架）")
    print("[gen] 底座臂 P3_VERIFY 正源 sha(前16)=", sha(baseline))


if __name__ == "__main__":
    main()
