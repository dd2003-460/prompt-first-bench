# APPROVALS — 审批队列

| 日期 | 事项 | 来源 | 依据 | 分支 |
|---|---|---|---|---|
| 2026-11-01 | o3-claim-list.md §4.3 措辞修改（κ 预注册下限 → 具体公式数字 κ_fleiss<0.6 β沿用 γ降SIGNAL） | KAPPA-U1K1-DISPOSITION 执行 D4 | D P1 双判者对照播报确认处置通道 | ralph/kappa-u1k1-execution |

## [2026-11-26 19:30] T5-r: CLAUDE.md 调度器节合入 main（保护文件）
- 内容：从 thinkmech-review 分支移植 CLAUDE.md「触发词：先压后展」调度器节（已验证版本，pfb-thinkmech worktree 现存）
- 原因：D 2026-11-26 质疑 learn-to-think 未完全应用；核验发现 T5 半应用（ROUTING.md 已落 main d6d1b09bc，调度器节仅存 thinkmech-review 分支）
- 回滚点：pfb main 当前 HEAD（d6d1b09bc 之后）
- 状态：待 D 批准

## [2026-11-26 19:35] T6-L: stage-gate 仓新增 mechanisms 模块（框架源码改动）
- 内容：新增 stage_gate/mechanisms/{registry.json,check.py} + gate 推进前活性检查 + project-tidy 巡检接线
- 性质：新增模块（不改现有 hook 行为），回滚点=改动前 stage-gate HEAD
- 状态：按 T1/T4 先例执行（新增模块可逆，git revert 可回滚），改完告知 D

## [2026-11-24] #53 paper.md 投 arXiv（红线：对外发布 + D 账号）
- 内容：#53 paper 已可投稿（8 节 3111 词，数字独立复算全过，3 防御加固）
- 来源：#53 cross-gradient 收口
- 红线：对外发布 + 用 D 的 arXiv 账号，需 D 明确"投"才执行
- 状态：待 D 批准（merge 2026-11-28 采 main 侧时丢失，2026-11-29 从 thinkmech 侧 69738a3ea 恢复）

## [2026-11-29] C5 git 卫生 5 个意图不明仓（cleanup-c5-git-hygiene-20261128.md flag 明细）
- ① 根仓 346 D：projects/理论物理/时钟与引力波响应/GW_ORF_研究项目/ 整树删除未 staged，疑归档搬迁漏 commit（与「_旧_归档」仓并存）
  - **核验 DONE 11-29（blob 级）：346/346 内容全在独立仓「时钟与引力波响应」的 git 历史里（新仓 848 blob 全量比对命中 346），旧归档仓 0 命中 = 搬迁到新仓而非旧归档仓。数据零丢失，性质=归档搬迁完成待 commit 删除。D 确认后 `git rm --cached` 整树 + commit 即销账。**
- ② d1-gpt-researcher 120 M：vendor 第三方库代码 198+/54-，疑 pip 升级产物（若是→还原或单独 commit）
  - **核验 DONE 11-29：198 行 added 全是 `from __future__ import annotations`，54 行 removed 全是 match/case（Py3.10+ 语法）= 版本兼容性升级特征（新 vendor 版本 backport future import + 替换 match/case）。非人为逻辑改动。处置二选一：`git checkout -- .` 还原 / 单独 commit 锁定新版，待 D 定。**
- ③ 时钟与引力波响应 DU：arxiv-submission/README.md unmerged 冲突态，需人工解（HEAD 侧 ff2419e arXiv pack 提交）
  - **核验+解决 DONE 11-29：unmerged stages 仅 base(成璐) vs theirs(D)，唯一差异=11-15 全局改名；已采 D 版 commit 92c8ebb。销账。**
- ④ 旧归档仓 325 D：删除量大无对应新增，需 D 确认是否有意
  - **核验 DONE 11-29：325 D 全在该仓自己 git HEAD 里（工作树删除未 commit，`git checkout` 可恢复，数据零丢失）；与根仓 346 D 零交集（不同批次文件）。文件为 Iteration 过程稿（01-clarification/Iteration6-7 类），仓名「_旧_归档_20260818」。待 D 确认：删=commit / 不删=restore。**
- ⑤ bh-mass-spectrum 2 代码文件：empirical_catalog.py + test，diff 数行，与 3930fe4 功能相关未随 commit
  - **核验 DONE 11-29：diff 全是注释/docstring 同步「IMF 约定 factor 1.4 未决→方案 A 已定案 2026-10-17」（+11/-10，无逻辑行改动；test 1 行断言同步）。与 3930fe4 同批工作漏提交。处置：随下次该仓 commit 带上即可，无风险。**
- 状态：待 D 逐项拍板（均未 commit，现状冻结无数据丢失）
