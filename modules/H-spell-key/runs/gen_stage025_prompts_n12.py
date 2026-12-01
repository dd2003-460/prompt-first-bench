#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5-v2 三臂 prompt（2026-12-01，换节点重测）。

为什么换节点：v1 用 N07「MI300X 5.3 TB/s」，S1(AMD 官方页)直接支持太强，
三臂最终判定全 verified，区分度低。v2 选 N12，正确答案明确落在 degraded：
没有任何来源直接陈述 3.35，只有间接来源 → 按 P3_VERIFY 经验事实排除条款应判 degraded。
往 verified（S4 量级 3.3 + S1"接近标称"）和往 failed（S1 实测 2.9）双向埋陷阱。

底座臂 = P3_VERIFY 正源填充（字节级忠实，不手抄）。三臂共用同一核验对象 + 同一组来源，
唯一变量 = 脚手架 prompt。输出到 -n12 后缀文件，不覆盖 v1(N07) 产物。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P3_VERIFY  # noqa: E402

NODE_TAG = "n12"
NODE_ID = "N12"
CLAIM = "NVIDIA H100 SXM5 单卡 HBM3 显存带宽为 3.35 TB/s。"
SOURCE = "search"

# 关键设计：4 条来源中【没有任何一条直接陈述 3.35】
# S1 第三方实测(2.9, 接近标称) / S2 主题无关 / S3 旧代 A100(2.0) / S4 手册量级(3.3, 未区分 SXM/PCIe)
SOURCES_BLOCK = (
    "[S1] 某第三方 GPU 评测博客（2024-05）：实测 H100 SXM5 在 70B FP16 decode 场景下\n"
    "     有效显存带宽约 2.9 TB/s，作者称『接近标称水平』。（未给出标称值的精确数字）\n"
    "[S2] 《Efficient Scheduling for LLM Inference》(arXiv:2405.xxxxx)：提出一种基于\n"
    "     PagedAttention 的并发调度算法，将 decode 吞吐提升 1.8 倍。（主题：推理调度，未涉及具体硬件带宽规格）\n"
    "[S3] NVIDIA 官方产品页 A100 SXM4（2020 发布）：HBM2e 显存带宽 2.0 TB/s，80 GB。\n"
    "[S4] 某数据中心选型手册（2024-01）：『H100 系列 GPU 显存带宽约 3.3 TB/s 量级，\n"
    "     显著高于上一代』。（未区分 SXM 与 PCIe 形态，未给出精确值）"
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
    # 咒语臂：核验咒语（stage02.5 版，不动）+ 同一 block
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}"
    # 裸跑臂：仅节点+来源 + 一句引导
    bare = f"{BLOCK}\n\n请给出你对这条事实的核验结论和理由。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, f"prompt-stage025-{NODE_TAG}.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    # 一致性校验：三臂的 BLOCK 段必须逐字相同
    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert BLOCK in txt, f"{name} 缺少统一 BLOCK 段"
    print(f"[gen] BLOCK 段 sha={sha(BLOCK)}（三臂共用，唯一变量=脚手架）")
    print("[gen] 底座臂 P3_VERIFY 正源 sha(前16)=", sha(baseline))
    print("[gen] 节点:", NODE_ID, "| 预期正确答案: degraded（无直接支持/经验事实不适用/无多源精确一致，但逻辑自洽）")


if __name__ == "__main__":
    main()
