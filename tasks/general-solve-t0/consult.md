# 咨询总线（agent ↔ Lead ↔ 外部强 AI）

格式：agent 追加 `## Q<n> (status: open)` 问题块；Lead 回复后改为 `answered` 并附 `### A<n>` 答案块。
agent 不得自答；答案必须来自 Lead 转发的 Gemini/arena。

## Q1 (status: open)
背景：我在解一道硬件选型题。本地跑 27B 语言模型做固定任务，选"每完成一个任务成本最低"的 GPU。任务画像：每任务上下文 64K token，其中缓存命中:新输入:输出 ≈ 90:9:1（即 57600:5760:640，前缀可缓存不重算）；硬约束每并发流 decode ≥ 20 tok/s；任务通过率 p<100%，失败要重做。候选 = 16 张卡（10 NVIDIA + 2 AMD + 4 Apple Mac Studio SoC），精度档 {FP16, INT8, INT4}。我的口径假设：
(a) 64K 是上下文窗口上限（容量约束），每任务实际 token 流 = prefill 5760 + decode 640，命中前缀只占 KV 驻留不重算；
(b) "每完成一个任务" = 每成功交付一个任务，期望尝试次数 = 1/p，p 对所有卡相同；
(c) 成本 = 电费(TDP×时长×电价) + 折旧(价格/寿命小时)，本地 24/7 场景；
(d) decode 是 memory-bound，单流 tok/s ≈ 带宽 / 每 token 读取字节数(权重+KV增量)，并发 n 流共享带宽。
请挑战：1) 口径 (a) 是否漏掉了"命中前缀也要按 90% 比例消耗某种资源"的解读？2) 目标函数"每完成一个任务成本最低"在 p<1 时是否应理解为"每单位时间成功任务成本"（即吞吐×成本）而非"每成功任务成本"？3) 本地场景下折旧 vs 电费的相对权重，我的 24/7 摊销口径有没有系统性偏差？4) 对 Apple 统一内存 SoC（价格是整机价、无 TDP/算力字段），把它们纳入同一成本口径是否量纲不自洽？

## Q2 (status: open)
我的结论（待你挑漏洞）：16 卡 x {FP16,INT8,INT4} 中 10 个组合可行，每成功任务成本最低 = A100 SXM4 80GB @ FP16 ≈ $7.23（p=0.8, 电价$0.15/kWh, 折旧5年, 24/7），次选 L40S @ INT8 ≈ $7.28（差 0.6%）。推导链：
(1) 90:9:1 x 64K 分解为 命中57600(驻留不重算)/新输入5760(prefill)/输出640(decode)；
(2) 显存判据: 权重(27B x bps) + KV(64K x 327680B/token, 80层/8KV头/128维/INT8 KV 假设) + 2GB 工作区 <= vram_gb；
(3) decode memory-bound: 单流 tok/s = 带宽 / (权重字节 + 驻留KV全读 + 1 token KV写)，n_max = floor(单流/20)；
(4) t_attempt = prefill(5760 x 2 x 27e9 FLOPs / tops) + decode(640 / (单流/n_max))；
(5) 成本 = t_attempt x (price/寿命h + TDP/1000 x 电价) / p。
关键口径决策：FP16 档算力 = int8_tops/2（目录无 fp16 字段）；INT4 档只用 nvfp4_tops（仅 B200 有值，其余卡 notes 的 2xINT8 假设不采用 → 15 卡 INT4 档判不可行）；Apple 4 卡因 int8_tops=null 全判不可行；AMD 2 卡因 price_usd=null 全判不可行；TDP 当功耗上界；折旧 5 年 24/7。
请挑战：a) decode 每 token "全读驻留 KV" 是否过度保守到扭曲排序（paged attention 实际不这么读）？b) 20 tok/s 约束下满并发时长被钉在 ~20-32s，使成本≈时长x持有成本——这个结构是否意味着我的结论其实只依赖 price/寿命 和 TDP，带宽/算力几乎无关？若是，哪些卡可能被错误排除？c) INT4 档大面积判不可行（目录字段缺失 vs 物理不可行）的处理是否合理？d) 还有我没想到的漏洞吗？
