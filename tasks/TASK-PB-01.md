# origin: ai · TASK-PB-01 条件信号提取（personal-decision-battery）
# 载体：sub-27b（本地文件，无网络）｜依赖：无｜产出：conditions.json
# 任务卡是唯一指令来源，不要读其他规划文件。

【执行前必读】
1. 本任务走轻量 1-loop：先扫语料目录结构（1 轮 ls），再逐域提取
2. 产出落盘 pfb/bench/personal/conditions.json
3. 完成后 git add + commit（pfb 仓，路径 pfb/bench/personal/conditions.json）
4. 截断风险对策：每完成 2 个域就增量写一次 JSON 并 commit，不要攒到最后一次写

## 任务

从 D 的语料中提取 8 个消费/决策域的「现状 + 偏好」信号，落成机器可读 JSON。
8 域：longevity(永生计划) / lipstick(口红) / car(汽车) / house(房子) / outfit(穿搭) / sneaker(运动鞋) / laptop(笔记本) / phone(手机)

## 语料位置（只读，勿改）

1. /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/research/corpus/ai-chat/corpus_input.txt
2. /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/objfunc/d-messages.json（800KB，用 grep+python 切片，勿整读）
3. /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/objfunc/d-messages-filtered.json
4. /Users/a1-6/Desktop/workspace/个人/identity/（4 个 md）
5. /Users/a1-6/Desktop/workspace/projects/AI-计算科学/D1-persona-align/memory/d-prefs-canonical-v1.md

## 提取规则（关键）

- 每域提取：explicit_prefs（显式偏好，带语料出处片段）/ current_state（现状陈述，如设备/城市/收入线索）/ scenarios（相关决策场景，如租房讨论）/ signal_strength（strong/weak/empty，按真信号条数：≥3 strong，1-2 weak，0 empty）
- **噪声判别（最重要）**：子串命中≠信号。技术文本里的"车/手机/预算/游戏/房"（如"火车""手机模型""内存""房价数据"）= 噪声，不算。只收**消费决策/个人生活语境**的句子。每条信号必须附 20-40 字原文片段作为证据。
- 缺口域（预计 lipstick/car/house/outfit/sneaker/phone 多数）：signal_strength=empty，prefs=[]，**禁止编造**，但在 note 字段写"语料无该域消费信号"。
- 永生域注意：语料里 392 次"永生"多为哲学/方向性叙事（"方向中断"），这类归 current_state 的价值观层，不是具体技术偏好；如有具体路径偏好（冷冻/数字永生/延寿）才进 explicit_prefs。
- 城市/收入/预算：如语料有明确地理或收入线索，单独放 _global 字段（8 域共用条件）。

## 产出 schema

```json
{
  "_meta": {"extracted_at": "...", "corpus_files": [...], "noise_rule": "消费决策语境才算信号"},
  "_global": {"city": null|..., "income": null|..., "budget_signals": [...]},
  "longevity": {"explicit_prefs": [{"pref": "...", "evidence": "...", "source": "文件"}], "current_state": [...], "scenarios": [...], "signal_strength": "strong|weak|empty", "note": "..."},
  ...（8 域同构）
}
```

## 验收（自验后 commit）

1. json.load 通过；8 域 key 齐全 + _global + _meta
2. 每条 pref/current_state 条目带 evidence 片段（empty 域除外）
3. 无编造：empty 域的 prefs 必须为空数组
4. commit message: "personal-battery: PB-01 conditions.json (8-domain signal extraction)"
