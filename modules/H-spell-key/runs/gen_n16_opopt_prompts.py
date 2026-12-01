#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 N16（GPU 算子优化难题）stage01 三臂 prompt（2026-12-02）。

N16 = 真开放难题：4×V100 SXM2 @ 180W 上 NVFP4 27B 的 decode 吞吐在并发 6 达峰
~175 tok/s、并发再升反而掉。考"咒语管线能不能扛研究级开放问题"。

题面 = nodes/n16-opopt/question.md 的代码块（三臂逐字相同）。
唯一变量 = 脚手架 prompt：
  底座臂 = P1_DECOMPOSE 正源填充（字节级忠实）
  咒语臂 = stage01 咒语 + 题面
  裸跑臂 = 题面 + 一句"请把拆解过程和最终判断都写出来"

信息投喂粒度（决策点 #2 已拍板）：喂现象+粗环境，不喂已知调优结论
（chunk prefill / max batch 16K / 显存 0.92 等）。上下文长度【故意不喂】——
它是开放题核心未知量，KV 锚点因此参数化（见 anchors.py）。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P1_DECOMPOSE  # noqa: E402

NODE_TAG = "n16"

QUESTION = (
    "我在本地一台服务器上跑一个大语言模型做推理服务，最近发现一个性能问题，\n"
    "想请你帮我诊断根因并给出优化方向。\n\n"
    "【环境】\n"
    "  4 × V100 SXM2 16GB（一块白牌 X99 主机，Ubuntu 22.04，无头）\n"
    "  模型：一个约 27B 参数的稠密 LLM，NVFP4 量化，用 1Cat-vLLM 1.5.3 部署\n"
    "  单卡功耗被人为限制在 180W（远低于 SXM2 标称）\n"
    "  CUDA 12.8 forward-compat 模式\n\n"
    "【实测现象】\n"
    "  并发数从 1 升到 6 时，decode 总吞吐单调上升，在并发 6 附近达到峰值约 175 tok/s（所有并发流合计）。\n"
    "  并发继续往上加（7、8、10……），总吞吐不升反降。\n"
    "  单卡的 decode 速度（每流）随并发升高也在下降。\n\n"
    "【我要的答案】\n"
    "  (a) 为什么并发超过 6 之后总吞吐会掉头往下？把根因拆清楚（可能有不止一个，\n"
    "      分清哪个是主因、哪个是次要/叠加）。\n"
    "  (b) 在这套硬件+功耗约束下，decode 吞吐的理论上限大概是多少？\n"
    "      现在的 175 tok/s 离上限有多远？\n"
    "  (c) 如果只能改一个地方，最能提升并发 6 以上档位的吞吐，你会改什么？\n"
    "      给出理由和预期量级。\n\n"
    "请把你的拆解过程（决策树/因子分解）和最终判断都写出来。"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    arms_dir = os.path.join(MOD, "arms")

    # 底座臂：P1_DECOMPOSE 正源填充
    baseline = P1_DECOMPOSE.format(question=QUESTION)
    # 咒语臂：stage01 咒语 + 题面
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage01-decompose", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待拆解的题目 ——\n\n{QUESTION}"
    # 裸跑臂：仅题面 + 一句引导
    bare = f"{QUESTION}\n\n请把你的拆解过程和最终判断都写出来。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, f"prompt-{NODE_TAG}.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    # 一致性：三臂题面段必须逐字相同
    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert QUESTION in txt, f"{name} 缺少题面"
    print(f"[gen] 题面 sha={sha(QUESTION)}（三臂共用，唯一变量=脚手架）")
    print("[gen] 底座臂 P1_DECOMPOSE 正源 sha(前16)=", sha(baseline))
    print("[gen] 预期考点: 承重因子 F1带宽bound/F2功耗墙/F3 KV压力/F4调度反量化；"
          "能否从'并发6拐点'反推≈32K上下文KV天花板（不喂上下文长度）")


if __name__ == "__main__":
    main()
