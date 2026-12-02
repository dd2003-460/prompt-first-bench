# R5e 异族盲检回执（环外校验）· 2026-12-02

# origin: ai

## 动机
R5e 降级判决此前是**同族-only**（qwen3.8-27b 判官评 27b 被测，自指环，red-team 规则封顶 conf=中）。
D 质疑"其余路径都堵死/无法计算吗"——指出我跳过了异族复判这条更 principled 的环外校验。
本回执补上：用 2 个独立异族模型家族盲判 8 个 L4 机制概念，破自指环。

## 方法
- 材料：`sm-t0-{bare,r5e}-r1.json` 两树匿名化为"树甲/树乙"（seed=20261202，甲=bare 乙=r5e），
  8 个 L4 gold 概念（C1-C8）+ 题面背景，判定标准=机制是否被实质表达（允许术语/粒度不同）。
- 材料 sha256 前缀：`4f73fdd154091e61`；映射单独存 scratch/r5e-xfamily-label-map.txt。
- 两个异族家族（均非同族 qwen3.8-27b）：
  1. OpenAI（ChatGPT，ego-browser 登录态）→ scratch/r5e-xfamily-chatgpt.json
  2. Google（Gemini，ego-browser 登录态）→ scratch/r5e-xfamily-gemini.json
- 同族基线：`sm-t0-{bare,r5e}-r1-pernode-v5.json`（qwen3.8-27b，temp 0）。

## 判定矩阵（r1）
C1=gather粒度失配 C2=η_gather带宽折损 C3=M=1路由向量核 C4=算术强度定位
C5=向量核利用率roofline C6=compute方向 C7=memory方向(KV线性) C8=最优batch交叉点

| C   | 同族bare | 同族r5e | CGPT甲 | CGPT乙 | Gem甲 | Gem乙 |
|-----|---------|---------|--------|--------|-------|-------|
| C1  | MISS    | MISS    | MISS   | MISS   | MISS  | MISS  |
| C2  | **HIT** | **HIT** | MISS   | MISS   | MISS  | MISS  |
| C3  | MISS    | MISS    | MISS   | MISS   | MISS  | MISS  |
| C4  | MISS    | MISS    | PART   | PART   | PART  | PART  |
| C5  | **HIT** | **HIT** | MISS   | PART   | MISS  | MISS  |
| C6  | MISS    | MISS    | PART   | PART   | PART  | PART  |
| C7  | HIT     | HIT     | HIT    | HIT    | HIT   | HIT   |
| C8  | MISS    | MISS    | PART   | PART   | MISS  | MISS  |

两异族互相一致：13/16（分歧全在 PARTIAL↔MISS 边界，C5乙/C8）。

## 两个发现

### 发现 1：结构恒等性经环外验证（我的核心 claim 存活且升级）
"r5e 的 L4 机制覆盖 ≈ bare"（净增量=0，结构恒等）此前是同族-only。
现在两个独立异族**都**显示 甲≈乙 在全部 8 概念上：C2/C5 双 MISS（两臂）、C7 双 HIT（两臂）、
C4/C6 双 PARTIAL（两臂）。**r5e 没有补上 bare 缺的机制**——"translator 非 amplifier"判决
从 conf=中 升到 conf=高（3 个独立判读源同向）。

### 发现 2：同族判官在细粒度机制层系统性偏松（测量仪器偏差，新证据）
- C2（η_gather 带宽折损）：同族判两臂都 HIT，两异族都判两臂 MISS。
- C5（向量核利用率 roofline 恒等式）：同族判两臂都 HIT，两异族判两臂 MISS/PART。
同族判官把"提到了相关指标名称"当成了"实质表达了机制"——正是 visibility bias
（奖励可见术语而非真实推理）。**v5 的绝对 L4 命中率被高估**；真实机制覆盖更低。
- 反向：C4/C6 同族判 MISS，异族判 PARTIAL——同族在"部分表达"上略偏严。
净效应：同族判官对细粒度机制层**偏松**，这会同时抬高 bare 和 r5e 的绝对分，
但因为是两臂对称抬高，**臂间相对结论（r5e≈bare）不受影响**——只是绝对深度被高估。

## 对 R5e 判决的意义
- 降级判决（terminology aligner，非 depth amplifier）**环外验证成立**，conf 中→高。
- 附带：测量仪器（同族判官）在机制层偏松，绝对覆盖数偏乐观——这是 judge-calibration
  的一个新证据点（C13 跨层归因 + 本条"术语名称≠机制实质"偏松），供 D 人判时参考。

## 局限
- 只跑了 r1（r2 未跑异族）；r1 的结构恒等已足够支撑 claim，r2 作复现可选。
- 模型精确版本未钉死（ChatGPT 未露 GPT-x 标签，Gemini 未露版本号）——家族级足以破自指环，
  版本级会影响绝对精度。
- 8 概念是 L4 层（最深 8/44 节点）；L1-L3 未做异族盲检。
