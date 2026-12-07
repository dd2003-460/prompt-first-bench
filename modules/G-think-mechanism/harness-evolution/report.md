# report · harness-evolution
# origin: ai · 2026-12-08 补写（结论摘自 research/harness-evolution-survey-20261120.md §3/§4）

## 结论（survey §3，自标 conf 0.8）
1. **装 Mem0 解决一半**：事实类记忆改善明显；抽象准则不解决（准则不是事实，召回不了，
   得内化成默认行为 → persona 层）。
2. **DGM 式自进化太重，机制可小规模借鉴**：archive+benchmark 验证对应"自己优化+subagent 测试"，
   但完整 DGM 每变体跑 SWE-bench 级 benchmark 跑不起。最小版 = prompt/规则改动 →
   pfb bench 验证 → 改动入 archive。
3. **真正缺口在召回侧**：事实召回（装 Mem0，或先试 Letta——MemGPT 的学术前身，工程更成熟）/
   准则内化（改 persona，调研复用/全局视角写进去不靠注入）/ 自主换页（模型自己决定加载什么规则，
   MemGPT 思路，不靠 hook 关键词触发）。

## 置信度
- ⚠️ 单源调研（arXiv 官方页查证，但无 ≥2 独立 LLM 交叉核验落盘）；
  §4 第一条待办正是"Mem0 LOCOMO 26% 数字交叉验证"——说明关键数字当时也未交叉验证。
- 素材缺口：§4 四项待办的执行结果无落盘记录，本单元停留在"调研完成、待办未闭环"。
