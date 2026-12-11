"""s1/config.py — 基础设施唯一配置源 (D 2026-12-11: 基础设施唯一固定/模块化/解耦/可迁移).

所有外部依赖(路径/端点)集中在此, 支持 env 覆盖 → 可迁移(换机器/换端点只改一处或设 env)。
核心循环(s5_state_machine/s5_pipeline/synthesis) 不直接写死任何路径或端点, 一律从本模块取。

唯一原则: 同一配置项只允许在本模块定义一次; 其他文件 import 本模块, 不得各自再写。
"""
from __future__ import annotations
import os
from pathlib import Path

# 仓库根: s1/ → oood-probe/ → stage-ablation/ → experiments/ → pfb/ (4 级 parents)
REPO_ROOT = Path(os.environ.get("PFB_REPO_ROOT", Path(__file__).resolve().parents[4]))
# workspace 根: pfb/ 再上一级 (5 级 parents) —— 本地 KB 在 workspace 根, 不在 pfb 仓内
WORKSPACE_ROOT = Path(os.environ.get("PFB_WORKSPACE_ROOT", Path(__file__).resolve().parents[5]))

# 本地知识库(确定性弹药)
KB_HARDWARE_DIR = Path(os.environ.get("PFB_KB_HARDWARE", WORKSPACE_ROOT / "knowledgebase" / "hardware"))
KB_CARD_FILES = ("datacenter-cards.json", "consumer-cards.json")

# LLM 端点(与共享 ablation_harness.py 同源, 此处 env 可覆盖)
LLM_URL = os.environ.get("PFB_LLM_URL", "http://127.0.0.1:8787/v1/chat/completions")
LLM_MODEL = os.environ.get("PFB_LLM_MODEL", "qwen3.8-27b")

# ego-browser(外部 LLM 通道)
EGO_BROWSER_BIN = os.environ.get("EGO_BROWSER_BIN", "/Users/a1-6/.local/bin/ego-browser")


def kb_card_paths() -> list[Path]:
    """本地 KB 卡片文件绝对路径列表(供 ammo_provider 读)。"""
    return [KB_HARDWARE_DIR / fn for fn in KB_CARD_FILES]
