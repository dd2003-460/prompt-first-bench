# DEPRECATED 2026-12-01 — 勿用于新实验。
# 本文件是自建关键词/重跑仪器，已被官方 eval 取代：
#   评分: experiments/stage-ablation/oood-probe/score_gold_coverage_baseline.py（语义判官）
#   bare 臂产物: experiments/stage-ablation/oood-probe/sm-q*-bare-r*.json（官方已跑）
# 保留原因: research/bare-vs-graph-20261201.md 等文档引用本仪器作为数字溯源。

"""gold 叶子覆盖 scorer：关键词匹配（保守口径：gold 叶子的核心词出现在产物文本中=命中）。
用法: python3 gold-scorer.py <result.json|raw.txt> <Q3|Q2|Q4> [--field text|auto]
result.json 自动拼 factors+subs+gaps 全文；raw.txt 直接用全文。
"""
import json, re, sys

GOLD = {
"Q3": {
 "调度效率 sched_eff": ["调度"],
 "KV缓存管理 kv_mgmt": ["KV缓存", "KV cache", "KV Cache", "paged"],
 "批量策略 batch_eff": ["批处理", "批量", "batch"],
 "算子/kernel效率 kernel_eff": ["算子", "kernel", "Kernel", "FlashAttention", "算子融合"],
 "延迟TTFT": ["TTFT"],
 "延迟TPOT": ["TPOT"],
 "并发上限 n_slo": ["并发"],
 "KV碎片率 frag_rate": ["碎片"],
 "最大并发 n_mem": ["显存占用", "显存分配", "显存约束"],
 "前缀缓存 prefix_cache": ["前缀缓存", "prefix"],
 "部署复杂度 setup": ["部署复杂度", "部署难度", "安装复杂度"],
 "升级排障成本 maint": ["升级", "排障", "维护成本"],
 "可观测性 observability": ["监控", "可观测", "观测"],
 "量化支持 quant": ["量化"],
 "投机解码 spec_decode": ["投机解码", "speculative"],
 "长上下文 long_ctx": ["长上下文"],
 "硬件兼容 hw_ok": ["硬件兼容", "驱动兼容"],
 "模型支持 model_ok": ["模型支持", "模型兼容"],
},
"Q2": {
 "代码基准分": ["代码补全", "HumanEval", "MBPP", "代码基准", "BLEU"],
 "指令基准分": ["指令跟随", "MMLU", "IFEval", "指令基准"],
 "基准→任务迁移系数 transfer": ["迁移系数", "迁移"],
 "幻觉/拒答率 halluc_rate": ["幻觉"],
 "API单价": ["API单价", "API 单价", "token单价", "$/1K", "$/千"],
 "token画像": ["token画像", "token 画像", "输入输出长度分布"],
 "所需GPU数": ["GPU数", "显存占用", "GPU数量"],
 "自部署每小时成本与产出": ["自部署", "部署成本", "每小时成本"],
 "API/自部署breakeven u_break": ["breakeven", "盈亏", "临界并发", "切换阈值"],
 "延迟三件套": ["延迟"],
 "上下文窗口": ["上下文窗口", "上下文长度"],
 "许可证 license": ["许可证", "license", "License", "Apache", "MIT"],
 "微调可用性": ["微调"],
 "工具链成熟度": ["工具链", "vLLM支持", "框架支持"],
 "社区与长期风险": ["社区", "长期风险", "维护风险"],
},
"Q4": {
 "切块质量 chunk_quality": ["分块", "切块", "chunk"],
 "嵌入相关性 embed_quality": ["嵌入", "embedding", "Embedding"],
 "重排效果 rerank_gain": ["重排", "rerank"],
 "上下文内定位 in_ctx_localization": ["定位"],
 "上下文内作答正确率": ["作答正确", "回答正确", "答案准确", "准确性"],
 "幻觉率 halluc_rate": ["幻觉"],
 "索引构建成本 index_build": ["索引构建", "索引"],
 "调参成本 tune_cost": ["调参", "参数调优"],
 "摊销问答数 Q_amortize": ["摊销"],
 "检索边际成本": ["检索成本", "检索边际"],
 "输入token数 in_tok": ["输入token", "输入 token"],
 "输出token数 out_tok": ["输出token", "输出 token"],
 "每token单价 price": ["单价", "token价格"],
 "检索延迟 t_retrieval": ["检索延迟"],
 "生成延迟 t_gen": ["生成延迟"],
 "端到端p95 e2e_p95": ["p95", "端到端延迟"],
 "文档规模门槛 doc_scale": ["规模门槛", "文档规模", "50万页", "文档总量"],
 "更新频率 update_freq": ["更新频率", "增量更新", "文档更新"],
 "数据合规 privacy": ["合规", "隐私"],
 "可引用性 citability": ["引用", "溯源", "可引用"],
},
}

def text_of(path):
    if path.endswith(".json"):
        r = json.load(open(path))
        parts = []
        for f in r.get("factors", []):
            parts.append(f"{f.get('id','')} {f.get('name','')}")
            sd = f.get("sub_detail", {})
            for k, v in (sd.items() if isinstance(sd, dict) else []):
                parts.append(f"{k} {v.get('deliverable','')} {v.get('acceptance','')}" if isinstance(v, dict) else str(k))
        for g in r.get("gaps", []):
            parts.append(g.get("text", "") if isinstance(g, dict) else str(g))
        return "\n".join(parts)
    return open(path).read()

def main():
    path, q = sys.argv[1], sys.argv[2]
    text = text_of(path)
    leaves = GOLD[q]
    hits, misses = [], []
    for name, kws in leaves.items():
        (hits if any(k in text for k in kws) else misses).append(name)
    n = len(leaves)
    print(f"{q}: {len(hits)}/{n} = {len(hits)/n:.0%}")
    print("HIT :", ", ".join(hits))
    print("MISS:", ", ".join(misses))

if __name__ == "__main__":
    main()
