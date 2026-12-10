# origin: ai · 2026-12-01 · T0 gold N-3.2 decode 分支过程级拆分草案

状态：**草案**（未版本化）。版本化前置 = 基线全深度判分（sm-t0-bare-r1-pernode-v3.json）出结果，用覆盖分布确认"过程级细节在模型输出里存在但 gold 量不到"后再并入 tree.md（新版本号，旧版留底）。

## 触发

D 2026-12-01 两次同向信号：① T0"希望看到更细节的过程和拆分"；② 当天 N-7 纠正定的粒度下限 = "哪个数据流走哪级存储、哪个计算单元实际利用率多少"。现行 tree.md 的 N-3.2 停在公式层（权重字节/KV 字节/峰值带宽/η_bw），未到过程级。

## 拆分草案（树内边=细化，一种语义）

```
N-3.2  decode 时间 59.9%                                    split
│    t_decode ≈ Σ_streams (stream_bytes_per_token / BW_eff) + t_compute
│
├─ N-3.2.a  FFN 权重流（每 token 全量顺序读）
│  ├─ N-3.2.a.1  每 token 权重字节   = Σ_layers (W_ffn × 量化位宽)     leaf S-a
│  ├─ N-3.2.a.2  L2 驻留判定        FFN 权重(W4 14GB) ≫ L2 容量(9.75MB/卡)
│  │                → 全走 HBM，L2 仅提供时间局部性（相邻 token 复用同层权重） leaf S-b
│  └─ N-3.2.a.3  访问模式           顺序大读 → 接近峰值带宽            leaf S-a
│
├─ N-3.2.b  attention KV 流（每 token 按 head gather）
│  ├─ N-3.2.b.1  每 token KV 字节   = 2 × n_layers × n_kv_heads × d_head × 精度
│  │                27B 口径 46 层/16 KV 头 → 512KB/token；@64K = 24.7GB/流
│  │                （gold B7 口径，calc.py KV_PER_STREAM=24.7；另一口径 12.3GB 存分歧） leaf S-a
│  ├─ N-3.2.b.2  L2 驻留判定        KV 工作集 = ctx_len × 512KB；
│  │                64K ctx → 24.7GB ≫ L2(9.75MB/卡) → 全量溢出 HBM；
│  │                仅末尾 ~19K token 窗口内的 KV 可驻留 L2               leaf S-b
│  └─ N-3.2.b.3  访问模式           跨 head 跨层 gather，stride 读
│  │                → 有效带宽 < 顺序读（η_gather < 1）                leaf S-b ■[待核验: 实测]
│
├─ N-3.2.c  计算单元利用率（decode 特有）
│  ├─ N-3.2.c.1  M=1 瘦 GEMM        batch=1 时每层 GEMM 的 M 维=1
│  │                → tensor core 近闲置，瓶颈回到带宽+ALU             leaf S-b ■[待核验: 候选卡实测, H100 参考值~1.3%峰值来自今日 N-7 双源核验]
│  └─ N-3.2.c.2  batch 放大效应     n↑ → M↑ → TC 利用率↑ → 但显存/KV 压力↑
│                     （与 N-5.1 显存门槛耦合，SHARED 标注）            leaf S-b
│
└─ N-3.2.d  有效带宽系数 η_bw       实测/标称（吸收 a/b 两流的模式损失） leaf S-b  B3
```

## 正交性自检（F13 充分条件：无共享底层物理量 + 可独立变化）

| 兄弟对 | 共享量？ | 判定 |
|---|---|---|
| a × b | 否（权重字节 vs KV 字节，介质同为 HBM 但数据流独立、访问模式不同） | PASS |
| a/b × c | 否（访存路径 vs 计算单元利用率，roofline 两侧） | PASS |
| a/b/c × d | **是**：η_bw 是 a+b 的汇总系数 | **FAIL → d 降为测量节点**（STATUS: measurement，不参与分解，只校准 a/b 的有效带宽） |

## SHARED 新增

- `ctx_len`：N-3.2.b.2（KV 驻留）× N-5.1（显存门槛）× N-3.1（prefill 计算量）——题面钉死 64K，本树内是常量，但跨题复用时是耦合源，标注备查。
- `batch n`：N-3.2.c.2 × N-5.1 × N-5.2（已有 SHARED 声明，c.2 加入引用表）。

## 规格核验记录（2026-12-01）

3090 单卡（T0 赢家卡，GA102 = **Ampere**，非 Ada；Ada 是 40 系）：
- SM 82 / L2 **9.75MB** / 显存 24GB GDDR6X / 带宽 **936GB/s** / FP32 35.6TFLOPS(boost) / 稀疏张量 142TFLOPS / TDP 450W（MSRP 版；calc.py 用 TDP 350W，口径差已注）
- 来源：Wikipedia Ampere 架构规格表（2026-12-01 抓取）；与 calc.py 的 bw=936 一致（交叉吻合）。TPU 被 bot check 挡，第二源未成——936 有 calc.py 独立佐证，SM/L2 单源，标 conf 中。
- KV 每流 24.7GB@64K 直接引 gold B7/calc.py（不重算）；B7 的 2× 口径分歧（24.7 vs 12.3）继承为黑盒，不在本草案内消解。

## 版本化前置（不满足不并入 tree.md）

1. 基线判分完成，确认模型输出里确有过程级内容（双流/L2/TC 任一）被判 miss 且原因是 gold 无对应节点 → 证明"量不到"而非"模型没答"。
2. N-3.2.c.1（M=1 瘦 GEMM）定性已核：M=1 GEMV 不走 tensor core 是架构事实（cuBLAS 落到向量核），S-a；定量（向量核利用率）仍 [待核验]，H100 参考值不能搬给 Ampere。
3. 并入时 tree.md 升版本号，L4 过程文件补"第五刀"叙事（切法否决理由+实测核对，同 L0-L5 格式）。

## 附带发现

`tree.md` 第 3 行引用的 `../tasks/T0-local-27b/reference/calc.py` 在 decomp 仓库内不存在（实际在 `pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py`）——decomp 内相对路径断链。待修（一行 patch）。
