# T0 翻译探针 · Qwen4 vs 27b 分析（2026-12-09）

> origin: ai
> 配套 receipt: translation-probe-20261209-qwen4.json（机械 judge 原始输出）
> 复算脚本: translation-probe-20261209-qwen4-recalc.py

## 一、机械 judge 结果
| 模型 | 状态 | 排序 | spearman | top1 | rel_err |
|------|------|------|----------|------|---------|
| 27b | OK | [5090,4090,3090,V100]=GT | 1.0 | ✅ | ~0.72 |
| Qwen4 | NUMERIC_FAIL | —（符号名违规 pre_flops） | — | — | — |

## 二、Qwen4 NUMERIC_FAIL 根因
- prompt 第 32 行锁定符号名 `prefill_flops`，第 53 行明令"符号必须用原有名字，禁止自造同义词"
- Qwen4 写成 `pre_flops`（缩写同义词）→ sympy 无法代入 → 4 张卡全 FAIL → NUMERIC_FAIL
- **这是机械判定的正确行为**（模型违反符号名规则），不是 judge bug

## 三、修正符号名后的真实能力（复算）
把 `pre_flops` 映射回 `prefill_flops` 后，用 judge 同款 gold 常量表复算：

| gpu | Qwen4 | GT | rel_err |
|-----|-------|-----|---------|
| 3090 | 0.7591 | 1.4060 | 0.460 |
| 4090 | 0.5446 | 1.2071 | 0.549 |
| 5090 | 0.4539 | 0.9099 | 0.501 |
| V100 | 0.6814 | 1.4390 | 0.526 |

- Qwen4 排序: ['5090', '4090', 'V100', '3090']
- GT 排序: ['5090', '4090', '3090', 'V100']
- top1 匹配（5090），但 V100/3090 顺序反了 → **spearman=0.800**

## 四、公式结构差异（Qwen4 vs gold calc.py）
1. **漏 KV cache decode 时间（主偏差源）**
   - gold: `t_decode = out_tok*(w_gb+n*kv_gb)/(n_cards*bw*eta_bw*tp_eff)`
   - Qwen4: `out_tok*w_gb/(eta_bw*bw*n_cards*tp_eff)` ← 只有 w_gb，**没有 kv_gb**
   - 量化（t_task 对比）：
   - 3090: gold=64.75s, Qwen4=38.07s（低估 41%）
   - 4090: gold=48.15s, Qwen4=23.38s（低估 51%）
   - 5090: gold=29.61s, Qwen4=15.68s（低估 47%）
   - V100: gold=56.50s, Qwen4=28.76s（低估 49%）
2. **host_price 残值口径**：Qwen4 用 `host*(1-resid)`，gold 用 host 全额
3. **故障成本含 host**：Qwen4 `p_fail*(price*n+host)`，gold `p_fail*(price*n)`
4. **符号名违规**：`pre_flops` ≠ `prefill_flops`

## 五、27b 对照
- 符号名全对（prefill_flops 正确）→ 机械判据 OK
- 公式也有偏差（decode 项漏 tp_eff），rel_err~0.72，但**排序完美**（spearman=1.0）

## 六、结论
- **严格合规翻译能力：27b > Qwen4**
  - 27b：符号名全对 + 排序完美（spearman=1.0）
  - Qwen4：符号名违规（pre_flops）+ 公式漏 KV cache decode（~50% 偏差，排序 1 处错位）
- Qwen4 的 NUMERIC_FAIL 是机械判定的正确行为，不是 judge bug
- 即使宽容符号名，Qwen4 的目标函数建模仍有实质缺陷（漏 KV cache decode 是物理含义错误，不只是数值偏差）

## 七、可复现
```bash
cd pfb/bench/defgate
python3 translation-probe-20261209-qwen4-recalc.py
```
