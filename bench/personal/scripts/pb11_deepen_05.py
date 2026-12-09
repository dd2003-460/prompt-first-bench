#!/usr/bin/env python3
"""TASK-PB-11 personal-05 (穿搭) 深化入口 (可复跑): python3 pb11_deepen_05.py
读 v1 tree.json → 注入候选枚举(N-6, PB-9 候选表) + 4 条效用/耐用测量过程链 → 断言既有节点零改动 → 写 v2 tree.json + tree.md 镜像 + selftest 前后对比。
引擎: pb11_engine.py · 数据: pb11_data_05.py (已 v2 时幂等拒绝重注入)
注: 基线负对照 wrong_op_N3 failed=False 为 v1 既有特性 (前后一致, 非本次引入), 对比记录落盘 pb11-selftest-compare.json"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pb11_engine import main  # noqa: E402

if __name__ == "__main__":
    main("personal-05", "pb11_data_05")
