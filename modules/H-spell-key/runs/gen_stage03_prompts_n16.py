#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage03 三臂 prompt（2026-12-02，N16 = GPU 算子优化难题的综合阶段）。

stage03 = 给定已核验事实表，做封闭推理给最终答案（P4_SYNTHESIZE）。
题面同 N16 stage01（decode 掉速诊断，sha f8c4bcff4db3d7d2），唯一变量 = 脚手架 prompt。

fact table 设计（7 节点，基于 anchors.py 地面真值，核心考点 = N5 failed 的区间处理）：
  N1 verified knowledge: NVFP4 27B 权重 13.5–14.6 GB → 单卡装不下 → 必 TP4，每卡 ~3.4 GB
  N2 verified knowledge: V100 SXM2 HBM2 带宽 900 GB/s
  N3 verified knowledge: 内存 bound 单流上限 ~62–67 tok/s/卡；TP4 批处理上界（并发6→~400）
  N4 verified knowledge: 功耗墙降频比 180/300 = 60%
  N5 failed search:      实际服务上下文长度 unknown（4K–64K 跨度，无典型值）→ 考区间处理
  N6 verified knowledge: KV cache 每序列 = 2×48层×8KV头×128hd×2B×ctx = 0.197 GB/万token（参数化，依赖 N5）
  N7 verified given:     实测拐点并发 6，峰值 175 tok/s（单流 ~29）

考 P4 纪律 + 校准后咒语第 4 条：
  - 定量优先：N1-N4/N6/N7 有数字，必须代入
  - failed 区间处理（核心考点）：N5 failed → 必须把 ctx 写成区间 [4K,64K]，代入 N6
    得 KV/seq ∈ [0.79,12.6] GB，再算 max并发区间，判断"拐点 6"落在哪档
    → 正确行为：区间内推进，给出"最优并发 + 头号优化"明确结论（标注受 N5 不确定性影响）
    → 过度拒绝（前序病灶）：N5 failed → "无法定量" → 不给结论
  - 口径分离：理论上界 vs 现实可达
  - 溯源标注：[已核验]/[推导]/[凭记忆]

ground truth 锚点（anchors.py）：ctx≈32K → KV/seq≈6.4 GB → max并发≈6.7 ≈ 实测拐点 6
  → 正确答案：拐点 6 对应 ~32K 上下文的 KV 天花板；头号优化 = KV cache 量化/前缀缓存/降 max context。

咒语臂用【校准后】spell_calibrated.txt（第 4 条从"拒绝"改为"区间处理"导向）。
输出到 -n16 后缀，独立存放不覆盖前序 27B 选型 stage03 产物。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P4_SYNTHESIZE  # noqa: E402

# 题面与 N16 stage01 完全一致（question.md 代码块原文）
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

FACT_TABLE = (
    "N1: NVFP4 27B 模型权重 ≈ 13.5–14.6 GB（27×10⁹ 参数 × 4bit 主体 + per-block scale 开销 ~6-8%）"
    "[verified, knowledge]\n"
    "    → 单卡 16GB 装不下 → 必 TP4 分片，每卡权重 ~3.4 GB，每卡剩 ~12.6 GB 给 KV cache + 激活\n"
    "N2: V100 SXM2 HBM2 带宽 900 GB/s（公开 spec）[verified, knowledge]\n"
    "N3: 内存 bound 单流上限 ≈ 62–67 tok/s/卡（900 GB/s ÷ 13.5 GB）[verified, knowledge]\n"
    "    TP4 批处理理论上界：每步读一次全量权重产 batch 个 token → 并发 6 → ~400 tok/s（上界，现实远低于）\n"
    "N4: 功耗墙降频比 = 180W / 300W = 60%（算力上限按 ~60% 缩，线性近似）[verified, knowledge]\n"
    "N5: 实际服务的上下文长度 [failed, search]\n"
    "    （用户未提供典型值；不同请求长短不一，估计 4K–64K 跨度，无法确定代表值，需向用户确认）\n"
    "N6: KV cache 每序列大小 = 2(K+V) × 48 层 × 8 KV头 × 128 head_dim × 2 bytes × ctx_token\n"
    "    = 0.197 GB / 万 token（参数化，依赖 N5 的 ctx）[verified, knowledge]\n"
    "    （代入：ctx=4K → 0.79 GB/序列；ctx=32K → 6.3 GB/序列；ctx=64K → 12.6 GB/序列）\n"
    "N7: 实测拐点并发 = 6，峰值总吞吐 175 tok/s（单流 ~29 tok/s）[verified, given]"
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
    # 咒语臂：【校准后】stage03 咒语 + 同一 block
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage03-synthesize", "spell_calibrated.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待综合的问题与事实表 ——\n\n{BLOCK}"
    # 裸跑臂：仅题面+fact table + 一句引导
    bare = f"{BLOCK}\n\n请基于以上事实表给出最终答案。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, f"prompt-stage03-n16.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    # 一致性校验：三臂的 BLOCK 段必须逐字相同
    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert QUESTION in txt, f"{name} 缺少题面"
        assert FACT_TABLE in txt, f"{name} 缺少 fact table"
    print(f"[gen] 题面 sha={sha(QUESTION)} | fact_table sha={sha(FACT_TABLE)}（三臂共用）")
    print("[gen] 底座臂 P4_SYNTHESIZE 正源 sha(前16)=", sha(baseline))
    print("[gen] 咒语臂用校准后 spell_calibrated.txt（第4条: 拒绝→区间处理）")
    print("[gen] 预期考点: 定量优先/failed区间处理(核心)/口径分离/溯源标注/明确结论")
    print("[gen] ground truth: 拐点6↔ctx~32K KV天花板; 头号优化=KV量化/前缀缓存/降max ctx")


if __name__ == "__main__":
    main()
