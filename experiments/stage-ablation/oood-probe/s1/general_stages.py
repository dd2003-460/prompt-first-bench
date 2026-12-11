# s1/general_stages.py — general 思考动作分阶段注入（2026-12-11）
#
# D 指令：质疑 / 清洗信息和数据 / 反思，作为 prompt 分阶段喂进状态机主线三阶段，
# 不是一次性全塞、也不塞进 rework 单轮（单轮没意义，价值在多轮重复）。
#
# 模块化 / 解耦设计：
#   - 三段片段独立在本文件，核心阶段 prompt（P1H_INDEX / P3_VERIFY / P4）字节不动。
#   - 开关 use_general_stages 默认 False = 行为与现状字节级一致（保 I1-I5 基线）。
#   - 三个渲染点各追加对应片段（见 s5_mixins._decompose_layer / s5_pipeline.verify_node /
#     synthesis.synthesize_answer），追加式、可消融 with/without 对照。
#
# 片段刻意写短：代码内多处实证 27b 对软性长 prompt 遵循差（T2c：软性自查 0/3），
# 长指令会被忽略，短指令 + 硬判据才有效。

_GENERAL_ON = False


def set_enabled(on: bool) -> None:
    """由 DecompStateMachine.__init__ 调用，线程 cfg.use_general_stages 到本模块级开关。"""
    global _GENERAL_ON
    _GENERAL_ON = bool(on)


def is_enabled() -> bool:
    return _GENERAL_ON


# 分解阶段（P1H_INDEX，每轮）→ 质疑：框架/前提/正交/完备
DECOMP_FRAGMENT = (
    "\n\n【质疑（分解前先自问，不通过则调整本轮分解）】\n"
    "1. 本轮分解的框架对不对？父节点的前提是否成立、是否被题目隐含推翻？\n"
    "2. 子维度是否正交？两个维度能否互相推出（能 = 不正交，合并或删）？\n"
    "3. 是否漏了候选族/大类？（对照侦察结果，别只列想到的那几个）\n"
)

# 核验阶段（verify_node，每轮）→ 清洗数据和信息：去噪/去伪/去重/来源强度
VERIFY_FRAGMENT = (
    "\n\n【清洗（核验前先自问）】\n"
    "1. 来源是否与该 claim 主题相关？不相关 = 无可用外部证据，不得记为支持。\n"
    "2. 数值是否重复计数/口径混淆（同一量两处不同单位或定义）？\n"
    "3. 证据强度：直接支持 / 间接支持 / 仅逻辑自洽？据此定档，不夸大。\n"
)

# 综合阶段（synthesize_answer，末尾一次）→ 反思：可辩护性/自指环/过早收口
SYNTH_FRAGMENT = (
    "\n\n【反思（收口前自问）】\n"
    "1. 每个关键结论能否被 fact table 的节点直接支撑？撑不住的标 [未证实]。\n"
    "2. 是否存在自指环（结论只是复述前提、没引入新信息）？\n"
    "3. 是否过早收口——还有未核验的高影响节点却已给出终值？\n"
)
