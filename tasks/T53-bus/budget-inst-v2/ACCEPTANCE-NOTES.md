# 验收期风险备忘 (Lead 读脚本时发现, 2026-11-29)

1. **G1/G2 的 n2_base=0 陷阱**: G1/G2 的 pass 条件 = drop>=0.5 且 n2_base>0。
   若本地判官对 300-r1 给的 2 分叶数 n2_base=0 (外部判官对该 run 极严: gemini 总 2 分, chatgpt 倾向 0/1),
   则 drop=None → 自动 fail, 但这是"无信号可测"不是"判官坏"。
   验收时: n2_base=0 的 G1/G2 记 UNINTERPRETABLE, 不记 FAIL; 此时 G3+G4+G5 决定仪器可用性, 并在判决中标注
   "2 分档在本数据集上稀疏, cond_depth 主要靠 0/1 区分度"。
2. **外部判官长文本方差**: gemini 300-r1 总 2 分 vs 150-r1 总 12 分 (反向), 证明外部 LLM 只能做 rubric 有效性
   验证 (G5), 不能参与计分。主信号 = 本地 8787 temp=0。
3. **G5 已过**: 150-r1 chatgpt vs gemini 叶级一致率 0.62 ≥ 0.60 (commit 493fd2693)。
