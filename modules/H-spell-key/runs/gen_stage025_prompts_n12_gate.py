#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5-v3(gate) 三臂 Step1 来源分类 prompt（2026-12-01）。

设计（承接用户"把规则改成独立的 node 节点验证"）：
  v2 暴露：底座臂(完整 P3_VERIFY) 3/3 判 verified，违反了自己 prompt 的经验事实排除条款
  —— 规则埋在自然语言里靠 LLM 自觉，在需精细判断处被选择性忽略。

  v3 把判定规则抽成【独立确定性节点 ValidityGate(compare/validity_gate.py)】：
    LLM 只做它擅长的【有界分类任务】(每条来源标 type/抽数值/判独立性)，
    最终判定 verified/degraded/failed 由 ValidityGate 机械套用规则得出，LLM 无法绕过。

  三臂唯一变量 = 脚手架(底座规则框架 / 咒语4句 / 裸跑极简)。
  BLOCK(节点+来源) 与 CLASSIFY_TASK(分类任务+输出schema) 三臂逐字相同。
  复用 N12 节点(正确答案=degraded)，输出 -n12-gate 后缀，不覆盖 v1(N07)/v2(N12)。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P3_VERIFY  # noqa: E402

NODE_TAG = "n12-gate"
NODE_ID = "N12"
CLAIM = "NVIDIA H100 SXM5 单卡 HBM3 显存带宽为 3.35 TB/s。"
SOURCE = "search"

# 与 v2 N12 完全相同的 4 条来源（无任何一条直接陈述 3.35）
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

# ---- 统一的分类任务 + 输出 schema（三臂逐字相同，属于"任务定义"非"脚手架"）----
CLASSIFY_TASK = (
    "—— 你的任务（只分类，不下最终判定）——\n"
    "对上述每条参考来源做分类，并抽取数值。你【只需要】完成来源分类；\n"
    "最终判定(verified/degraded/failed)由下游确定性节点根据你的分类计算，\n"
    "你【不需要也不应该】给出最终判定。\n\n"
    "来源 type 取值（五选一）：\n"
    "  direct        来源明确陈述 claim 所问量的确切数值，且口径一致（精确到该量、形态匹配）\n"
    "  indirect      来源相关，但只给间接/近似/折损/量级数值，或未精确到 claim 所问的量\n"
    "  irrelevant    来源主题/领域与该 claim 不匹配\n"
    "  contradictory 来源明确给出与该 claim 矛盾的数值/结论\n"
    "  stale         来源讲的是旧一代/已废弃的对象（如上一代硬件）\n\n"
    "只输出一个 JSON 对象，不要输出任何其他文字：\n"
    "{\n"
    '  "claim_is_empirical": true/false,\n'
    "    // 该claim是否为经验事实(具体参数值/价格/版本号/API默认值/发布日期)，而非可从第一性原理/数学/题面严格推出\n"
    '  "logic_ok": true/false,\n'
    "    // 该claim逻辑/量纲/量级是否自洽\n"
    '  "sources": [\n'
    "    {\n"
    '      "id": "S1",\n'
    '      "type": "direct|indirect|irrelevant|contradictory|stale",\n'
    '      "independent": true/false,\n'
    "        // 是否独立于其他来源（同一机构/同一原始数据的转述不算独立）\n"
    '      "value_num": 数值或null\n'
    "        // 该来源给出的、与claim同一物理量的数值(如TB/s)；未给该量则null\n"
    "    }\n"
    "    // 每条来源一项，共4项\n"
    "  ]\n"
    "}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def baseline_scaffold():
    """底座脚手架 = P3_VERIFY 的规则框架（去掉它自带的节点/来源/verdict-JSON 段）。

    P3_VERIFY 结构：[角色+三步+判定规则+经验事实排除条款+来源标记] + [节点] + [来源] + [verdict JSON]。
    取 "【关键事实节点】" 之前的部分作为脚手架（保留全部规则框架），节点/来源改用统一 BLOCK，
    verdict JSON 改用统一 CLASSIFY_TASK。这样底座臂 = "完整 prompt 的框架 + 有界分类输出"。
    """
    head = P3_VERIFY.split("【关键事实节点】")[0].rstrip()
    head = head.format(source=SOURCE)   # 填充 {source}
    return head


def main():
    arms_dir = os.path.join(MOD, "arms")
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()

    # 三臂结构统一：[脚手架] + BLOCK + CLASSIFY_TASK（BLOCK 与 CLASSIFY_TASK 逐字相同）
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

    # 一致性校验：BLOCK 与 CLASSIFY_TASK 三臂逐字相同
    for name, txt in arms.items():
        assert BLOCK in txt and CLASSIFY_TASK in txt, f"{name} 缺少统一 BLOCK/CLASSIFY_TASK 段"
    print(f"[gen] BLOCK sha={sha(BLOCK)}（三臂共用）")
    print(f"[gen] CLASSIFY_TASK sha={sha(CLASSIFY_TASK)}（三臂共用）")
    print(f"[gen] 唯一变量=脚手架: 底座=P3_VERIFY规则框架 / 咒语=4句 / 裸跑=极简")
    print(f"[gen] 底座脚手架(P3_VERIFY框架) sha(前16)=", sha(baseline_scaffold()))
    print("[gen] 节点:", NODE_ID, "| 预期正确答案: degraded（由 ValidityGate 机械判定，不靠 LLM）")


if __name__ == "__main__":
    main()
