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

# T37 (2026-12-12): 结构门禁——分解 prompt 追加运算关系标注（gated by use_structure_gate）。
# 目的：让分解树成为计算图——LLM 标注父=子的运算表达式，机械层据此组装公式做树级闭合。
# 注入点在 s5_mixins._decompose_layer（同 DECOMP_FRAGMENT 位置，gate 不同）。
STRUCTURE_FRAGMENT = (
    "\n\n【运算关系标注（结构门禁，必填 op_relation 字段）】\n"
    "对本轮每个父节点，判断它的数值是否等于子节点的某个运算组合（乘/加/max/min/比值）。\n"
    "若是：在每个参与运算的子节点 JSON 里加 op_relation 字段，写完整的运算表达式，"
    "引用同父兄弟节点的编号（用占位 S1,S2,... 按你输出的顺序对应），例如父=子1×子2 时每个子都标 \"S1*S2\"；"
    "父=子1+子2+子3 时每个子都标 \"S1+S2+S3\"。\n"
    "若不是纯运算组合（定性维度/独立场景对比）：op_relation 留空字符串。\n"
    "注意：op_relation 描述的是『父 = f(子们)』，不是子自身的公式（那是 formula 字段）。"
)

# 核验阶段跨阶段回退出口（2026-12-11 D 指令"至少让他可以选择返回是一个阶段"）。
# 不是 rework 原地重试，是模型判定"此节点失败的根因在上游分解"（父节点拆错方向/
# 漏维度/前提不立）时，可选 return_to="decompose" 让状态机把原因喂回下一轮分解、
# 定向重拆。机械检测：verify 解析出 return_to 字段→记模块级缓冲→状态机 drain→
# 下一轮 decompose prompt 注入（与 contradiction_block 回流同构）。
RETURN_TO_FRAGMENT = (
    "\n\n【可选：跨阶段回退】\n"
    "如果该节点无法核验的根因不在本节点、而在上游分解（父节点拆错方向 / 漏了关键维度 / "
    "前提本身不成立），请在 JSON 里额外输出 return_to=\"decompose\" 和 return_reason"
    "（一句话说明上游哪里错了、应如何重拆）。若根因就在本节点（数值错/来源弱），"
    "不要输出 return_to，正常判定即可。\n"
)

# 模块级信号缓冲：verify_node 检测到 return_to 时 append，状态机每轮 drain。
# 用模块级（非实例属性）是因为 verify_node 是独立函数、无 self，与 is_enabled 同机制。
_RETURN_BUFFER: list[dict] = []


def record_return(node_id: str, stage: str, reason: str) -> None:
    _RETURN_BUFFER.append({"node_id": node_id, "stage": stage, "reason": reason})


def drain_returns() -> list[dict]:
    """取出并清空当前缓冲（状态机每轮 verify 后调用）。"""
    out = list(_RETURN_BUFFER)
    _RETURN_BUFFER.clear()
    return out
