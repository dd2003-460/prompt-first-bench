#!/usr/bin/env python3
"""TASK-PB-11 personal-03 (汽车) 深化入口 (可复跑): python3 pb11_deepen_03.py
读 v1 tree.json → 注入候选枚举(N-6, PB-9 候选表) + 5 条测量过程链 → 断言既有节点零改动 → 写 v2 tree.json + tree.md 镜像 + selftest 前后对比。
引擎: pb11_engine.py · 数据: pb11_data_03.py (已 v2 时幂等拒绝重注入)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pb11_engine import main  # noqa: E402

if __name__ == "__main__":
    main("personal-03", "pb11_data_03")
