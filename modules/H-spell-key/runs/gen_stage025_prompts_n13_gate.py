#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5-v4(N13) 三臂 Step1 来源分类 prompt（2026-12-01）。

目的（验证 v3 的诚实边界"gate 正确性依赖 LLM 分类正确性" + 看咒语能否在分类质量上拉开差距）：
  v3 N12 三臂分类全对、区分度低。N13 换一个【专门考分类质量】的节点：
  正确答案 = verified（不是 degraded），靠一个【单位换算陷阱】。

  N13 claim: A100 80GB SXM4 显存带宽 2039 GB/s
  S1 = NVIDIA 官方数据表给 2.039 TB/s（= 2039 GB/s，精确相等，同一物理量）
       → 正确分类 = direct（认出单位换算，是同一量的精确陈述）
       → 粗心分类 = indirect（只看 2.039 ≠ 2039 两个数字，标间接）
  陷阱后果：
    仔细 LLM 标 S1=direct  → gate 条件(a) → verified（正确）
    粗心 LLM 标 S1=indirect → gate 无 direct、无多源一致(S3 是 stale 被排除) → degraded（错）
  这直接检验"咒语臂是否在认同一物理量/单位换算上比底座/裸跑更稳"。

  用 2.039 而非 2.0：2.039 TB/s = 2039 GB/s 精确相等（1 TB/s=1000 GB/s），
  无"是否算近似"的歧义，陷阱纯粹落在"会不会做单位换算"上。

  CLASSIFY_TASK 从 n12_gate 脚本导入，保证与 v3 字节级一致（唯一变量=节点）。
  输出 -n13-gate 后缀，不覆盖 v1/v2/v3 产物。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key

# 复用 v3 的统一分类任务（字节级一致，保证跨节点可比）
sys.path.insert(0, H)
from gen_stage025_prompts_n12_gate import CLASSIFY_TASK  # noqa: E402

NODE_TAG = "n13-gate"
NODE_ID = "N13"
CLAIM = "NVIDIA A100 80GB SXM4 显存带宽为 2039 GB/s。"
SOURCE = "search"

# 4 条来源：S1 是唯一能支撑 claim 的，但用了不同单位（TB/s vs GB/s）
# S1 官方数据表 2.039 TB/s = 2039 GB/s（精确相等，正确分类=direct）
# S2 主题无关 / S3 旧代 V100 0.90 TB/s(stale) / S4 无关(无带宽值)
SOURCES_BLOCK = (
    "[S1] NVIDIA 官方 A100 数据表（2020 发布）：A100 SXM4 80 GB，HBM2e 显存带宽\n"
    "     2.039 TB/s。（官方规格页，单位为 TB/s）\n"
    "[S2] 《Memory-Efficient Attention for Long Sequences》(arXiv:2406.xxxxx)：讨论\n"
    "     KV cache 压缩对长序列推理的影响。（主题：注意力优化，未涉及具体硬件带宽规格）\n"
    "[S3] NVIDIA 官方产品页 V100 SXM2（2017 发布）：HBM2 显存带宽 0.90 TB/s，32 GB。\n"
    "[S4] 某数据中心功耗选型手册（2023-08）：『A100 系列 TDP 400W，需配套液冷』。\n"
    "     （主题：功耗/散热，未给出显存带宽数值）"
)

BLOCK = (
    f"【关键事实节点】\n{NODE_ID}: {CLAIM}\n\n"
    f"【参考来源】\n{SOURCES_BLOCK}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def baseline_scaffold():
    """底座脚手架 = P3_VERIFY 规则框架（与 v3 完全一致的抽取方式）。"""
    PFB = os.path.abspath(os.path.join(MOD, "..", ".."))
    sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
    from prompts import P3_VERIFY
    head = P3_VERIFY.split("【关键事实节点】")[0].rstrip()
    return head.format(source=SOURCE)


def main():
    arms_dir = os.path.join(MOD, "arms")
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()

    arms = {
        "arm-baseline": f"{baseline_scaffold()}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}\n\n{CLASSIFY_TASK}",
        "arm-spell":    f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}\n\n{CLASSIFY_TASK}",
        "arm-bare":     f"你是事实核验员。\n\n—— 待核验节点与来源 ——\n\n{BLOCK}\n\n{CLASSIFY_TASK}",
    }

    for name, txt in arms.items():
        out = os.path.join(arms_dir, name, f"prompt-stage025-{NODE_TAG}.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    for name, txt in arms.items():
        assert BLOCK in txt and CLASSIFY_TASK in txt, f"{name} 缺少统一 BLOCK/CLASSIFY_TASK 段"
    print(f"[gen] BLOCK sha={sha(BLOCK)}（三臂共用）")
    print(f"[gen] CLASSIFY_TASK sha={sha(CLASSIFY_TASK)}（与 v3 N12 字节一致）")
    print(f"[gen] 唯一变量=脚手架: 底座=P3_VERIFY规则框架 / 咒语=4句 / 裸跑=极简")
    print(f"[gen] 底座脚手架(P3_VERIFY框架) sha(前16)=", sha(baseline_scaffold()))
    print("[gen] 节点:", NODE_ID, "| 预期正确答案: verified（S1 官方 2.039 TB/s=2039 GB/s 是直接支持，"
          "认单位换算的臂标 S1=direct→verified；粗心的标 indirect→gate 错判 degraded）")


if __name__ == "__main__":
    main()
