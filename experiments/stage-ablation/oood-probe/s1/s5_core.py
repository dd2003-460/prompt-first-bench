"""s5_core.py — s5 纯函数+数据类层 (M 层拆分 2026-12-11).

从 s5_state_machine.py 抽出: 目标函数/leak 检测/工作点/判官等纯函数 +
State/NodeRecord/SMResult 数据类。DecompStateMachine 类留在 s5_state_machine.py
(run() 主循环单列, 验收豁免项)。s5_state_machine 顶部 re-export 本模块全部公开名
→ 外部 import 面不变 (M2 接口冻结)。
"""
import json
import prompts  # prompt 单一来源（常量 + 模板函数）
from prompts import EDGE_TYPE_PROMPT, EDGE_PREDICT_PROMPT
import math
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from harness_backend import call_llm  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
from s5_pipeline import (
    _extract_json, _perturb, decompose, gap_check,
    search_node, verify_node,
)

# AC7 可复现（2026-11-16）：SM_SEED 环境变量固定随机采样（默认 -1 = 不固定，向后兼容）。
# random 是单例模块，这里 seed 后 line 355 局部 `import random` 拿到的也是同一全局状态。
import os as _os
import random as _random
_SM_SEED = int(_os.environ.get("SM_SEED", "-1"))
if _SM_SEED >= 0:
    _random.seed(_SM_SEED)


# ─────────────────────────────────────────────
# 防泄漏
# ─────────────────────────────────────────────

class LeakError(RuntimeError):
    pass


def extract_entities(question: str) -> set[str]:
    """提取题目关键实体（用于 leak_check）。
    
    防泄漏的目标: 子节点 claim 不应回显题目的"问句结构"或"待求答案"，
    但可以引用题目给定的约束/参数（如 qwen3-27b, 32K, <3s/token）。
    所以只提取"问句部分"的实体（问号前的核心疑问词 + 比较对象），
    不提取"条件部分"的实体。
    
    简化策略: 取题目中出现在"？"之前的最后一段（即真正在问什么），
    从中提取实体。条件/参数不算泄漏。
    """
    # 找最后一个问号前的片段（中文用 ？ 或 ?）
    segments = re.split(r'[？？]', question)
    if len(segments) > 1:
        # 取含问号的完整句（最后一个 segment 之前）
        last_q_seg = segments[-2] if len(segments) >= 2 else question
        # 只从"问"的部分提取
        target = last_q_seg
    else:
        target = question
    
    entities = set()
    # 英文专名
    for m in re.finditer(r'\b[A-Z][a-zA-Z0-9\-]{3,}\b', target):
        entities.add(m.group().lower())
    # 中文: 4-gram
    for m in re.finditer(r'[\u4e00-\u9fff]{4,}', target):
        seg = m.group()
        for i in range(len(seg) - 3):
            entities.add(seg[i:i+4])
    # 数字+单位
    for m in re.finditer(r'\d+[A-Za-z%]+|\d+\.\d+', target):
        entities.add(m.group().lower())
    return entities


def leak_check(output_text: str, entities: set[str]) -> list[str]:
    """检查 output_text 是否包含题目实体。返回命中的实体列表。
    
    策略（v17→T53 教训 + smoke test 修正）：
    - 英文/数字实体 (qwen3-27b, bf16, int8, 32k): 题目给定约束，引用正常 → 不拦
    - 中文 4-gram: 短的是参数名（显存容量），长的是问句结构 → 只拦 ≥8 字连续中文
    真正的泄漏 = 子节点 claim 回显了题目的"待求关系"（如"比X高多少百分比"），
    这表现为 >8 字的中文短语完整出现。
    """
    hits = []
    lower = output_text.lower()
    for ent in entities:
        # 跳过纯英文/数字实体（给定约束，引用正常）
        if re.match(r'^[a-z0-9\.\-]+$', ent):
            continue
        # 中文实体: 只拦 ≥8 字（问句结构特征）
        if len(ent) >= 8 and ent in lower:
            hits.append(ent)
    return hits


# ─────────────────────────────────────────────
# 目标函数
# ─────────────────────────────────────────────

@dataclass
class ObjectiveConfig:
    """所有可调参数集中在此，bench 时扫参用。"""
    # J_decomp: 边际信息增益阈值
    # n-gram Jaccard 对中文 claim 天然偏低（不同表述重叠小），
    # 所以"低增益"的阈值要比直觉高。0.5 = "新节点和已有节点平均只有 50% 以下重叠才算有增益"
    gain_threshold: float = 0.50
    # J_verify: 核验质量阈值
    verify_threshold: float = 0.85
    # J_stop: 全局收敛
    stop_rounds: int = 2              # 连续 N 轮 gain < threshold → 停
    max_rework: int = 3  # D 12-10: rework 要多，3 次；每次必须广泛搜索（≥5 角度）
    max_nodes: int = 150              # 硬顶（安全阀；v17 是无限→1930）
    max_depth: int = 4                # 最大层级深度（3-4 层 × 6-10 节点 ≈ 几十~百级）
    # TASK-SM-GOLD-FULL-DESIGN #1 (D 2026-12-20): 深度只由边际增益门控制，删 max_depth 硬墙。
    # 开时：lv_max >= max_depth 不再 break；frontier 中增益 < gain_threshold 的节点
    # 自然退出（不再生子），增益高的继续深挖。默认关 = 行为字节级不变。
    use_gain_depth_gate: bool = False
    # T28 (2026-12-26, D 四问): 节点定义闭合 + 真叶子判定。
    # 开时 run 末尾 (final-verify-drain + tier-gate 之后): ① verified 缺定义叶子
    # 定向检索+LLM 合成回填 (每节点 ≤1 次, 失败降级 undefined-accepted 显式落盘);
    # ② 全叶子打 stop_reason 标签 (atomic/undefined/wpoint/budget/unresolved)。
    # 默认关 = 行为字节级不变。
    use_def_closure: bool = False
    # TASK-SM-GOLD-FULL-DESIGN #3 (D 2026-12-20): 分支均衡 frontier 选择。
    # 开时正常路径 frontier 不再取"最大层全展开"，改用 balanced_frontier_select
    # （分支深度 deficit + 公式变量缺口排序取 top-k）。治 anti-r4 实测病灶：
    # 厚分支正反馈霸占算力、薄分支（可靠性/热/算子链）饿死。
    # 默认关 = 行为字节级不变。
    use_balanced_frontier: bool = False
    balanced_frontier_k: int = 12      # 每轮最多展开多少个候选（>0 才生效）
    balanced_gap_weight: float = 0.5   # 公式变量缺口在 score 里的权重
    # v3 (S56, D 2026-12-21): L1 配额制。v2 实测 62 个 L1 根中 60 个仅 1-2 节点、
    # 永久饿死——绝对 deficit 不随候选数缩放，富分支 400+ 候选淹没穷分支 1-2 候选。
    # 开时（>0）：每轮预留 l1_quota 个名额给最薄的 L1 分支（每分支 1 个，
    # 按该分支总节点数升序取），其余名额照旧按 score 排序。0 = 关闭（行为不变）。
    l1_quota: int = 0
    # v3 (S57/S58, D 2026-12-21): 域 KB 注入 + 强制消费。机制通用（生成前对照
    # 参考事实、相关必须引用），内容在域文件（框架级、无答案）——过 L2 换题门禁。
    # 强制消费指令绕过生成空间缺口（D_crit 采访：模型排 #1 但不自发产出）。
    # 默认关 = 行为字节级不变。
    use_domain_kb: bool = False
    kb_path: str = ""
    # TASK-SM-LEVERAGE (D 2026-12-20): 杠杆层保护——Q4 压缩门 (gain<0.3 丢子节点)
    # 对 formula 含阈值/量化/条件结构的节点豁免。公式形状=敏感性函数形状:
    # 条件式 x>=T / floor() 量化 / min-max / 分段 = 决策可达域内有悬崖,
    # 局部增益低 ≠ 对决策不敏感 (微扰≠现实, 见 objfunc-signal-log 12-20)。
    # 默认关 = 行为字节级不变。
    use_leverage_protection: bool = False
    max_kids_per_parent: int = 8      # 单父节点子节点上限（正交维度数；2026-11-11 D 指出 18-21 是扁平化，正常应 ~6×6×6）
    # 2026-12-25 (D 问"只有 prompt gate 呢"): 防御层总开关——False 时跳过全部
    # 分解后过滤器（贡献剪枝/扇出上限/Q2 正交判重/Q4 压缩/gap_check/去重/necessary），
    # 只留 prompt gate (layer gate LLM 判正交+完备)。默认 True = 行为字节级不变。
    # 用途：测量防御层边际价值（探针 A 全防御 vs 探针 B 纯 prompt gate 单变量对比）。
    use_mechanical_filters: bool = True
    redundancy_penalty_beta: float = 3.0   # 2026-11-11 标定：full-pair mean Jaccard≈0.015 @n=117，β=3 使罚项≈5（structural 的 5%）；旧值 0.3 罚项仅 0.5，形同虚设
    # ── T-PR-15 修法（2610.33512 F_β 证据）：recall 型 S_α → recall×precision 型 ──
    fbeta_beta: float = 0.5          # β<1 偏向 precision（防同义变体刷分）
    necessary_judge_max_tokens: int = 600
    stop_criterion: str = "necessary"  # "gain"(v1 旧判据) | "necessary"(新判据: 本轮无必要节点→停)
    contribution_threshold: float = 0.10  # idea #45: 子项对目标函数边际贡献 < 此值 → 不展开（极小概率极大不稳定期望豁免）
    # ── E2 (2026-11-12): contribution 方差感知 ──
    contrib_samples: int = 1          # 每条 edge 采样次数（1 = 退化为现状单点估计）
    contrib_temperature: float = 0.0  # 采样温度（0.0 = 确定性，退化为现状）
    lambda_uncertainty: float = 1.0   # 不确定度系数：剪枝判据 = mean + λ·std < θ（λ越大越保守越难剪）
    stop_std_max: float = 0.06        # E4/P5: J_stop 方差上限（gain std > 此值 = 还在探索，不触发停止计数）。P5 CDF 回标 2026-11-12：8 样本（drb-1×3+drb-2×2+gpu×3，n_new=0 轮剔除）std_pop=0.056 → 取 1x σ；原 0.15 是拍脑袋值，比实测波动宽 2.7x，等于永不 reset
    # ── T20b (2026-12-03): 三改动开关，默认全关 = 行为与现状字节级一致（设计 t20-filter-fix-design-20261203.md）──
    use_contrib_predicate: bool = False  # 改动1: necessary 谓词从"新颖性(型号/数字)"改"对目标贡献(最终答案用不用这个具体值/判断)"
    use_inst_layer_sep: bool = False     # 改动2-i/ii: 实例化层分离——INST 节点（SKU 名+规格值双命中）作叶子不进 frontier，准入/约束子树豁免
    stop_by_density: bool = False        # 改动2-iii: 停止判据从 pass_rate 换边际信息密度（本轮新增 PROC 占比 < 阈值 连续 stop_rounds 轮 → 停）
    contrib_all_depth: bool = False      # 改动3: contribution 闸门从 L1-only 扩到全 frontier（辅助闸，E2 不确定度感知判据不变）
    density_stop_threshold: float = 0.5  # stop_by_density 用：本轮新增节点 PROC 占比低于此值计一轮（基线深层 INST 61% → PROC 0.39 < 0.5 触发）
    # ── T20c (2026-12-04): 工作点层四规则开关，默认全关 = 行为与现状字节级一致（设计 t20c-workpoint-fix-design-20261204.md）──
    # 根因更正：T20b 深层 INST 泄漏是"豁免洞"（is_admission_exempt 把一切非 cartesian 边整支豁免，
    # 含工作点子树）而非正则漏判。T20c 结构性规则为主修法，验收臂 = use_inst_layer_sep=True + 本组开关。
    use_workpoint_rule: bool = False     # 规则 W+B+E 联合：工作点分类器（SKU 族+主语位+计算痕迹三条件）+ 出生打标 + frontier 排除 + 豁免收窄（strict_admission_exempt）
    merge_workpoint_siblings: bool = False  # 规则 M: per-SKU 兄弟归并（依赖 use_workpoint_rule=True 才有 W 判定；单独开无效，实现时 assert）
    demote_formula_parents: bool = False  # 规则 F（可选加固，默认关）：父节点全部子都是工作点叶子且父自身嵌入单 SKU 计算值（W 的 1+3 条件）→ 父也叶子化
    wp_merge_jac_threshold: float = 0.5  # 规则 M 同轴阈值：骨架化后 3-gram Jaccard ≥ 此值才归并（2 正 2 负标定，暂定，R3）
    # 因子完备性门禁 (2026-12-14 lead): 对照模型自声明 objective 因子检查 L1 覆盖,
    # 比值型目标分母须为一等公民维度; 缺失带反馈重拆. 默认关.
    use_factor_gate: bool = False
    # ── T22 (2026-12-04): 端到端数值合成开关，默认关 = 行为字节级一致（诊断 t22 根因）──
    # 根因：SM 管线跑完只有因子/公式层节点树，P4 综合（synthesize_answer）只在 --synth 下
    # 跑、输出到单独 answer blob 不进树 → 树停在因子层，机判 L3b（扫树节点 claim 找锚点数字）
    # 查不到最终点值 → 0/7。本开关在分解跑完后补一步：从树抽三主链（decode/prefill/tco）
    # 结构 + 顶层公式 + token 画像(90:9:1@64K) + 硬件参数，让模型代入算出最终点值
    # （c_pass ¢/task + prefill:decode 占比 + tp_eff），落成新树节点（parent 指对应主链根）。
    # 关键（Lead 纠偏 2）：树里 N37/N38 的中间量是拍脑袋常数（T_prefill=1.15s / T_decode=0.05s
    # 硬编码），盲抽会复现 95.8% 错值 → 合成 prompt 的数值中间量必须从 token 画像 + 硬件推导
    # 的 canonical 口径（calc.py: prefill_FLOPS=594e12 / OUT_TOK=655 / t_decode 含 /n 每流除法），
    # 不代入树里的错常数。
    use_end2end_synthesis: bool = False
    # ── T24 (2026-12-04): 因子弹性 + 配置排名合成开关，默认关 = 行为字节级一致（诊断 t24-elasticity-gap-20261204.md）──
    # 根因（Lead 归因，已核一手事实）：T22 臂机判末端 3 锚点 MISS（elast_eta_bw/elast_mfu/rank_v100x8）
    # 是真内容缺口——分解 prompt（P1H_INDEX）只要求"每个子节点带具体数值/公式 + 正交 + 深度判据"，
    # 无任何"因子弹性/敏感度分析"层要求；T22 树里 11 个含"敏感"的节点全是模型自发分解出的
    # 错种类敏感性（硬件价格翻倍/残值率/电源效率/延迟占比），不是 gold 要的因子弹性
    # dln(c_pass)/dln(param)（η_bw 弹性 0.599 / MFU 弹性 0.401，gold 树 L5 有 SHARE 弹性份额体系）
    # + 配置排名（V100×8 c_pass=0.627 vs 3090×4 c_pass=0.681）。
    # 本开关在 T22 端到端合成后补一步：让模型对关键因子算弹性（数值微分 dln c_pass/dln param）
    # + 对 V100×8 与 3090×4 两配置各算 c_pass 对比排名，落成新树节点（source=synthesis, L5）。
    # 数值中间量全部来自 canonical 参数表（calc.py 同源），模型只做"代入+算术"；
    # 解析失败/算术越界时用 canonical 真值兜底（同 T22 pick() 模式，保证节点不落到垃圾值）。
    use_elasticity_synthesis: bool = False
    # ── general 思考动作分阶段注入（2026-12-11 D 指令），默认关 = 行为字节级一致 ──
    # 质疑(分解) / 清洗(核验) / 反思(综合) 三段片段，分阶段喂进主线三阶段，
    # 不塞 rework 单轮（单轮无意义）。片段在 general_stages.py，追加式注入。
    use_general_stages: bool = False
    # ── T26 (2026-12-04): 公式形式门禁开关，默认关 = 行为字节级一致（任务 t0-task-table T26）──
    # 根因（Lead 诊断，已核）：规则9 只要求"数值/公式/可计算表达式"三选一，模型选"数值+散文"
    # 即合规 → T24 臂 L1 含公式率仅 69.8%。27b 对软性 prompt 指令遵循差（T2c 实证：软性自查
    # 0/3，显式声明 3/3），光改 prompt 不够，必须配 rework 门禁。
    # 门禁判据：对每个非根节点(depth≥1, 有 parent_ids)，claim 含具体数字(\d) 但无公式形式
    # 标志(= ≈ × ÷ \frac —— 与 mech_formula_judge.has_formula 对齐，保证"门禁放过⇒机判必过")
    # 且非豁免类(claim 以维度动词开头 或 depth==0) → 触发一次公式 rework（LLM 改写 claim 为
    # 量=表达式）。默认关：不改变既有臂行为。
    use_formula_gate: bool = False
    # ── T31 (2026-12-04): 变量闭环门禁开关，默认关 = 行为字节级一致（任务 t0-task-table T31）──
    # 根因（Lead 诊断，已核）：T27 臂 L2 闭包 decode=0.723/prefill=0.811/tco=0.802，21 个
    # 变量被公式节点消费但树内无定义节点（16 个引用处上下文自带数字基础，5 个需假设值）。
    # 门禁判据：合成终态后对全树跑 mech_formula_judge.closure_layer 拿 unresolved 变量，
    # 对每个变量从引用节点 claim（_normalize_latex 归一化后）确定性抽取 'X = 数值/算式'
    # 形态生成显式定义节点；抽不到 → 按上下文给保守假设值（claim 标 assumed）；再抽不到
    # → 不注入（仍缺，回执登记）。0 LLM、只增节点、不改既有节点 claim。默认关：不影响
    # 既有臂行为。
    suggested_variable_closure_gate: bool = False
    # ── 2026-12-12: 闭合一致性 hook (D 分工判据: 机械层=存在性+形式一致性) ──
    # 定位 (D 12-12 纠正): 定义式(符号串)本身不错——它是 stipulation, 构造即正确,
    # eval 又是确定性的。本 hook 检的不是"对错", 是节点内部一致性: 模型写的数值
    # ≠ 它自己公式的 eval。这是廉价机械事实(确定性), 但哪边是错(求值漏乘 vs
    # 定义式多/少一个因子)是语义判断, 机械层裁定不了——r5 比值聚集 2^3/2^7 与
    # 两种假设都兼容(方向公式>数值两者皆可), 无法机械区分。
    # 所以本 hook = 廉价一致性 flag + 因子先验, 把语义注意力路由到对的节点;
    # 裁定哪边错留给 LLM (rework prompt 两边都留口子, 见 _closure_gate_rework)。
    # T26 公式门禁只管形式(claim 有没有 =/≈/×), 本 hook 管一致性(公式 eval 等不等
    # 数值) — 7 错节点全带公式形式, T26 全放过, 本 hook 补这一层。
    # 判据 (mech_closure.closure_violations, 与事后工具 verify_numeric_claims 单源):
    # 显式产品链等式机械求值, 双口径(裸比+单位缩放)均不在 [0.5,2.0] = 不一致 → 定向 rework。
    # 默认关 = 既有臂行为字节级不变; 与 use_formula_gate 正交可叠加(各自幂等)。
    use_closure_gate: bool = False
    # ── T37 (2026-12-12): 结构门禁开关（D 2026-12-12: 独立 LLM 核验正交完备 + 分解定义按关系写表达式）──
    # 三组件正交叠加, 共享一个开关（消融实验时再拆）:
    #   A. 生成端 op_relation 标注: 分解 prompt 追加 STRUCTURE_FRAGMENT, LLM 在子节点 JSON 里
    #      标 op_relation 字段（父=子的运算表达式, 引用兄弟节点 id）。
    #   B. 树级机械闭合 (_maybe_tree_closure): 从子节点值 + op_relation 组装父节点公式,
    #      机械求值 vs 父节点写值, 不一致 → 定向 rework（反馈含具体数值+可疑子节点）。
    #   C. 结构核验反馈回路: _verify_parent_nodes 失败 → 推入 _pending_returns（含具体 issues）
    #      → 下一轮 decompose 的 return_block 喂回分解 prompt（定向重拆）。
    # 默认关 = 既有臂行为字节级不变。
    use_structure_gate: bool = False
    # ── T30 (2026-12-27): 覆盖门禁（D 12-27 架构指令: 验收=环内 rework 触发器, 不是事后分析）──
    # 合成前判"模型公式树是否覆盖 3 个顶层收口量"(c_pass/c_hour/λ_raw, gold 组合层):
    # 判据=B2c 概念级语义覆盖 (analysis/t30-b2c-semantic-coverage.judge_quantity,
    # fixture 5/5+5/5, commit 25f506cf5); 组合量覆盖 < coverage_gate_min (默认 2/3,
    # 基线 2/9 见 tasks/T30-modeling-report/verify.md 勘误) → 拦合成 + 定向 rework
    # (补组合节点) → 重判, 至达标/显式放弃 (S95 无硬顶, 每轮记 cost 账)。
    # 独立性约束: rework prompt 只给语义缺口(量名+物理含义+已匹配分量节点 id),
    # 不给 gold 公式本体 (gold 只在环外做验收参照)。
    # LLM content 空 (MTP reasoning 烧满) → 判 unknown, 不计 miss 不计 covered。
    # 默认关 = 既有臂行为字节级不变; 与其他 gate 正交, 幂等 (rework_events 计数)。
    use_coverage_gate: bool = False
    coverage_gate_min: float = 2.0 / 3.0
    # gate(h) (2026-12-12): 叶子审计——"递归判断"（何时停）从 prompt 软规则升级为机械 gate ──
    # 根因：BFS 主循环里浅层节点一旦没拆出孩子就永远是叶子，再不会被复查——
    # "停不停"完全靠生成者当场自觉。r10 机械模拟：45/99 叶子命中"停早了"信号
    # （44 个含定义式 X=f(A,B) 未展开 = 门禁(a) 漏网 + 7 个纯定性/待核验）。
    # 机制：每轮机械预筛全部叶子（零 LLM 成本），命中的强制回灌 frontier 再拆一轮，
    # 每节点最多审计一次（audited 打标）防震荡。默认关 = 行为字节级一致。
    use_leaf_audit: bool = False
    # ── gate 层解耦 (2026-12-12 D 批准: "分解agent尽量少看prompt", 负载移 gate 层) ──
    # 分解 prompt 瘦身 (换 p1h_index_gatesplit.md, 砍定量强制/硬停门禁 a/b/c/e/f/g/
    # T0 机制链, 只留纯结构规则); 拆掉的负载变成独立 gate (GateSplitMixin.
    # _maybe_gate_split), 每个 gate 只看单节点(+父/子), 不看全树上下文:
    #   g-quant  机械谓词(复用 T26 公式判据) + 单节点 LLM 改写
    #   g-reason 机械谓词(定量 claim 但 reasoning 空) + 单节点 LLM 补推理链
    #   g-mech   父级 LLM 检查(域轴从 PFB_GATESPLIT_AXES_FILE 域包注入, 通用层零域词汇),
    #            缺轴 → 直接建子节点(不重拆父)
    # 幂等: rework_events 计数, 每节点 ≤1 次, 失败也计数。默认关 = 既有臂行为字节级不变。
    use_gate_split: bool = False
    # ── 符号纯度 gate g-sym (2026-12-13 D 指令: "每一步分解不许出现具体数值,
    # 只允许变量和公式结构分解") ──
    # 结构臂: 树节点只允许符号公式+变量; 具体数值只允许两种归属——
    #   (a) 题面给定值 (self.question 可溯)  (b) source=param 参数表节点
    # 其余 (检索来的硬件规格/价格/基准) → 单节点 LLM 改写为符号变量+参数表引用。
    # 机械前置(便宜正则抓具体数值) + LLM 判归属 + 幂等计数; 默认关 = 行为不变。
    use_symbolic_purity: bool = False
    # ── 反枚举 gate g-enum (2026-12-13 D 指令: "gate 全部移到 gate 层") ──
    # 病灶: 同一变量的离散取值各建一棵子树 (r1 实证: 精度轴 FP16/INT8/INT4
    # 各展开 7-8 个公式节点, 61 节点; N72/73/74 定性工作点 + N179/183/187
    # 同公式换轴值)。检测两层: 机械层 = 同层+归一化公式指纹(变量名按首现序
    # 映射 x1,x2..)≥3 节点簇 (0 LLM, r1 全树 4 簇全真枚举零误伤); LLM 层 =
    # 同父≥3子判"同一轴离散值"(抓定性工作点, 在展开前掐断)。动作 = 合并成
    # 集合节点: 代表节点改集合 claim + 冗余兄弟 wpoint=True (叶子化, 不再生子)。
    # 幂等: gate_enum 计数 + wpoint 标记。默认关 = 既有臂行为字节级不变。
    use_anti_enumeration: bool = False
    # ── 证据层 g-tier (2026-12-19 D 指令: "来源排序可以，并且真实推理只能用 0/1") ──
    # 12-19 实证：source 由模型自填（87% 自标 knowledge），经验事实排除条款被
    # knowledge 豁免绕穿——671MB 阵营（漏乘 32 层）全 verified 零检索，唯一真检索
    # 的 N358（16GB 正确值）反被误降。本开关把 source 判定从模型手里收走
    # (evidence_tier.py, 零 LLM 单源)：
    #   tier 0 = 机械闭合 (mech_closure 通过, 算术闭合=实测)
    #   tier 1 = 权威来源 (题面给定 / arXiv / 官方规格页, 域名表可域包注入)
    #   tier 2 = 转述/来源无关;  tier 3 = 含数值零来源 (自标注后门)
    # 规则：verified 资格二值化——只有 tier 0/1 能支撑 verified，tier 2/3 上限
    # degraded (CAP)；tier 0 的 degraded 且无未消解矛盾 → verified (PROMOTE)。
    # tier 1 不自动晋升（来源相关性机械层裁定不了，留给 LLM verify）。
    # 裁决 prompt 注入双方 tier 行（全序 0<1<2<3 只在裁决时作可信度输入）。
    # 默认关 = 既有臂行为字节级不变。
    use_evidence_tier: bool = False
    # 层门禁 g-layer (2026-12-13 D 指令: "每一次的层分解完成后都调用 gate,
    # 检查包括完备性(例外)、正交性, 保证每一层正确性")。
    # 每轮 DECOMPOSE 产出子节点后, 对每个刚展开的父节点 LLM 判
    # 正交+完备(含例外) → 不过则回退该父子节点 + 矫正反馈喂回下轮重拆。
    # 防死循环: 每父最多 2 次, 之后降级接受。默认关 = 既有臂行为不变。
    use_layer_gate: bool = False
    # T27 (2026-12-25): gate 信息源单变量干预。开时 _layer_gate_verdict 把
    # _recon_cache (L1 候选侦察弹药) 注入 gate prompt, 让 gate 的完备性例外
    # 清单不只靠参数化知识。默认关 = 空串注入, 行为与改动前一致。
    use_gate_recon: bool = False


def _ngram_overlap(a: str, b: str, n: int = 3) -> float:
    """两个 claim 的 n-gram Jaccard 相似度（0~1）。"""
    def ngrams(s):
        s = re.sub(r'\s+', '', s.lower())
        return {s[i:i+n] for i in range(max(0, len(s)-n+1))}
    sa, sb = ngrams(a), ngrams(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def marginal_gain(new_claims: list[str], existing_claims: list[str]) -> float:
    """J_decomp: 新节点集合对已有节点集合的边际信息增益。
    = 1 - mean(max similarity of each new claim to any existing claim)
    高 = 新节点带来新信息; 低 = 同义重复。
    """
    if not new_claims or not existing_claims:
        return 1.0  # 无参照 → 全算新
    total_max_sim = 0.0
    for nc in new_claims:
        max_sim = max(_ngram_overlap(nc, ec) for ec in existing_claims[-50:])  # 只看最近50个控速
        total_max_sim += max_sim
    return 1.0 - total_max_sim / len(new_claims)


# ── g-enum 机械检测 (2026-12-13, D: "gate 全部移到 gate 层") ──
# 公式指纹: 变量名按首现序映射 x1,x2,.. → 同一公式换轴值 (W_bytes_fp16 vs
# W_bytes_int8, 变量名不同但结构相同) 归一化后逐字符相等。这是 axis-agnostic
# 的枚举不变量; n-gram 骨架 Jaccard 对此无判别力 (r1 实测: 精度轴 claim
# 描述文字不同 pairwise 仅 0.125-0.242, 而参数表家族 0.878 > 精度轴 0.713)。
ENUM_VAR_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*")


def enum_formula_fingerprint(formula: str) -> str:
    """公式归一化指纹: 变量名按首现序 → x1,x2,..; 常量/运算符保留。
    空/无等式 → 空串 (不参与枚举检测)。"""
    if not formula:
        return ""
    f = formula.strip()
    if "=" not in f and "∈" not in f:
        return ""
    mapping: dict[str, str] = {}

    def _sub(m):
        v = m.group(0)
        if v not in mapping:
            mapping[v] = f"x{len(mapping) + 1}"
        return mapping[v]

    return ENUM_VAR_RE.sub(_sub, f)


def enum_formula_groups(nodes, min_group: int = 3) -> list[list]:
    """机械层: 同层 + 同归一化公式指纹 + ≥min_group 节点 → 枚举簇。
    nodes: 带 id/claim/level/source/formula 属性的对象列表。
    排除 param/synthesis 源 (参数表节点天然同构, 是接口不是枚举)。
    返回 [[node, ...], ...]; 纯函数 0 LLM, 可离线单测。
    判据来源 (r1 27b minq 标定): 全树同层同指纹簇仅 4 个, 全为真枚举
    (权重/KV/总显存×精度 + PUE 工作点), 零误伤。"""
    groups: dict[tuple, list] = {}
    for n in nodes:
        if getattr(n, "source", "") in ("param", "synthesis"):
            continue
        f = (getattr(n, "formula", "") or "").strip()
        if not f or "=" not in f:
            # fallback: claim 里的第一个等式
            m = re.search(r"[\w{}\[\]$]+(?:\.[A-Za-z0-9_]+)*\s*[=≈]\s*[^;。]+",
                          n.claim or "")
            f = m.group(0).strip() if m else ""
        fp = enum_formula_fingerprint(f)
        if not fp or len(fp) < 8:
            continue
        try:
            lv = int(str(n.level).lstrip("L"))
        except ValueError:
            continue
        groups.setdefault((lv, fp), []).append(n)
    return [v for v in groups.values() if len(v) >= min_group]


def enum_sibling_candidates(nodes, min_kids: int = 3) -> list[tuple]:
    """LLM 层候选: 同父 ≥min_kids 子 (排除 param 源, level≥2, 且子为单父)。
    返回 [(parent_id, [child, ...]), ...]。
    两个过滤 (r1 27b minq 标定):
      - 多父子节点排除: 多父共享节点 (r1 有 61 个) 会让几乎每个父都凑成
        "≥3 子", 候选从 29 虚增到 115; 枚举簇的成员天然是单父。
      - 公共前缀机械预过滤被否决: N22 下 8 子混 5 个无关 search 节点,
        前缀稀释到 0 → 候选只按数量, 语义判定交给 LLM。"""
    kids: dict[str, list] = {}
    for n in nodes:
        for p in (getattr(n, "parent_ids", None) or []):
            kids.setdefault(p, []).append(n)
    out = []
    for pid, sibs in kids.items():
        sibs = [s for s in sibs
                if getattr(s, "source", "") != "param"
                and int(str(s.level).lstrip("L")) >= 2
                and len(getattr(s, "parent_ids", None) or []) == 1]
        if len(sibs) >= min_kids:
            out.append((pid, sibs))
    return out


def _enum_child_fingerprints(nodes, kid_ids) -> set:
    """一组兄弟各自的子节点公式指纹集合 (排除 param 源)。
    兄弟是叶子 → 空集。"""
    fps = set()
    for kid in kid_ids:
        for c in nodes:
            if kid not in (getattr(c, "parent_ids", None) or []):
                continue
            if getattr(c, "source", "") in ("param", "synthesis"):
                continue
            f = (getattr(c, "formula", "") or "").strip()
            if not f or "=" not in f:
                m = re.search(r"[\w{}\[\]$]+(?:\.[A-Za-z0-9_]+)*\s*[=≈]\s*[^;。]+",
                              c.claim or "")
                f = m.group(0).strip() if m else ""
            fp = enum_formula_fingerprint(f)
            if fp and len(fp) >= 8:
                fps.add(fp)
    return fps


def _enum_shared_prefix(sibs, min_len: int = 8) -> str:
    """sibs 中 ≥3 个共享的最长前缀 (两两 LCP 取三元组最小)。
    空串 = 无 ≥min_len 共享前缀。前缀是'同一系列'的强信号 (r1: N72/73/74
    共享 '精度选择工作点 ')。O(k^3·len), k 通常 <10, 可接受。"""
    from itertools import combinations
    claims = [s.claim or "" for s in sibs]

    def _lcp_len(x, y):
        i = 0
        while i < len(x) and i < len(y) and x[i] == y[i]:
            i += 1
        return i

    best = ""
    for i, j, k in combinations(range(len(claims)), 3):
        a, b, c = claims[i], claims[j], claims[k]
        cmin = min(_lcp_len(a, b), _lcp_len(a, c), _lcp_len(b, c))
        if cmin > len(best):
            best = a[:cmin]
    return best if len(best) >= min_len else ""


def enum_llm_candidates(nodes, min_kids: int = 3, min_prefix: int = 8,
                        min_shared_fps: int = 2) -> list:
    """LLM 层候选: 同父≥min_kids 兄弟 (单父/非param/level≥2) 且
    (共享前缀≥min_prefix OR 同构子树≥min_shared_fps)。返回
    [(parent_id, [child, ...], reason), ...]。
    两支信号 (r1 27b minq 标定):
      - 前缀: 出生轮拦截——轴值节点刚生还没子节点时即命中 (N72/73/74
        共享 '精度选择工作点 '), 在展开成 61 节点子树之前合并。
      - 同构子树: 展开后兜底——兄弟们已各有子树且子树公式指纹共享。
    LLM 判轴是最终裁决 (前缀/同构只是嫌疑, LLM 区分'同轴取值'vs'正交维度'
    如 权重/KV/总显存/吞吐)。已实例化的同父同公式簇由机械层直接折,
    不经本函数。"""
    out = []
    for pid, sibs in enum_sibling_candidates(nodes, min_kids=min_kids):
        pref = _enum_shared_prefix(sibs, min_prefix)
        if pref:
            out.append((pid, sibs, f"prefix:{pref[:16]}"))
            continue
        sets = [_enum_child_fingerprints(nodes, [s.id]) for s in sibs]
        if all(sets):
            shared = set.intersection(*sets)
            if len(shared) >= min_shared_fps:
                out.append((pid, sibs, f"isomorphic:{len(shared)}fps"))
    return out


# ── T20b 改动2-i: INST/PROC 轻量分类器（确定性、可复现、可审计，主闸）──
# 统一规则"实例化是叶子不是分支"：含具体硬件 SKU 名/规格值的节点是"参数叶子"。
# 判 INST 需**双条件同时命中**（SKU 名 + 规格值），单含数字不算 INST
# （防误杀带数值的过程因子，如 KV Cache 公式节点）。
# 词表可配置（换域只换词表不换规则）；准入/约束子树豁免（INST 叶子本就是约束边界）。
T20B_GPU_SKU_RE = re.compile(
    r"(A100|A30|A40|A6000|A800|H100|H200|H800|H800|B100|B200|B300|B40|B200|"
    r"L40S|L40|L4|RTX\s?\d{3,5}|RTX\s?\d{2}|4090|3090|3080|2080|GTX\s?\d{3,5}|"
    r"M1\s+Max|M2\s+(Max|Ultra)|M3\s+(Max|Ultra)|M4\s+(Max|Ultra)|M1\s+Ultra|"
    r"Mac\s+Studio|MacBook|Threadripper|Ryzen|Xeon|EPYC|MI[12]\d\d|V100|P100|(?<![A-Za-z])T4\b|T4X)",
    re.IGNORECASE)
T20B_SPEC_RE = re.compile(
    r"\d+(\.\d+)?\s?(GB/s|TB/s|MB/s|GB\b|GiB|TB\b|TFLOP|GFLOP|FLOPS|W\b|MT/s|"
    r"TOPS|MHz|GHz|bit|bytes|Bytes|bytes\b)")
T20B_ADMISSION_RE = re.compile(r"(划掉|准入|不可行|排除|淘汰|划除|淘汰|门槛|下限|资格|筛选|淘汰)")


def classify_inst_proc(claim: str) -> str:
    """T20b: 双条件判 INST（SKU 名 + 规格值同时命中），否则 PROC。"""
    if T20B_GPU_SKU_RE.search(claim) and T20B_SPEC_RE.search(claim):
        return "INST"
    return "PROC"


def is_admission_exempt(claim: str, edge_type: str = "") -> bool:
    """T20b: 准入/约束子树豁免（edge_type 或 claim 含准入词 → 不合并、不剪）。"""
    if edge_type and edge_type != "cartesian":
        return True
    return bool(T20B_ADMISSION_RE.search(claim))


def strict_admission_exempt(claim: str, edge_type: str = "") -> bool:
    """T20c 规则 E: 豁免收窄——只保留 claim 词汇豁免，删掉 edge_type!=cartesian 整支豁免。
    理由（设计 §3.3）：quotient 是计算节点的通用标签，不是准入子树标签；用它豁免 =
    把所有计算节点（恰是工作点）豁免出叶子化闸门（RC1 豁免洞）。
    仅 T20c 开关路径调用；T20b 原函数默认行为不动（开关全关 = 字节级不变）。"""
    return bool(T20B_ADMISSION_RE.search(claim))


# ── T20c (2026-12-04): 工作点层修法（设计 t20c-workpoint-fix-design-20261204.md）──
# 病根：乘积展开的残余形态——"SKU 名 + 公式/计算"的混合节点（工作点）继续当父递归，
# 每卡长出一棵小工作点子树。四条确定性规则（W 判据 / B 出生拦截 / E 豁免收窄 / M 兄弟归并），
# 全部 0 LLM、可审计；cfg 开关默认全关 = 行为字节级一致。
# W 判据（三条件同时满足）：
#   1) 单 SKU 族绑定：alias 折叠后恰好 1 个 SKU 族（Mac Studio|MacBook|M[1-4](Max|Ultra)
#      折成 APPLE_SILICON 一族；GPU 型号各自独立；多 SKU 对比型 claim = 天然表格形态，放行）
#   2) SKU 在主语位：首个冒号（中英文）之前头部（≤40 字符）内出现 SKU
#      —— 防误杀"公式 + 顺带举例某卡"的公式父节点（N48 型）
#   3) 计算痕迹：claim 含求值结果标记（= 数字 / ≈ 数字 / floor|ceil / tok/s / C_max /
#      T_task 系 / 并发流 / 摊销 / $ /min /hour 等）
# W 与 T20b INST 是并集关系：叶子化条件 = classify_inst_proc==INST OR is_workpoint。
T20C_APPLE_ALIAS_RE = re.compile(
    r"Mac\s*Studio|MacBook|M[1-4]\s+(?:Max|Ultra)", re.IGNORECASE)
T20C_GPU_RE = re.compile(
    r"(H100|H200|H800|A100|A30|A40|A6000|B100|B200|B300|B40|L40S|L40|V100|P100|T4X|"
    r"(?<![A-Za-z])T4\b|"
    r"RTX\s?\d{3,5}|RTX\s?\d{2}|GTX\s?\d{3,5}|4090|3090|3080|2080|MI[12]\d\d|"
    r"M1\s+Ultra|M2\s+(?:Max|Ultra)|M3\s+(?:Max|Ultra)|M4\s+(?:Max|Ultra))", re.IGNORECASE)
T20C_CALC_TRACE_RE = re.compile(
    r"[=~≈]\s*\d|floor|ceil|tok(?:en)?/s|C_?max|T_?task|T_?prefill|T_?decode|并发流|摊销|/min|/hour|USD|\$|\d+%")
T20C_QUANT_RE = re.compile(r"\b(FP16|FP8|INT8|INT4|BF16)\b")
T20C_MERGE_HEAD_MAX = 40   # 归并表行内容：冒号后计算段截断（行内再截 120）
T20C_MERGE_LINE_MAX = 120  # 归并表单行上限（设计 §3.4）


# ── T26 (2026-12-04): 公式形式门禁（cfg.use_formula_gate，默认关 = 行为字节级一致）──
# 根因：规则9 只要求"数值/公式/可计算表达式"三选一，模型选"数值+散文"即合规 →
# T24 臂 L1 含公式率仅 69.8%（36% 无公式：12 个 depth0 根维度声明[豁免] + 48 个
# depth1-3 定量节点，claim 有数字但没写成公式）。27b 对软性 prompt 遵循差（T2c 实证
# 软性自查 0/3），光改 prompt 不够，配 rework 门禁强制改写。
# 关键对齐：门禁的"公式标志"正则与 mech_formula_judge.has_formula 完全一致
# （[=≈]|×|÷|\\frac）——保证"门禁放过 ⇒ 机判必过"。任务书点名的 ∈/:/ 不被机判
# 计数，若按它们放行，节点会过门禁却仍挂机判（与验收 ≥85% 相悖），故以机判为准。
T26_FORMULA_MARKER_RE = re.compile(r"[=≈]|×|÷|\\frac")
T26_NUMBER_RE = re.compile(r"\d")
# ── 例外条款 (2026-12-13, D: 自标例外必须收账) ──
# 模型自声明的排除/忽略 = 免费的缺口标注; 门只管收账:
# 叶子声明了排除但节点文本里没有任何数值界 → 例外没收账 = 分解未完成。
# 收账二选一: ① 建子节点量化被排除项 (该节点变非叶子, 自动脱离检查)
#             ② claim 里给数值界 ("X < 总量的 5%")。
# 零域词汇: 换题测试过 (调研口红市场写"未含二手渠道"同样适用)。
# 注意: "近似/粗略" 是对数值本身的限定词不是排除声明, 不入表 (防误伤);
#       "可忽略" 是排除的重述不是界, 不入界表 (防"说可忽略就过关");
#       "排除" 常作剪枝结论 ("T4 被排除"=候选淘汰), 非公式漏项, 不入表
#       (r15 标定 2026-12-13: N251 误伤)。
#       "忽略" 不入声明表 (r16 标定 2026-12-13: "不可忽略"=很重要 被当排除,
#       "可忽略不计" 是定性重述, 12 命中 11 误伤); 声明只查 claim+formula,
#       不查 reasoning (定性分析/引用他节点"未考虑X"不是本节点漏项);
#       界表认 "<N" 格式 ("<0.5ms" 已是收账)。
EXCLUSION_DECL_RE = re.compile(
    r"未计入|未考虑|未包含|未纳入|未含|不含|省略|暂不|暂不考虑")
EXCEPTION_BOUND_RE = re.compile(r"\d+(?:\.\d+)?\s*[%％]|小于\s*\d|不超过\s*\d|<\s*\d")
# ── gate(h) (2026-12-12): 叶子审计谓词（机械，零 LLM 成本）──
# "递归判断"（何时停）的机械化：叶子 claim 含公式但 RHS 有"符号式"变量
# （下划线/驼峰命名）且该变量在全树从未被赋过数字 → 分解停早了。
# r10 标定：26/99 叶子命中（B_peak/M_weights 等硬件常数从未落地成数值）。
# 纯定性叶子（claim 无任何数字）同判。STOPWORDS 排除场景参数（p_base 等
# 在 claim 内已内联赋值，不是待展开符号）。
GATE_H_SYMBOL_VAR_RE = re.compile(
    r"\b[A-Z]?[a-z][a-z0-9]*(?:_[A-Za-z0-9]+)+\b"   # snake_case
    r"|\b[A-Z][a-z][A-Za-z0-9]*[A-Z][A-Za-z0-9]*\b"  # CamelCase
    r"|\b[A-Z][A-Za-z0-9]*_\w+\b")                   # Mixed_case
GATE_H_STOPWORDS = {"p_base", "c_overhead", "fp16", "kv_cache"}
GATE_H_ASSIGNED_RE = re.compile(r"([A-Za-z][A-Za-z0-9_]*)\s*[=≈]\s*[\d.]")
GATE_H_NO_NUM_RE = re.compile(r"\d")


def _gate_h_audit_reason(claim: str, assigned_vars: set) -> str:
    """返回命中原因（空串 = 不命中）。"""
    if "=" in claim:
        rhs = claim.split("=", 1)[1]
        syms = {v for v in GATE_H_SYMBOL_VAR_RE.findall(rhs)
                if v not in GATE_H_STOPWORDS}
        unres = {v for v in syms if v not in assigned_vars}
        if unres:
            return "unresolved:" + ",".join(sorted(unres)[:3])
    if not GATE_H_NO_NUM_RE.search(claim):
        return "qualitative"
    return ""
# 豁免判据①：claim 以维度动词开头（描述要评估/拆解/分析的维度本身，不含判定结论）。
T26_DIM_VERB_RE = re.compile(
    r"^(评估|拆解|分析|定义|框架|边界|考察|梳理|盘点|枚举|识别|界定|厘清|概述|规划)")
# T27 (2026-12-04): 门禁幂等上限——每个节点在整个 run 内最多被门禁 rework 的次数。
# _t26_formula_rework 内部已做 max_attempts=2 逻辑重试（2 次 LLM 调用），故门禁层
# 再给 1 次 = 每节点公式 rework 合计 ≤2 次 LLM 调用。防循环内每轮重复 rework 同一
# 节点烧 LLM（T27 改动二的幂等保护核心）。
T27_MAX_GATE_ATTEMPTS = 1


def _t26_exempt(claim: str, is_root: bool) -> bool:
    """T26 豁免判据：depth==0(根) 或 claim 以维度动词开头 → 纯维度声明，豁免公式门禁。"""
    if is_root:
        return True
    return bool(T26_DIM_VERB_RE.match(claim.strip()))


def _t26_needs_formula_rework(claim: str, is_root: bool, formula: str = "") -> bool:
    """T26 门禁判据（2026-12-10 字段感知版）：
    ① formula 字段非空且含公式标志 → 直接过（机判 mech_predicate_layer 同序读
       formula 字段，字段有公式 ⇒ 机判必过，零 NLP）；
    ② formula 字段空/无公式 → fallback 旧 claim 正则（向后兼容旧臂：旧臂节点
       formula 全空，行为与改前完全一致）。
    关键对齐：门禁的"公式标志"正则与 mech_formula_judge.has_formula 完全一致
    （[=≈]|×|÷|\\frac）——保证"门禁放过 ⇒ 机判必过"。
    """
    if _t26_exempt(claim, is_root):
        return False
    if formula and T26_FORMULA_MARKER_RE.search(formula):
        return False
    if not T26_NUMBER_RE.search(claim):
        return False
    return not T26_FORMULA_MARKER_RE.search(claim)


def sku_family_set(claim: str) -> set[str]:
    """T20c 规则 W-1: claim 里的 SKU 族集合（Apple 硅系 alias 折叠为一族，GPU 型号独立）。"""
    fams = set()
    if T20C_APPLE_ALIAS_RE.search(claim):
        fams.add("APPLE_SILICON")
    for m in T20C_GPU_RE.finditer(claim):
        tok = m.group(0)
        if re.search(r"M[1-4]\s+(?:Max|Ultra)", tok, re.IGNORECASE):
            continue  # Apple 硅系 alias，已计入 APPLE_SILICON
        fams.add(tok.upper())
    return fams


def _wp_head(claim: str) -> str:
    """T20c 规则 W-2: 首个冒号（中英文）之前的头部，截 40 字符。"""
    head = claim
    for sep in ("：", ":"):
        i = claim.find(sep)
        if i >= 0:
            head = head[:i]
            break
    return head[:40]


def is_workpoint(claim: str) -> bool:
    """T20c 规则 W: 工作点判据（三条件同时满足）。确定性、0 LLM、可审计。"""
    if len(sku_family_set(claim)) != 1:
        return False
    if not T20C_GPU_RE.search(_wp_head(claim)):
        return False
    return bool(T20C_CALC_TRACE_RE.search(claim))


def _skeleton(claim: str) -> str:
    """T20c 规则 M: 骨架化（SKU 族→<SKU>、数字→<N>、LaTeX→<F>、单位→<U>、标点/空白剔除）。"""
    s = T20C_APPLE_ALIAS_RE.sub("<SKU>", claim)
    s = T20C_GPU_RE.sub("<SKU>", s)
    s = re.sub(r"\d+(?:\.\d+)?", "<N>", s)
    s = re.sub(r"\\[A-Za-z]+\{[^{}]*\}", "<F>", s)
    s = re.sub(r"\$[^$]{1,40}\$", "<F>", s)
    s = re.sub(r"(?:GB|TB|MB|GiB|TB/s|GB/s|MB/s|TFLOPS|GFLOPS|FLOPS|W|MHz|GHz|bit|bytes|USD)\b", "<U>", s)
    s = re.sub(r"[^\w一-鿿]+", "", s)
    return s.lower()


def _wp_quant_tier(claim: str) -> str:
    """T20c 规则 M: 量化档位 = claim 中出现的 FP16/FP8/INT8/INT4/BF16（无则 ANY）。
    同卡不同量化档位 = 真不同的工作点（N61 FP16 vs N62 INT8），不归并。"""
    tiers = T20C_QUANT_RE.findall(claim)
    return "|".join(sorted(set(tiers))) if tiers else "ANY"


def find_wp_merge_groups(new_nodes: list, threshold: float = 0.5) -> list[tuple[list, float]]:
    """T20c 规则 M: per-SKU 兄弟归并——找出可归并组（不修改列表）。
    同父下 ≥2 个子节点都是工作点（W 命中或出生打标）且同参数轴（骨架化后 3-gram
    Jaccard 均值 ≥ threshold）→ 整组可归并成一个"工作点表"叶子节点（每卡一行）。
    返回 [( [NodeRecord,...], mean_jac ),...]（每组 ≥2 节点）。0 LLM、确定性。
    分组键 = 量化档位（FP16/FP8/INT8/INT4/BF16，无则 ANY）：同卡不同量化档位 =
    真不同的工作点（N61 FP16 单流 vs N62 INT8 多流），不同组、不归并。
    ⚠️ 与 §3.4 文字"分组键=(SKU 族, 量化档位)"的偏差（按 §3.4 探针示例实现，回执登记）：
    示例 "N49 vs N51（同为成本工作点）jac=0.515 → 归并" 是**不同 SKU**（H100 vs A100）
    的归并——若键含 SKU 族，该示例不可能触发，与 §2 目标形态①（"每卡一行工作点表"
    = 一张表列所有卡）矛盾。按示例实现 = 键只含量化档位，表内每卡一行（SKU 族用于
    表行标签）。若 Lead 裁决按文字（同卡同档位才归并），改一行即可（key 加回 fams）。"""
    by_parent: dict[str, list] = {}
    for nn in new_nodes:
        for pid in (nn.parent_ids or []):
            by_parent.setdefault(pid, []).append(nn)
    groups_out: list[tuple[list, float]] = []
    for pid, sibs in by_parent.items():
        wp_sibs = [s for s in sibs if getattr(s, "wpoint", False) or is_workpoint(s.claim)]
        if len(wp_sibs) < 2:
            continue
        # 同轴判据：两两骨架 Jaccard 均值 ≥ threshold（骨架化后 3-gram）
        # 注：不按 quant-tier 预分组——tier 取自 claim 中所有量化 token，
        # 会把同轴但 tier 字符串不同的兄弟（如 N59 FP16 vs N60 FP16|INT8）分到不同组，
        # 导致本该归并的 per-SKU 兄弟没合。Jaccard 本身已能区分真不同轴（N61 FP16 vs N62 INT8 jac=0.124）。
        def _ngrams3(s):
            return {s[i:i+3] for i in range(max(0, len(s)-2))} if len(s) >= 3 else {s}
        skels = [_skeleton(s.claim) for s in wp_sibs]
        jac_sum, jac_n = 0.0, 0
        for i in range(len(skels)):
            for j in range(i + 1, len(skels)):
                a, b = _ngrams3(skels[i]), _ngrams3(skels[j])
                jac_sum += len(a & b) / max(len(a | b), 1)
                jac_n += 1
        mean_jac = jac_sum / max(jac_n, 1)
        if mean_jac < threshold:
            print(f"  [T20c] wp-merge-skip parent {pid} "
                  f"skus={[s.id for s in wp_sibs]} mean_jac={mean_jac:.3f} < {threshold}", flush=True)
            continue
        groups_out.append((wp_sibs, mean_jac))
    return groups_out


def make_wp_table_record(sm: "DecompStateMachine", grp: list, mean_jac: float) -> "NodeRecord":
    """T20c 规则 M: 把一组同轴工作点兄弟合成一个"工作点表"叶子节点（每卡一行）。
    id 由 sm._nid 正式分配（与主循环编号一致），调用方负责 append 进 new_nodes。"""
    lines = []
    for s in grp:
        fams = sku_family_set(s.claim)
        name = next(iter(fams)) if fams else "?"
        body = s.claim
        for sep in ("：", ":"):
            i = s.claim.find(sep)
            if i >= 0:
                body = s.claim[i+1:]
                break
        body = body.strip()[:T20C_MERGE_LINE_MAX]
        lines.append(f"{name}: {body}")
    table_claim = f"工作点表（每卡一行）：" + " | ".join(lines)
    first = grp[0]
    sm._nid += 1
    rec = NodeRecord(
        id=f"N{sm._nid}",
        claim=table_claim,
        level=first.level,
        source=first.source,
        parent_ids=list(first.parent_ids or []),
        edge_type=first.edge_type,
        search_query=first.search_query,
    )
    rec.wpoint = True  # 表节点是叶子（多 SKU 表形态，不进 frontier）
    print(f"  [T20c] wp-merge: parent {first.parent_ids} merged {{{','.join(s.id for s in grp)}}} "
          f"→ {rec.id} (skus={len(grp)}, mean_jac={mean_jac:.3f})", flush=True)
    return rec


def judge_necessary_batch(candidates: list[tuple[str, list[str]]],
                          confirmed: list[tuple], cfg: "ObjectiveConfig") -> list[bool]:
    """批量 necessary-judge：一次 LLM 调用判定多个候选节点。
    candidates: [(claim, parent_claims), ...]
    返回与 candidates 等长的 bool 列表。失败时全部返回 False。"""
    from harness_backend import call_llm  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
    if not candidates:
        return []
    confirmed_block = "\n".join(f"- {i}: {c}" for i, c, _s in confirmed[-30:]) or "（暂无）"
    items_block = ""
    for idx, (claim, par_claims) in enumerate(candidates):
        par = "\n".join(f"    - {c}" for c in par_claims[-5:]) or "    （无）"
        items_block += f"[{idx}] claim: {claim}\n    父节点:\n{par}\n\n"
    # T20b 改动1: use_contrib_predicate=True 时用"对目标贡献"谓词（删型号/数字新颖性奖励）；
    # 默认关 = 原"新颖性"谓词，行为字节级不变。
    if getattr(cfg, "use_contrib_predicate", False):
        prompt = prompts.necessity_contrib_prompt(confirmed_block, items_block, len(candidates))
    else:
        prompt = prompts.necessity_batch_prompt(confirmed_block, items_block, len(candidates))
    try:
        # E11 (2026-11-12): max_tokens 上限保护——8787 端点（ninfer/qwen3.8-27b）对超大
        # max_tokens 返回 HTTP 400；r9 首轮 20+ 候选 → ~7000 tokens 触发。封顶 4096，
        # 配合紧凑输出格式（每行一条）足够 30+ 条裁决。
        mtok = min(cfg.necessary_judge_max_tokens * len(candidates) // 2 + 200, 4096)
        out, _ = call_llm(prompt, max_tokens=mtok, temperature=0.0, retries=3)
        # E13 (2026-11-12): 逐行解析。旧版先 re.search(r'\[.*?\]') 找 JSON 数组——
        # 但 prompt 要求的是无 [] 的紧凑行（"idx":0,"necessary":true），模型照做后
        # 正则永远匹配不到 → 全部落回 fallback regex → 漏解析/误判。
        # 现在直接逐行取 "idx":N,"necessary":bool，兼容有无 [] 两种输出。
        results = [False] * len(candidates)
        raw = out or ""
        hit = 0
        # 主路径：全文 finditer——紧凑行 / JSON 数组（含一行多对象）/ 混合形态都兼容
        for m in re.finditer(r'"?idx"?:\s*(\d+)\s*,\s*"?necessary"?:\s*(true|false)', raw, re.I):
            i = int(m.group(1))
            if 0 <= i < len(candidates):
                results[i] = m.group(2).lower() == "true"
                hit += 1
        # 兜底：无逗号分隔的松散行（如 "idx": 0  necessary: true，逐行各取一个）
        if hit == 0:
            for line in raw.splitlines():
                mi = re.search(r'"?idx"?:\s*(\d+)', line)
                mn = re.search(r'"?necessary"?:\s*(true|false)', line, re.I)
                if mi and mn:
                    i = int(mi.group(1))
                    if 0 <= i < len(candidates):
                        results[i] = mn.group(1).lower() == "true"
                        hit += 1
        if hit == 0:
            print(f"  [SM] necessary-judge: no verdict lines parsed (raw head: {raw[:80]!r})", flush=True)
        return results
    except Exception as e:
        print(f"  [SM] necessary-judge-batch error: {e}", flush=True)
        return [False] * len(candidates)


def judge_necessary(claim: str, parent_claims: list[str], confirmed: list[tuple],
                     cfg: "ObjectiveConfig") -> bool:
    """单节点版（兼容保留）。"""
    r = judge_necessary_batch([(claim, parent_claims)], confirmed, cfg)
    return r[0] if r else False


# ─────────────────────────────────────────────
# 三边分类 (Decision 24 扩展, idea #43)
# ─────────────────────────────────────────────


def classify_edge(parent_claim: str, child_claims: list[str],
                  cfg: "ObjectiveConfig") -> tuple[str, str, float, bool]:
    """LLM 判定父→子组合关系 + 边际贡献估计。
    返回 (edge_type, reason, contribution, high_var)。
    child_claims 为空时用 EDGE_PREDICT_PROMPT 做概念结构预判。
    失败时默认 (cartesian, error, 1.0, False)——保守：按可展开处理。"""
    from harness_backend import call_llm  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
    if not child_claims:
        prompt = EDGE_PREDICT_PROMPT.format(concept=parent_claim)
    else:
        children_block = "\n".join(f"- {c}" for c in child_claims[:10])
        prompt = EDGE_TYPE_PROMPT.format(parent_claim=parent_claim, children_block=children_block)
    try:
        out, _ = call_llm(prompt, max_tokens=300, temperature=0.0, retries=2)
        m = re.search(r'"edge_type"\s*:\s*"(cartesian|quotient|stochastic)"', out or "", re.I)
        et = m.group(1).lower() if m else "cartesian"
        rm = re.search(r'"reason"\s*:\s*"([^"]*)"', out or "")
        reason = rm.group(1) if rm else ""
        cm = re.search(r'"contribution"\s*:\s*([0-9]*\.?[0-9]+)', out or "")
        contrib = float(cm.group(1)) if cm else 1.0
        hv = re.search(r'"high_var"\s*:\s*(true|false)', out or "", re.I)
        high_var = hv.group(1).lower() == "true" if hv else False
        return et, reason, min(max(contrib, 0.0), 1.0), high_var
    except Exception as e:
        print(f"  [SM] edge-classify error: {e}", flush=True)
        return "cartesian", f"error: {e}", 1.0, False


def classify_edge_var(parent_claim: str, child_claims: list[str],
                      cfg: "ObjectiveConfig") -> tuple[str, str, float, float, bool]:
    """E2 (2026-11-12): 方差感知版 classify_edge。
    同一 edge 采样 cfg.contrib_samples 次（temperature=cfg.contrib_temperature），
    返回 (edge_type, reason, contrib_mean, contrib_std, high_var_any)。

    - edge_type 取众数（temp>0 时可能漂移，众数最稳）
    - contribution 取 mean±std（分布信息）
    - high_var_any = 任一样本标 high_var → True（豁免剪枝）
    - cfg.contrib_samples=1 且 contrib_temperature=0.0 时退化为 classify_edge 行为（std=0）
    - 全部采样失败 → 保守默认 (cartesian, error, 1.0, 0.0, False)
    """
    from harness_backend import call_llm  # 2026-12-11: 可插拔后端 (默认 Local, 零行为变化)
    if not child_claims:
        prompt = EDGE_PREDICT_PROMPT.format(concept=parent_claim)
    else:
        children_block = "\n".join(f"- {c}" for c in child_claims[:10])
        prompt = EDGE_TYPE_PROMPT.format(parent_claim=parent_claim, children_block=children_block)

    n = max(1, int(cfg.contrib_samples))
    temp = float(cfg.contrib_temperature)
    et_list, contribs, hvs = [], [], []
    first_reason = ""
    for i in range(n):
        try:
            out, _ = call_llm(prompt, max_tokens=300, temperature=temp, retries=2)
            m = re.search(r'"edge_type"\s*:\s*"(cartesian|quotient|stochastic)"', out or "", re.I)
            et_list.append(m.group(1).lower() if m else "cartesian")
            rm = re.search(r'"reason"\s*:\s*"([^"]*)"', out or "")
            r = rm.group(1) if rm else ""
            if i == 0 and r:
                first_reason = r
            cm = re.search(r'"contribution"\s*:\s*([0-9]*\.?[0-9]+)', out or "")
            contribs.append(min(max(float(cm.group(1)), 0.0), 1.0) if cm else 1.0)
            hv = re.search(r'"high_var"\s*:\s*(true|false)', out or "", re.I)
            hvs.append(hv.group(1).lower() == "true" if hv else False)
        except Exception as e:
            print(f"  [SM] edge-classify-var sample {i} error: {e}", flush=True)
            # 单样本失败不中断，计入保守默认
            et_list.append("cartesian")
            contribs.append(1.0)
            hvs.append(False)

    if not contribs:
        return "cartesian", "all-samples-failed", 1.0, 0.0, False
    mean_c = sum(contribs) / len(contribs)
    std_c = (sum((c - mean_c) ** 2 for c in contribs) / len(contribs)) ** 0.5
    # edge_type 众数
    from collections import Counter
    et_mode = Counter(et_list).most_common(1)[0][0]
    return et_mode, first_reason, mean_c, std_c, any(hvs)


def redundancy_score(nodes: list[dict]) -> float:
    """S_α 修正版的冗余项: 所有节点对的平均 n-gram 相似度。
    O(n²) 但 n≤300 时 ~45K 次比较，每次很轻，可接受。
    采样加速: 只比相邻层 + 同层内随机 20 对。
    """
    if len(nodes) < 2:
        return 0.0
    import random
    pairs = []
    by_level = {}
    for nd in nodes:
        lv = nd.get("level", "L?")
        by_level.setdefault(lv, []).append(nd)
    # 同层内采样
    for lv, group in by_level.items():
        if len(group) > 20:
            idx = random.sample(range(len(group)), 20)
            for i in range(len(idx)):
                for j in range(i+1, len(idx)):
                    pairs.append((group[idx[i]]["claim"], group[idx[j]]["claim"]))
        else:
            for i in range(len(group)):
                for j in range(i+1, len(group)):
                    pairs.append((group[i]["claim"], group[j]["claim"]))
    if not pairs:
        return 0.0
    # 2026-11-11 D 指示：冗余项要全量算，不截断。cap 200 在 n~120 时只覆盖 ~4% 的 pair，
    # 罚项被稀释到 ≈0（实测 penalty 0.51 vs structural 97），等于没罚。
    # 复杂度控制靠上面的采样策略（同层 >20 抽 20），不再砍 pair 数本身。
    sims = [_ngram_overlap(a, b) for a, b in pairs]
    return sum(sims) / len(sims)


def S_alpha_corrected(nodes: list[dict], cfg: ObjectiveConfig) -> float:
    """修正版 S_α: 保留层级结构奖励 - 冗余惩罚。
    S = Σₙ [n·ln(kₙ) + α·kₙ·ln(n)] - β·redundancy·total_nodes
    关键: 减号项让"制造同义变体"不再有利可图。
    """
    from collections import Counter
    levels = Counter(int(str(n.get("level", "L0")).lstrip("L") or 0) for n in nodes)
    alpha = 0.5
    structural = 0.0
    for lv, k in levels.items():
        if lv == 0:
            continue
        structural += lv * math.log(k + 1) + alpha * k * math.log(lv + 1)
    red = redundancy_score(nodes)
    penalty = cfg.redundancy_penalty_beta * red * len(nodes)
    return structural - penalty


# ─────────────────────────────────────────────
# 状态机
# ─────────────────────────────────────────────

class State(Enum):
    IDLE = "idle"
    DECOMPOSE = "decompose"
    VERIFY = "verify"
    REWORK = "rework"
    STOP = "stop"


# ── TASK-SM-GOLD-FULL-DESIGN #3 (D 2026-12-20): 分支均衡 frontier 选择（0 LLM）──
# 病灶（anti-r4 实测）："最大层全展开"正反馈——节点多的分支每轮贡献最多可展开
# 节点，越挖越多（N1 物理容量 258 节点/平均深 6.7），薄分支饿死（N4 可靠性 9 节点/
# 平均深 3.4）。20 个 gold miss 全落在饿死的分支上。
# 修法：开放候选（未展开叶子）按 "分支深度 deficit + 公式变量缺口" 排序取 top-k。
# deficit = 最深分支深度 - 本分支平均深度（deficit 大 = 分支浅 = 优先吃算力）。
# 纯机械：只读 level/parent_ids/formula/param_table/status，0 LLM。
_BAL_PROSE_VARS = frozenset({
    "Actually", "But", "Given", "Assuming", "The", "If", "When", "Where",
    "where", "Due", "However", "So", "Note", "Since", "With", "As", "For",
    "and", "or", "in", "of", "to", "a", "the", "is", "are", "be", "its",
    "this", "that", "than", "then", "else", "via", "per", "about",
})


def _bal_formula_gap(node, defined_syms: set) -> int:
    """公式自由变量缺口：RHS 符号 - 树内已定义符号 - 散文词。0 = 闭合/无公式。"""
    f = (node.formula or "").strip()
    if not f or "=" not in f:
        return 0
    syms = {s for s in re.findall(r"[A-Za-z][A-Za-z0-9_]*", f.split("=", 1)[1])
            if not re.fullmatch(r"[0-9.eE+-]+", s)}
    return len(syms - defined_syms - _BAL_PROSE_VARS)


# ── TASK-SM-LEVERAGE (D 2026-12-20): 公式阈值结构检测 ──
# 公式形状 = 敏感性函数形状。阈值/量化/条件结构 = 决策可达域内有悬崖
# (微扰不敏感 ≠ 全域不敏感), 这类节点是"杠杆层", Q4 增益压缩门对其豁免。
# 纯乘积/线性 = 光滑, 不豁免。零 NLP: 只读 formula 字符串结构。
_LEVERAGE_PATTERNS = (
    re.compile(r"\b(min|max)\s*\("),                       # min/max 屋顶/地板
    re.compile(r"\bfloor\s*\(|\bceil\s*\(", re.I),          # 量化台阶 (离散 cliff)
    re.compile(r">=?\s*[A-Za-z0-9]|<=?\s*[A-Za-z0-9]"),     # 条件式 x>=T
    re.compile(r"(clamp|clip|roof|ceiling|saturation)", re.I),  # 饱和/钳制
    re.compile(r"(分段|piecewise|if\s*\(|where\s*\(|\bstep\b)", re.I),  # 分段/指示
    re.compile(r"(e\^|exp\s*\(|Weibull|weibull)", re.I),    # 指数尾 (磨损加速)
    re.compile(r"(T_crit|D_crit|threshold|临界|阈值|拐点|knee)", re.I),  # 显式临界量
)


def formula_has_threshold_structure(formula: str) -> bool:
    """formula 含阈值/量化/条件结构 → True (杠杆层, 豁免 Q4 增益压缩)。"""
    f = (formula or "").strip()
    if not f:
        return False
    return any(p.search(f) for p in _LEVERAGE_PATTERNS)


def balanced_frontier_select(nodes, k: int, gap_weight: float = 0.5,
                             l1_quota: int = 0):
    """分支均衡 frontier：返回按优先级排序的 top-k 开放节点（未展开叶子）。

    l1_quota>0 时（v3, S56）：预留 l1_quota 个名额给最薄的 L1 分支
    （每分支 1 个，按分支总节点数升序），其余名额按 score 排序。
    治 v2 实测的 L1 饿死（62 根中 60 个 1-2 节点，绝对 deficit 竞争不过富分支）。

    候选 = 无子节点 且 非 degraded/wpoint 的节点；
    score = deficit + gap_weight * 公式变量缺口。
    deficit = max(L1 分支亏缺, L2 子分支亏缺)：
      L1 亏缺 = 全树最深分支 - 本 L1 分支平均深度（治 N1 独大/N4 饿死）；
      L2 亏缺 = 同 L1 内最深 L2 子分支 - 本 L2 子分支平均深度
      （治 12-20 实测的 L2 子分支饥饿：可靠性链在 Cost 分支内输给 PUE/电价，
        gold 命中 3/4→1/4，见 data/sm-balanced-frontier/result/gold-coverage-comparison.md）。
    单节点组不参与 deficit（无兄弟可比，deficit=0）。
    调用方沿用既有 T20/gate 管线（INST 叶子化等在后面照常过滤。
    """
    by_id = {n.id: n for n in nodes}
    children = {}
    for n in nodes:
        for p in (n.parent_ids or []):
            children.setdefault(p, []).append(n.id)

    def l1_l2_of(nid):
        """沿路径回溯返回 (L1 id, L2 id)；无 L2 祖先时 L2 退化为 L1。"""
        cur, seen, l1, l2 = nid, set(), None, None
        while cur and cur in by_id and cur not in seen:
            seen.add(cur)
            nn = by_id[cur]
            lv = str(nn.level)
            if lv == "L2" and l2 is None:
                l2 = cur
            if lv == "L1":
                l1 = cur
                break
            ps = nn.parent_ids or []
            cur = ps[0] if ps else None
        if l1 is None:
            return None, None
        return l1, (l2 or l1)

    def branch_of(nid):
        return l1_l2_of(nid)[0]

    def depth_of(nid):
        d, cur, seen = 0, nid, set()
        while cur and cur in by_id and cur not in seen:
            seen.add(cur)
            d += 1
            ps = by_id[cur].parent_ids or []
            cur = ps[0] if ps else None
        return d

    branch_depths = {}   # L1 -> [depths]
    l2_depths = {}       # (L1, L2) -> [depths]
    for n in nodes:
        l1, l2 = l1_l2_of(n.id)
        if not l1:
            continue
        d = depth_of(n.id)
        branch_depths.setdefault(l1, []).append(d)
        l2_depths.setdefault((l1, l2), []).append(d)
    ref_depth = max((max(v) for v in branch_depths.values()), default=0)
    # 每个 L1 内最深的 L2 子分支深度（L2 亏缺的参照系）
    l2_ref = {}
    for (l1, _l2), ds in l2_depths.items():
        l2_ref[l1] = max(l2_ref.get(l1, 0), max(ds))
    # 只有单个 L2 组的 L1 不参与 L2 deficit（无兄弟可比）
    l1_groups = {}
    for (l1, _l2) in l2_depths:
        l1_groups.setdefault(l1, set()).add(_l2)

    defined = set()
    for n in nodes:
        f = (n.formula or "").strip()
        if "=" in f:
            defined.add(f.split("=", 1)[0].strip())
        for pt in (n.param_table or []):
            if isinstance(pt, dict) and pt.get("name"):
                defined.add(pt["name"])

    cands = []
    for n in nodes:
        if children.get(n.id):
            continue  # 已展开过
        if n.status == "degraded" or getattr(n, "wpoint", False):
            continue
        l1, l2 = l1_l2_of(n.id)
        ds = branch_depths.get(l1, [])
        deficit_l1 = (ref_depth - sum(ds) / len(ds)) if len(ds) >= 2 else 0.0
        gds = l2_depths.get((l1, l2), [])
        deficit_l2 = (l2_ref.get(l1, 0) - sum(gds) / len(gds)) \
            if len(gds) >= 1 and len(l1_groups.get(l1, ())) >= 2 else 0.0
        score = max(deficit_l1, deficit_l2) + gap_weight * _bal_formula_gap(n, defined)
        cands.append((score, n.id, n))
    cands.sort(key=lambda t: (-t[0], t[1]))
    if l1_quota > 0 and cands:
        # v3b 配额制（S56, 12-21 v3 回归修复）：预留 l1_quota 个名额给最薄的
        # **真根** L1 分支（source=="given" = 初始分解产物）。
        # v3 实测教训: gap_check ROOT 会中途把叶子级事实误建成 L1 根
        # (source=="search" 孤儿, v3 有 43 个), 它们 0 后代 = "最薄",
        # 配额被孤儿劫持 → 56% 预算流向孤儿子树, 真根 N1(可靠性链) 饿死,
        # gold 53→47 回归。孤儿仍可走下方 score 路径竞争 (与 v2 行为一致),
        # 只是不再享受配额保底。
        # 每分支取其 score 最高的 1 个候选（lst 已按 score 降序，取 [0]）；
        # 分支按总节点数升序（最饿的先拿）。其余名额照旧按 score。
        real_roots = {n.id for n in nodes
                      if str(getattr(n, "level", "")) == "L1"
                      and getattr(n, "source", "") == "given"}
        cand_by_l1 = {}
        for t in cands:
            l1 = l1_l2_of(t[1])[0]
            if l1 and l1 in real_roots:
                cand_by_l1.setdefault(l1, []).append(t)
        thin_first = sorted(
            cand_by_l1.items(),
            key=lambda kv: (len(branch_depths.get(kv[0], [])), kv[0]))
        picked, seen = [], set()
        for _l1, lst in thin_first[:l1_quota]:
            if lst[0][1] not in seen:
                picked.append(lst[0])
                seen.add(lst[0][1])
        picked += [t for t in cands if t[1] not in seen][:k - len(picked)]
        return [n for _, _, n in picked]
    return [n for _, _, n in cands[:k]]


@dataclass
class NodeRecord:
    id: str
    claim: str
    level: str = "L0"
    source: str = "search"
    status: str = "pending"  # pending/verified/degraded/reworked
    evidence: str = ""
    corrected_claim: str = ""
    rework_count: int = 0
    parent_ids: list = field(default_factory=list)
    objective: Optional[dict] = None  # Decision 19: L0 终点目标函数（模型自估计，仅根节点带）
    edge_type: str = "cartesian"  # Decision 24 扩展 (idea #43): cartesian / quotient / stochastic
    search_query: str = ""  # D32: 模型生成的英文检索词（P1H_INDEX 已要求输出；之前被丢弃，导致检索永远用中文 claim）
    # 生成端结构化契约 (design §1.3, D 12-10): LLM 只吐语义字段, 机械层直接读 formula (零 NLP)。
    # 三者皆默认空 → 旧 run / 未升级的臂不受影响 (字段缺失时机械层 fallback 到 claim 正则)。
    formula: str = ""        # 定量结论的公式形式 `量 = 表达式` (机械层判, 零 NLP)
    # 2026-12-19: 参数表 (D 12-19 "候选 gpu 应该只是作为函数的索引" 的落点)——
    # 节点引用的常数声明 [{name, value, unit, source}]。evidence_tier tier 0
    # 要求等式里的非常面常数在此表内且 source 权威/题面，否则只算闭合不算实测。
    param_table: list = field(default_factory=list)
    description: str = ""    # 一句话文字描述 (语义层判)
    reasoning: str = ""      # 推理链: 依据什么/怎么算的 (语义层判)
    retrieval_sources: list = field(default_factory=list)  # D32: 该节点实际拿到的来源 [{url,type,title}]——信息获取度量的原料
    wpoint: bool = False  # T20c 规则 B: 出生轮工作点打标（is_workpoint 命中）；True = 叶子，不进 frontier
    # T37 (2026-12-12): 结构门禁——生成端运算关系标注。
    # LLM 在分解时标注该节点与兄弟节点如何运算得到父节点（如 "N5*N6" / "N5+N6" / "max(N5,N6)"）。
    # 空串 = 未标注（兼容旧臂）。机械层用此字段组装树级公式，闭合检查从"LLM 写公式"降到"结构组装"。
    op_relation: str = ""
    audited: bool = False  # gate(h): 叶子审计已强制回灌过一次（防震荡：每节点最多审计一次）
    gap_supplement: bool = False  # (已废弃 2026-12-13: 严格单父树, 无跨父共享节点; 保留字段仅为旧 ckpt 兼容)


@dataclass
class SMResult:
    nodes: list[NodeRecord]
    rounds_log: list[dict]
    final_state: str
    leak_hits_total: int = 0
    rework_events: list = field(default_factory=list)

