#!/usr/bin/env python3
"""precommit.py — pfb 提交前检查（~20 行，只拦硬错误，不拦风格）。

规则:
  1. 本次 diff 改动的 .py 文件必须 py_compile 通过（语法错 = 拒提交）
  2. 本次 diff 改动的 tasks/**/*.md 必须过 claim-gate（数值断言无来源标签 = 拒提交，
     S50 rework 2026-12-14：来源分级曾是建议不是约束，未核验的数直接落盘过）
  3. 其余情况一律放行。引用扫描等"提醒类"检查不进 hook——hook 只做
     "失败即不可用"的最小集，避免检查工具自己成为故障源。
退出码: 0=放行, 1=拒绝。任何内部异常 → 放行 + stderr 警告（hook 坏了不能卡死工作流）。
用法: git pre-commit 直接调; 手动: python3 scripts/precommit.py
"""
import subprocess, sys, os

def main():
    # status --porcelain 覆盖 staged 的增/改/删；diff --cached 看不到已删除项
    out = subprocess.run(["git", "status", "--porcelain", "-z"],
                         capture_output=True).stdout.split(b"\0")
    pys, mds = set(), set()
    staged = []
    for item in out:
        if len(item) <= 3:
            continue
        p = item[3:].decode(errors="replace")
        if not os.path.exists(p):  # 被删的文件没有可检查内容，跳过
            continue
        staged.append(p)
        if p.endswith(".py"):
            pys.add(p)
        elif p.endswith(".md") and p.startswith("tasks/"):
            mds.add(p)
    pys = sorted(pys)
    for f in pys:
        r = subprocess.run([sys.executable, "-m", "py_compile", f], capture_output=True)
        if r.returncode != 0:
            print(f"[precommit] REJECT {f}: syntax error\n{r.stderr.decode()[:500]}")
            return 1
    if pys:
        print(f"[precommit] OK ({len(pys)} .py compiled)")
    # 4. 通用 prompt 层域污染扫描（2026-12-19 通电：此前 pollution_scan 只在
    #    report 模式跑，pre-commit 不拦——gate 设计存在但从未生效，域词一路焊进
    #    通用层）。staged 文件碰 s1/prompts/ 即跑 strict：allowlist/域包外命中 = 拒。
    prompt_files = [p for p in staged if "/s1/prompts/" in p and p.endswith((".md", ".tpl"))]
    if prompt_files:
        scan = "experiments/stage-ablation/oood-probe/s1/pollution_scan.py"
        if os.path.exists(scan):
            r = subprocess.run([sys.executable, scan, "--strict"], capture_output=True)
            if r.returncode != 0:
                print(f"[precommit] REJECT pollution-scan (strict):\n{r.stdout.decode()[:2000]}")
                print("[precommit] 修复：域词迁域包（*_t0_overlay.md / domain-lexicon），或误报走 ALLOWLIST 登记+注释")
                return 1
            print(f"[precommit] OK (pollution-scan strict, staged prompts: {len(prompt_files)})")
    mds = sorted(mds)
    if mds:
        r = subprocess.run([sys.executable, "scripts/claim-gate.py"] + mds,
                           capture_output=True)
        if r.returncode != 0:
            print(f"[precommit] REJECT claim-gate:\n{r.stdout.decode()[:2000]}")
            print("[precommit] 修复：数值断言补 [①/②/③] 来源标签，或行尾 <!-- gate:exempt: 理由 -->")
            print("[precommit] 紧急绕过（须 D 批准）：git commit --no-verify 并在 commit message 注明")
            return 1
        print(f"[precommit] OK (claim-gate: {len(mds)} tasks/*.md)")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"[precommit] WARN hook failed ({e}); allowing commit", file=sys.stderr)
        sys.exit(0)