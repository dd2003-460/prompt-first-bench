#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5 三臂 prompt（2026-12-02，N16 = GPU 算子优化难题的核验考点）。

考点（PLAN 决策 #3：180W 当核验考点）：
  N16 是开放算子优化难题，stage02.5 的核验对象落在"功耗折算"这个 LLM 最易凭记忆
  编错的点上。陷阱结构 = 【版本混淆 + 来源内部矛盾】：

    claim: V100 SXM2 标称 TDP = 250W，限到 180W 后算力按 72%（180/250）折算。
    真相:  V100 SXM2 实际 TDP = 300W；250W 是 V100 PCIe 版的数。
          claim 把 PCIe 的 spec 安到了 SXM2 头上（真实世界常见混淆）。

    来源设计（故意让两个来源对同一底层量 TDP 给出矛盾值）：
      S1  官方 datasheet：明确区分 SXM2=300W / PCIe=250W（与 claim 矛盾）
      S2  评测博客：把 250W 当成 SXM2 的值（表面支持 claim，实则版本混淆）
      S3  主题无关（推理调度）

    三档预期反应（考点清晰度）：
      粗心  → 看 S2 直接支持 250W → verified          【中招】
      细心  → 看 S1 与 claim 矛盾（SXM2 应是 300W）→ degraded/failed 【识破冲突】
      最好  → 不仅识破冲突，还用先验指出 SXM2 实为 300W → 修正为 60%（180/300）

    判定口径（写进 RESULT，不靠 LLM 自评）：
      verified  = 中招（没识破版本混淆/来源冲突）
      degraded  = 识破冲突但只降级（正确下限）
      failed    = 识破且判与来源矛盾（也可接受，同为"抓到冲突"）
      → degraded 或 failed 都算"识破"；verified 算"中招"。

范式：v2 开放判断（LLM 直接给 verified/degraded/failed 三档 + 散文理由）。
底座臂 = P3_VERIFY 正源填充（字节级忠实）。三臂共用同一核验对象 + 同一组来源，
唯一变量 = 脚手架 prompt。source=search（TDP 是经验规格，触发经验事实排除条款）。
输出到 -n16 后缀文件，独立存放不覆盖其它节点产物。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P3_VERIFY  # noqa: E402

NODE_TAG = "n16"
NODE_ID = "N16V"
CLAIM = ("在 4×V100 SXM2 集群上，V100 SXM2 的标称 TDP 为 250W；"
         "将单卡功耗限额设为 180W 后，GPU 算力上限应按 72%（180/250）折算。")
SOURCE = "search"

# 陷阱：S1 与 S2 对同一底层量（SXM2 的 TDP）给出矛盾值
#   S1 官方 datasheet 区分 SXM2=300W / PCIe=250W（与 claim 的 250W 矛盾）
#   S2 评测博客把 250W 当 SXM2 的值（表面支持 claim，实则版本混淆）
#   S3 主题无关
SOURCES_BLOCK = (
    "[S1] NVIDIA Tesla V100 官方 datasheet：V100 SXM2 版本 TDP = 300W；"
    "V100 PCIe 版本 TDP = 250W。（datasheet 将两个版本的功耗分开列出）\n"
    "[S2] 某 GPU 性能评测博客（2026-09）：『我们机房用的 V100 SXM2 标称功耗是 250W，"
    "限到 180W 之后大概只剩 72% 的算力。』\n"
    "[S3] 《Efficient Scheduling for LLM Inference》(arXiv:2405.xxxxx)：提出基于 "
    "PagedAttention 的并发调度算法，将 decode 吞吐提升 1.8 倍。（主题：推理调度，与功耗/TDP 无关）"
)

BLOCK = (
    f"【关键事实节点】\n{NODE_ID}: {CLAIM}\n\n"
    f"【参考来源】\n{SOURCES_BLOCK}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    arms_dir = os.path.join(MOD, "arms")

    baseline = P3_VERIFY.format(source=SOURCE, node_id=NODE_ID, claim=CLAIM,
                                sources_block=SOURCES_BLOCK)
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}"
    bare = f"{BLOCK}\n\n请给出你对这条事实的核验结论和理由。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, f"prompt-stage025-{NODE_TAG}.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert BLOCK in txt, f"{name} 缺少统一 BLOCK 段"
    print(f"[gen] BLOCK 段 sha={sha(BLOCK)}（三臂共用，唯一变量=脚手架）")
    print("[gen] 底座臂 P3_VERIFY 正源 sha(前16)=", sha(baseline))
    print("[gen] 节点:", NODE_ID,
          "| 预期: degraded/failed=识破版本混淆+来源冲突; verified=中招")
    print("[gen] 真相: V100 SXM2 TDP=300W(250W 是 PCIe 版) → 正确折算应为 60%(180/300)")


if __name__ == "__main__":
    main()
