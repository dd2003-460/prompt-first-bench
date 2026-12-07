# origin: ai
# lg-pilot-phase2 单元 · idea（补写 2026-12-08，抽自 research/lg-pilot-phase2-task.md + graph.py docstring 头部）

## 命题
探针（lg-pilot/）验证的是 LG **机制**（带环+续跑），本单元验证**真实工作负载**：
1-loop 02 信息调研的 local-first 部分画成带环图，跑一个真实 goal
（"调研本地 27B autoresearch 系统的预算控制机制"），机制装在真实负载上还成不成立。
（来源：research/lg-pilot-phase2-task.md 背景节、graph.py docstring）

## 可证伪预言
1. **真实负载跑通**：plan→search→verify→gate 带环图，search 做真 rg 本地检索（无网络）、
   verify 核真实笔记覆盖、gate 真判；A（正常）/B（SIGKILL 续跑）/C（gate FAIL 回环）全 PASS。
   反证：任一场景轨迹不符预期。
2. **interrupt 是人工接口**：external 缺口 → LangGraph interrupt() 停下等人，不硬闯。
   反证：external 缺口被静默吞掉或硬闯。
3. **环收敛**：reworks<2 硬止损下 gate FAIL 回 plan 后仍终止。
   反证：C 场景不收敛。

## 置信度
命题 conf 0.85（A/B/C 三场景 PASS 一手轨迹，见 result-run-output-phase2.txt；commit c17ef54a7）。
