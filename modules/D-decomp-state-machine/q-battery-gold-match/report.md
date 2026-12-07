# origin: ai
# q-battery-gold-match 单元 · report（结论带文件指针 + 置信度）

## 结论
1. **27b 01 阶段覆盖 40-50% gold 叶子，题间稳定**（Q3 53%→折算59% / Q2 ~38% / Q4 ~45%，reworks=0 首轮 PASS）。
   方差小 = 系统性上限非随机。→ `research/q-battery-gold-match-20261201.md`（conf 0.75）
2. **框定错位三题一致**：gold 分解标量目标（成本因子 c=f(因子)），LLM 分解项目域（系统工程清单）；
   gold 的"常见误读"陷阱正是"问成本因子，答系统工程清单"。→ 同文件 §两个系统性发现（conf 0.8）
3. **结构点三题全漏**：常数当变量 / breakeven 只进 gap / 规模门槛未识别。
   → 同文件（conf 0.8）；Q3 细目 → `research/q3-gold-match-20261201.md`
4. **"塞证据自己并"无效，"显式点名补"有效**：证据进 prompt 且影响输出（267→6330 字符），
   但新概念不入因子树；q2m 显式点名 4/4。检索节点必须三段管线（检索→提取→点名补）。
   → `research/retrieval-node-20261201.md`（conf 0.8，隔离测试一手）
5. **gold 自身效度已核验**：SLO 数字工程上 aggressive-but-not-unrealistic（ChatGPT 单源）；
   3090 微架构规格双源一致（GA102 whitepaper 锚）。→ `research/q3-slo-validity-20261201.md`、`research/q3v3-n7-spec-verify-20261201.md`（conf 0.85）

## 素材缺口
- q2/q4 的 `-gold-match-result.json` 机器可读产物未找到（报告声称存在），分数只能引 md 表格（同源单文件）。
- Q3 gold 原文件 `experiments/stage-ablation/gold/Q3.md` 现已不在该路径，无法复核 25 节点结构（见 data.md）。
