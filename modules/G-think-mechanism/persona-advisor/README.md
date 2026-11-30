# persona-advisor（军师）持续运行系统

# origin: ai
> 2026-11-29 建立。回答 D 的问题："他会一直当你的监督者和军师吗，我希望看看一个这样的系统稳定持续运行。"
> **崩了先读 OPERATIONS.md**（设计机制/代码接口/调用关系/修复手册，D 指令落盘）。

## 架构

```
charter.md          人格材料包（目标+立场+已做决策+监督判据+输出契约）
advisor_wake.py     唤醒脚本：指纹门控 → 组装输入 → 本地 API(8787) → 判断落盘
runs/advisor-*.md   每轮判断（带 board_fp 指纹，可审计）
state.json          上轮指纹（门控用）
```

调度：Hermes cronjob `persona-advisor-wake`（job_id 2709168d00c0，every 30m，no_agent watchdog 模式）。
入口：`~/.hermes/scripts/persona-advisor-wake.sh` → advisor_wake.py。

## 关键设计决策

1. **心跳唤醒 + 事件驱动发言**：cron 每 30min 触发，但盘面指纹（ACTIVE.md sha + 两仓 HEAD）没变就静默退出，零 API 调用。继承 D R10 判据（调度是心跳，发言是事件驱动）。
2. **输入 = 盘面事实，不是执行者自述**：ACTIVE.md + 24h commit + 上轮自己的判断。军师的独立性来自"看盘面不看汇报"（reviewing-friend 实验验证的独立性来源）。
3. **no_agent 模式**：军师只看到章程+盘面，不被 Lead 的完整上下文污染（人格纯净性）；且零 token 开销（本地 27B API，不走主模型）。
4. **持续性 = 调度 + 落盘 + 跨轮对账**：人格本身无状态（每次冷启动），"一直当军师"来自 runs/ 落盘 + 每轮注入上轮判断（连续性）+ 指纹门控（不空转）。

## 失败模式与已知坑（2026-11-29 实证）

- **launchd 在本机被 TCC 全断**：launchd 进程树访问 ~/Desktop 一律 `Operation not permitted`（python 和 bash 都被拦）。**连带发现：d-observer 的 launchd 作业同样在死**（launchd.err.log 全是同样的错），它最后的 journal 是 11:37 的机械测试，之后 7.5h 无产出——上一个"持续监督者"其实已经停了，无人发现。修复需 GUI 授权（系统设置→隐私与安全→完全磁盘访问/文件文件夹，给 /bin/bash 或终端授权 Desktop），待 D 有空时处理。
- **crontab 写入挂起**：macOS 上 `crontab -` 写入 TCC 卡死（读正常），不用 cron。
- **API 失败留痕**：8787 挂了 3 次重试后写 `advisor-*.FAIL.md`，下轮指纹不变不会重试堆积。

## 军师第一轮的判断（runs/advisor-20261129-185801.md）

盘面判断：在推进目标。最大风险：questioning-bench A 臂"情境攻击面过显"缺陷未修就基于其数据优化 → 墓碑失败模式。给 D 的问题：认知保真核心量化指标如何定义（暂行答案：OOD 探针按 D 成文准则打分为主轴）。

## 与 D-Observer 的关系

D-Observer 观察"D 在做什么"（D 的信号源）；persona-advisor 监督"执行者在做什么"（zero 的军师）。两者互补不重叠。
