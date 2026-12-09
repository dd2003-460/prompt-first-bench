#!/usr/bin/env python3
"""TASK-PB-11: personal gold 树深化到 ≥30 节点（过程级分解, v2）.

只增不删不改：既有节点除 children 数组单调追加（保持原顺序前缀）外逐字段零改动，
脚本内置断言（assert_unmodified）。两类新增：
  1) 候选枚举分支：anchor 节点下追加 enum 节点 + ≥4 具体候选叶（型号级, 价格/关键规格）。
     08 域值取自 PB-9 候选表 phasediagrams/personal-08-phase.md §3（逐条估计）；
     07 域无 PB-9 产出, 值从现树 note 价格带 + 参数知识估并标"估计"。
  2) 过程链展开：每个"测法=X"叶子下追加 协议→采集→汇总 3 过程节点
     （definition 做什么 / note 怎么做+判对错标准, 正交不拆同义节点）。

新增节点全带值层三组字段：constant_of（值+来源, 量级估计标"估计"）
+ contradiction_status=unsplit + contradiction_observed_at + pending_verify。
可复跑（幂等：已存在的新节点 id 跳过）。
用法: python3 pb11_deepen_0N.py personal-07 personal-08
"""
import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # pfb/bench/personal (script 位于 pfb/bench/personal/scripts/)
ROOT = BASE.parents[1]                       # pfb root
NOW = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")


def mk(id_, label, parent, kind, note, definition, const_of):
    return {"id": id_, "label": label, "parent": parent, "split_kind": kind,
            "formula": None, "vars": [], "children": [],
            "note": note, "definition": definition, "constant_of": const_of,
            "pending_verify": True, "contradiction_status": "unsplit",
            "contradiction_observed_at": NOW}


# ---- personal-08（手机, 17→38）----
# 候选值: PB-9 候选表 phasediagrams/personal-08-phase.md §3（价格=note 价格带内取值, 逐条估计）
NEW_08 = [
    # 过程链: N-1.2 耐用年限（原测法=电池健康度月度记录+厂商系统更新承诺）
    mk("N-1.2.1", "耐用年限-协议定义", "N-1.2", "proc:P1",
       "定义寿命终止判据: 最大电池健康度(最大容量/出厂容量)<80% 或 厂商停止系统更新, 先到者定寿命终点; 判对错=判据是否事先书面固定、全程不换标准",
       "把'耐用年限'拆成可记录的客观终止事件, 消除事后回忆偏差",
       "80% 电池健康度阈值 (行业惯例, 量级估计, 数值属值层 C4)"),
    mk("N-1.2.2", "耐用年限-数据采集", "N-1.2", "proc:P2",
       "每月固定日期记录电池最大容量百分比(设置→电池), 厂商系统更新政策变更当日记录; 判对错=采样间隔≤30天且无断档",
       "积累时间序列供趋势拟合",
       "月度采样频率 (协议规定, 数值属值层 C4)"),
    mk("N-1.2.3", "耐用年限-汇总校准", "N-1.2", "proc:P3",
       "线性外推衰减斜率求健康度达 80% 的月份, 与厂商更新截止日取 min 得 Y_life; 判对错=外推点落在观测带内±0.5年且两终止事件均已计入",
       "把散点记录压成单个年限值",
       "±0.5 年容差 (经验设定, 量级估计, 数值属值层 C4)"),
    # 过程链: N-1.3 残值（原测法=二手平台同款近3个月成交均价）
    mk("N-1.3.1", "残值-协议定义", "N-1.3", "proc:P1",
       "定义取样规则: 二手平台同款近 3 个月成交(非挂牌)价, 外观九成新以上, 官方保修期内; 判对错=取样规则事先固定、不随行情选择性取样",
       "锁死'残值'的操作定义, 防幸存者偏差",
       "近3个月/九成新/保修内 (协议规定, 数值属值层 C4)"),
    mk("N-1.3.2", "残值-数据采集", "N-1.3", "proc:P2",
       "每季度抓同款成交均价 ≥10 条并存档原始链接; 判对错=样本量达标且链接可回访核验",
       "形成可审计的价格样本池",
       "≥10 条/季 (协议规定, 数值属值层 C4)"),
    mk("N-1.3.3", "残值-汇总校准", "N-1.3", "proc:P3",
       "样本均值 ÷ 当年新机价 = 残值率; 判对错=残值率落入 tree N-1.3 黑盒带 [10%,40%], 越界则复查取样规则",
       "把样本池换算成 Res/P 比率",
       "[10%,40%] (tree N-1.3 B2 note, 引用)"),
    # 过程链: N-2.1 性能（原测法=安兔兔/Geekbench 跑分+重度使用帧率实测）
    mk("N-2.1.1", "性能-协议定义", "N-2.1", "proc:P1",
       "定义测试矩阵: 安兔兔总分 + Geekbench 单核/多核 + 30 分钟重度负载(游戏/编译)平均帧率与温度; 判对错=矩阵事先固定、跨候选同条件执行",
       "把'性能'拆成可比对的客观指标束",
       "30 分钟重度负载时长 (协议规定, 数值属值层 C4)"),
    mk("N-2.1.2", "性能-数据采集", "N-2.1", "proc:P2",
       "按矩阵逐候选执行并录屏/截图存档, 每指标 ≥3 次取中位; 判对错=次数达标且原始记录可回看",
       "产出原始指标数据",
       "≥3 次取中位 (协议规定, 数值属值层 C4)"),
    mk("N-2.1.3", "性能-汇总校准", "N-2.1", "proc:P3",
       "指标归一到 [0,10] 并按 A2 用途分布加权合成 Perf; 判对错=权重和为 1 且与 A2 声明一致",
       "把指标束合成单一效用分",
       "权重和=1 (协议规定, 数值属值层 C4)"),
    # 过程链: N-2.2 屏幕（原测法=显示参数规格页+户外强光实测+观感自评）
    mk("N-2.2.1", "屏幕-协议定义", "N-2.2", "proc:P1",
       "定义维度与权重: 峰值亮度/色准 ΔE/护眼(频闪与蓝光) 各占 1/3, 主观观感 0-10 自评; 判对错=维度与权重事先固定",
       "把'屏幕'拆成正交可测维度",
       "三维各 1/3 (协议规定, 数值属值层 C4)"),
    mk("N-2.2.2", "屏幕-数据采集", "N-2.2", "proc:P2",
       "规格页取亮度/刷新率, 户外强光(晴天正午)实拍可用性, 同屏显示色差对比观感; 判对错=三渠道数据齐全且场景可复现",
       "收集客观规格+实测+主观三路证据",
       "晴天正午户外场景 (协议规定, 数值属值层 C4)"),
    mk("N-2.2.3", "屏幕-汇总校准", "N-2.2", "proc:P3",
       "按权重合成 Scr∈[0,10]; 判对错=合成值与任一极端维度偏离 ≤2 分(防单项失真主导)",
       "合成单一屏幕效用分",
       "偏离 ≤2 分 (经验设定, 量级估计, 数值属值层 C4)"),
    # 过程链: N-2.3 拍照（原测法=DXOMARK 评分+同场景样张盲评）
    mk("N-2.3.1", "拍照-协议定义", "N-2.3", "proc:P1",
       "定义场景矩阵: 日间/夜景/人像/视频 各 2 组同场景同构图; 判对错=矩阵事先固定且对照组(现役机)在场",
       "把'拍照'拆成场景化可比测试",
       "4 场景×2 组 (协议规定, 数值属值层 C4)"),
    mk("N-2.3.2", "拍照-数据采集", "N-2.3", "proc:P2",
       "按矩阵拍摄原片(不后期)存档, DXOMARK 现行评分记录在案; 判对错=原片哈希存档且评分日期注明",
       "产出盲评素材与第三方基准",
       "原片不后期 (协议规定, 数值属值层 C4)"),
    mk("N-2.3.3", "拍照-汇总校准", "N-2.3", "proc:P3",
       "同场景样张盲评(隐去机型, 3 人投票)与 DXOMARK 分各占 1/2 合成 Cam∈[0,10]; 判对错=盲评不知晓机型且票数记录可查",
       "合成单一拍照效用分",
       "盲评:第三方 1:1 (协议规定, 数值属值层 C4)"),
    # 过程链: N-2.4 生态锁定（原测法=迁移清单枚举+试用一周自评）
    mk("N-2.4.1", "生态-协议定义", "N-2.4", "proc:P1",
       "枚举迁移清单项(账号/照片云/支付/配件/家庭共享)并逐项标迁移成本 0/1/2; 判对错=清单事先固定、不漏现役高频项",
       "把'锁定'物化成逐项成本表",
       "成本刻度 0/1/2 (协议规定, 数值属值层 C4)"),
    mk("N-2.4.2", "生态-数据采集", "N-2.4", "proc:P2",
       "候选机试用一周, 每日记摩擦事件(打不开/要重买/功能缺失)并归类到清单项; 判对错=试用满 7 天且日志连续",
       "积累真实使用摩擦证据",
       "试用 7 天 (协议规定, 数值属值层 C4)"),
    mk("N-2.4.3", "生态-汇总校准", "N-2.4", "proc:P3",
       "清单项成本合计折算基线分, 摩擦事件密度修正, 合成 Eco∈[0,10]; 判对错=Eco 与清单项合计方向一致(低成本→高分)",
       "合成单一生态效用分",
       "方向一致性 (协议规定, 判据无数值)"),
    # 候选枚举分支: N-1 下追加（值=P B-9 候选表 §3, 逐条估计）
    mk("N-1.4", "候选枚举（PB-9 候选表, 手机型号级）", "N-1", "enum",
       "PB-9 候选表 6 候选: 价格=tree N-1.1 价格带内取值, 规格逐条估计; 各候选代入 P_annual=(P-Res)/Y_life 与效用侧打分; M5 超旗舰带上沿(Pro 溢价, 估计, D 可裁决剔除)",
       "候选空间枚举: 每个候选带价格+关键规格, 是成本/效用公式的代入对象",
       "6 候选 (PB-9 候选表 §3, 引用)"),
    mk("N-1.4.1", "Redmi Note 13（中端）", "N-1.4", "leaf:cand",
       "PB-9 M1: 中端档, 50MP+OIS, 性能指数 1.00; 成本侧 60/66 格 argmin 赢家(PB-9 §5)",
       "候选 1: 最便宜中端机, 成本侧基线",
       "¥1,500/3年/残值20% (PB-9 候选表, 估计, 数值属值层 C4)"),
    mk("N-1.4.2", "Realme GT Neo6 SE（中端）", "N-1.4", "leaf:cand",
       "PB-9 M2: 中端档, 50MP+OIS, 性能指数 1.05; 被 M1 全格支配(同年限同残值贵¥300, PB-9 §8)",
       "候选 2: 中端次选, 成本侧被 M1 支配",
       "¥1,800/3年/残值20% (PB-9 候选表, 估计, 数值属值层 C4)"),
    mk("N-1.4.3", "小米 14（旗舰）", "N-1.4", "leaf:cand",
       "PB-9 M3: 旗舰档, 50MP+OIS, 性能指数 1.00; 被 M1 成本支配+被 M4 效用压制(PB-9 §8)",
       "候选 3: 国产旗舰, 双重劣势",
       "¥4,299/4年/残值30% (PB-9 候选表, 估计, 数值属值层 C4)"),
    mk("N-1.4.4", "iPhone 15（旗舰）", "N-1.4", "leaf:cand",
       "PB-9 M4: 旗舰档, 48MP+OIS, 性能指数 1.30; 游戏×¥7000 格唯一可行(PB-9 §5)",
       "候选 4: iOS 旗舰, 游戏地板下唯一解",
       "¥5,999/4年/残值35% (PB-9 候选表, 估计, 数值属值层 C4)"),
    mk("N-1.4.5", "iPhone 15 Pro（旗舰）", "N-1.4", "leaf:cand",
       "PB-9 M5: 旗舰档, 48MP+OIS, 性能指数 1.45; 超 ¥7000 预算档, 成本侧无胜格(PB-9 §5/§8)",
       "候选 5: Pro 溢价候选, 超带上沿(估计, D 可裁决剔除)",
       "¥7,999/4年/残值40% (PB-9 候选表, 估计, 超旗舰带上沿, 数值属值层 C4)"),
    mk("N-1.4.6", "三星 Galaxy S24（旗舰）", "N-1.4", "leaf:cand",
       "PB-9 M6: 旗舰档, 50MP+OIS, 性能指数 1.25; 同 M4 价位残值更低性能更低, 全格被 M4 支配(PB-9 §8)",
       "候选 6: 安卓旗舰, 被 M4 支配",
       "¥5,999/4年/残值30% (PB-9 候选表, 估计, 数值属值层 C4)"),
]

# ---- personal-07（笔记本, 29→35）----
# 07 域无 PB-9 产出: 候选值=现树 note 价格带(MBP ¥1.5万-6万 / Win ¥0.8万-2万 / 显卡坞 ¥3k-8k)
# + 参数知识, 逐条标"估计"
NEW_07 = [
    # 过程链: N-2.2 配件+能耗−残值摊销（原测法=三年期折旧表+二手行情季度跟踪）
    mk("N-2.2.1", "摊销-协议定义", "N-2.2", "proc:P1",
       "定义摊销口径: 3 年期直线折旧(与 A3 一致) + 能耗按 [50,150]W×日均开机小时×电价; 判对错=折旧期与 A3 假设一致、能耗功率区间取自有源",
       "把'摊销'拆成折旧+能耗两个可分别核算的分量",
       "3 年期/[50,150]W (tree N-2.2 note + A3, 引用)"),
    mk("N-2.2.2", "摊销-数据采集", "N-2.2", "proc:P2",
       "季度抓二手行情同款成交价 ≥10 条存档; 月度记日均开机小时与电费账单; 判对错=行情样本量达标且能耗账连续",
       "积累残值与能耗的时间序列",
       "≥10 条/季 (协议规定, 数值属值层 C4)"),
    mk("N-2.2.3", "摊销-汇总校准", "N-2.2", "proc:P3",
       "年化摊销=(购价×(1-残值率)/3)+年化能耗; 判对错=残值率落入 [10%,40%] 带内, 越界复查行情取样",
       "合成 TCO 的年化摊销项",
       "[10%,40%] (tree N-2.2 note, 引用)"),
    # 过程链: N-3.1 便携效用（原测法=出行日数×场景自评量表）
    mk("N-3.1.1", "便携-协议定义", "N-3.1", "proc:P1",
       "定义场景量表: 通勤/差旅/咖啡馆办公 各 0-10 自评维度(重量/续航/噪音), 出行日数按周记录; 判对错=量表与场景列表事先固定",
       "把'便携'拆成场景化可评维度",
       "3 场景×0-10 (协议规定, 数值属值层 C4)"),
    mk("N-3.1.2", "便携-数据采集", "N-3.1", "proc:P2",
       "连续 4 周记出行日数与每场景即时评分(当时记, 不回填); 判对错=满 28 天且评分时间戳在场景发生时 ±2 小时内",
       "积累真实移动办公证据",
       "4 周/±2 小时 (协议规定, 数值属值层 C4)"),
    mk("N-3.1.3", "便携-汇总校准", "N-3.1", "proc:P3",
       "U_port=Σ(场景评分×场景频次占比)×出行日数占比, 归一到 [0,10]; 判对错=频次占比和为 1 且与 A2 权重方向一致",
       "合成单一便携效用分",
       "占比和=1 (协议规定, 数值属值层 C4)"),
    # 过程链: N-3.2 双机协同效用（原测法=双机分工方案枚举+周负载日志）
    mk("N-3.2.1", "协同-协议定义", "N-3.2", "proc:P1",
       "枚举分工方案(27B 在哪台/Agent 分工/远程互访)并定周负载日志字段(任务→机器→耗时); 判对错=方案枚举覆盖 N-4.2 路线且日志字段固定",
       "把'协同'物化成可记录的分工矩阵",
       "日志字段固定 (协议规定, 判据无数值)"),
    mk("N-3.2.2", "协同-数据采集", "N-3.2", "proc:P2",
       "连续 4 周按日志字段记每台机器的任务与耗时, 周末汇总; 判对错=满 28 天且无整周缺失",
       "积累真实双机负载分布",
       "4 周 (协议规定, 数值属值层 C4)"),
    mk("N-3.2.3", "协同-汇总校准", "N-3.2", "proc:P3",
       "U_dual=负载利用率×任务完成度自评, 归一到 [0,10]; 判对错=利用率=已用负载/可用负载, 分母口径写明",
       "合成单一协同效用分",
       "利用率口径 (协议规定, 判据无数值)"),
    # 候选枚举分支: N-2 下追加（值=现树 note 价格带 + 参数知识, 逐条估计）
    mk("N-2.3", "候选枚举（型号级, 07 域无 PB-9 产出, 值=note 价格带+参数知识估计）", "N-2", "enum",
       "5 候选与 N-6 一一对应(具象化价格/规格): 价格带取自 tree N-2.1/N-2.2/N-6.4 note, 规格为参数知识估计; 各候选代入 N-1..N-3 打分, 受 N-4 过滤",
       "候选空间具象化: 每个候选带价格+关键规格, 供 TCO 与效用公式代入",
       "5 候选 (tree N-6 候选集, 引用)"),
    mk("N-2.3.1", "MacBook Pro M 系（36-64GB 档）", "N-2.3", "leaf:cand",
       "M 基座/Ultra × 36-64GB, 带宽 273-546 GB/s 档; 27B INT4 可载(FP8 需 64GB 档); 对应 N-6.1",
       "候选 1: 苹果一体机路线, 便携最高",
       "¥1.5万-3.5万 (note 价格带内取值, 估计, 数值属值层 C4)"),
    mk("N-2.3.2", "Win 笔记本+雷电 eGPU（RTX 4090 级）", "N-2.3", "leaf:cand",
       "Win 机+Sonnet 等显卡坞+独显; 雷电带宽折损 ~10-20%(参数知识估计), 27B 推理可行(CUDA); 对应 N-6.2, 符合 N-4.2 路线",
       "候选 2: 可扩展路线, 强卡二次利用",
       "¥1.1万-2.8万 (Win ¥0.8万-2万+显卡坞 ¥3k-8k, note 价格带叠加, 估计, 数值属值层 C4)"),
    mk("N-2.3.3", "台式机+便携屏（多卡位）", "N-2.3", "leaf:cand",
       "桌面平台 CPU+独显/多卡+便携屏外接; 性能/TCO 高, 便携效用低; 对应 N-6.3",
       "候选 3: 性能天花板路线, 牺牲便携",
       "¥0.8万-2万 (note Win 机价格带, 估计, 数值属值层 C4)"),
    mk("N-2.3.4", "二手 V100 路线（Win 端）", "N-2.3", "leaf:cand",
       "二手 PCIe V100(~¥1000)+显卡坞带电源(~¥600); 仅 Win 端可行(Mac eGPU 不支持 CUDA, N-4.4); 对应 N-6.4",
       "候选 4: 极致性价比路线, 二手风险",
       "~¥1600 合计 (tree N-6.4 note, 引用)"),
    mk("N-2.3.5", "维持现有双机（baseline, 零新增）", "N-2.3", "leaf:cand",
       "现有 MBP+Win 机, 零新增成本; 27B 吞吐受限于现有内存/带宽, 本机实测 tok/s 可得; 对应 N-6.5",
       "候选 5: 不采购基线, 机会成本参照",
       "¥0 新增 (tree N-6.5 note, 引用)"),
]

DOMAINS = {
    "personal-07": {"news": NEW_07, "enum_anchor": "N-2.3",
                    "header": "PB-11 v2 深化 (29→44 节点: 3 条过程链 9 节点 + 候选枚举 6 节点(1 enum+5 候选), 07 域无 PB-9 产出, 候选值=note 价格带+参数知识估计)"},
    "personal-08": {"news": NEW_08, "enum_anchor": "N-1.4",
                    "header": "PB-11 v2 深化 (17→42 节点: 6 条过程链 18 节点 + 候选枚举 7 节点(1 enum+6 候选), 候选值取自 PB-9 候选表 §3, 逐条估计)"},
}


def assert_unmodified(old_nodes, new_nodes):
    """既有节点零改动: 除 children 单调追加(原顺序前缀)外逐字段相等."""
    old = {n["id"]: n for n in old_nodes}
    ids_new = [n["id"] for n in new_nodes]
    assert len(ids_new) == len(set(ids_new)), "节点 id 重复"
    added = set(ids_new) - set(old)
    for n in new_nodes:
        oid = n["id"]
        if oid in added:
            continue
        o = old[oid]
        for k, v in o.items():
            if k == "children":
                nc = n[k]
                assert nc[:len(v)] == v, f"{oid}: children 非单调追加 {v} -> {nc}"
            else:
                assert n.get(k) == v, f"{oid}: 字段 {k} 被改动 {v!r} -> {n.get(k)!r}"
    # 父指针/children 一致性
    by_id = {n["id"]: n for n in new_nodes}
    for n in new_nodes:
        if n["parent"] is not None:
            assert n["parent"] in by_id, f"{n['id']}: parent {n['parent']} 不存在"
        for c in n["children"]:
            assert c in by_id and by_id[c]["parent"] == n["id"], f"{n['id']} <-> {c} 父子不一致"
    # 新节点值层字段齐全 + definition 非空非自指
    for n in new_nodes:
        if n["id"] in added:
            assert n.get("definition", "").strip(), f"{n['id']}: definition 为空"
            assert n["label"] not in n["definition"], f"{n['id']}: definition 疑似自指"
            for f in ("constant_of", "contradiction_status", "contradiction_observed_at"):
                assert n.get(f), f"{n['id']}: 缺值层字段 {f}"
            assert n.get("pending_verify") is True, f"{n['id']}: 缺 pending_verify"
    return len(new_nodes) - len(old)


def md_line(indent, n, by_id):
    val = ""
    if n.get("constant_of"):
        val = "  " + n["constant_of"].split("(")[0].strip()
    defn = ""
    if n.get("definition"):
        defn = f"\n{'  ' * indent}    ↳ {n['definition']}"
    return f"{'  ' * indent}├─ {n['id']}  {n['label']}  [{n['split_kind']}]{val}{defn}"


def gen_md(dom, d, p):
    ns = d["nodes"]
    by_id = {n["id"]: n for n in ns}
    root = by_id["N-0"]
    lines = [
        "# 2026-12-09: PB-11 v2 深化（过程级分解，节点数 %d）" % len(ns),
        "# origin: ai · 2026-12-09 · personal-08 手机域" if dom == "personal-08"
        else "# origin: ai · 2026-12-09 · personal-07 笔记本域",
        "# v2 镜像: %s" % DOMAINS[dom]["header"],
        "# 既有节点零改动（PB-11 断言 PASS）; 新增节点带 definition + 值层三组字段",
        "",
        "```",
        "%s  %s  [%s]" % (root["id"], root["label"], root["split_kind"]),
    ]

    def walk(n, ind):
        for c in n["children"]:
            cn = by_id[c]
            lines.append(md_line(ind + 1, cn, by_id))
            walk(cn, ind + 1)

    walk(root, 0)
    lines.append("```")
    lines.append("")
    lines.append("> 过程节点(proc:P*)= 协议定义→数据采集→汇总校准 三段; 候选节点(leaf:cand)= 型号级具象候选;")
    lines.append("> 值层字段: constant_of(值+来源) / contradiction_status=unsplit / pending_verify(量级估计)。")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")


def deep_one(dom):
    cfg = DOMAINS[dom]
    gp = BASE / "gold" / dom / "tree.json"
    d = json.loads(gp.read_text(encoding="utf-8"))
    old = [dict(n) for n in d["nodes"]]
    by_id = {n["id"]: n for n in d["nodes"]}
    # 声明序=拓扑序(父先于子); 逐节点注入, 幂等
    seen = set(by_id)
    added = 0
    for nn in cfg["news"]:
        assert nn["parent"] in seen, f"{dom}/{nn['id']}: parent {nn['parent']} 未在前声明"
        if nn["id"] in by_id:
            continue  # 幂等: 已注入
        by_id[nn["id"]] = nn
        d["nodes"].append(nn)
        by_id[nn["parent"]]["children"].append(nn["id"])
        seen.add(nn["id"])
        added += 1
    n_new = assert_unmodified(old, d["nodes"])
    assert n_new == added, f"断言计数不符: {n_new} != {added}"
    assert len(d["nodes"]) >= 30, f"{dom}: 节点数 {len(d['nodes'])} < 30"
    cands = sum(1 for n in d["nodes"] if n["split_kind"] == "leaf:cand")
    assert cands >= 4, f"{dom}: 候选 {cands} < 4"
    enum = by_id[cfg["enum_anchor"]]
    assert enum["split_kind"] == "enum" and len(enum["children"]) == cands, f"{dom}: enum 子节点数不符"
    d["node_count"] = len(d["nodes"])
    if cfg["header"] not in d["$comment"]:  # 幂等: 防复跑重复追加
        d["$comment"] = d["$comment"] + " · " + cfg["header"]
    gp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gen_md(dom, d, BASE / "gold" / dom / "tree.md")
    return {"domain": dom, "before": len(old), "after": len(d["nodes"]),
            "added": added, "candidates": cands}


def main():
    doms = sys.argv[1:] or list(DOMAINS)
    outs = []
    for dom in doms:
        outs.append(deep_one(dom))
    print(json.dumps({"ok": True, "now": NOW, "results": outs}, ensure_ascii=False, indent=2))
    rec = BASE / "gold" / "selftest-pb11" / "deepen-record.json"
    prev = json.loads(rec.read_text(encoding="utf-8")) if rec.exists() else {"records": []}
    prev["records"].extend(outs)
    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps(prev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
