"""s1/pollution_scan.py — 通用 prompt 层域污染扫描器.

# origin: ai · 2026-12-12 · D 指出 p1h_index.md 不 general（~40% T0 域词汇焊进通用层）
# 根因：错误驱动迭代——mech6 每条门禁对应 T0 一次真实错误，修时直接用域词汇追加进
# 通用模板，无"通用层准入检查"机制。本脚本 = 机械拦截（不依赖 LLM 在场审查）。

用法:
  python3 pollution_scan.py            # report 模式：打印命中，exit 0（默认，r8 期间）
  python3 pollution_scan.py --strict   # strict 模式：allowlist 外命中 = exit 1（r9 分层后启用）

判定:
  - 扫 s1/prompts/ 下所有 .md/.tpl 文件 × domain-lexicon-t0.txt 强域词
  - allowlist 内的文件命中只报告不 fail（当前 = p1h_index.md，缺口 #5 未分层）
  - r9 分层做完：allowlist 清空 + 域内容迁入 domains/t0-gpu/ pack，本脚本翻 strict

注意（2026-12-12 核出）：smoke_test.py ② 断言 P1H_INDEX 必须含 mech6 四轴标记
（"轴1 访问模式"等）——回归测试本身把域词汇焊死在通用层。r9 分层时该断言须同步
改为"pack 文件含四轴"，否则分层做完 smoke 直接挂。
"""
import sys
import re
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
LEXICON = PROMPTS_DIR / "domain-lexicon-t0.txt"

# 已知污染文件（report-only，不 fail）。r9 分层后清空此列表。
ALLOWLIST = {
    "p1h_index.md",   # 缺口 #5：mech6 七门禁域词汇，待 r9 元门禁+域包分层
    "p1_decompose.md",  # 误报：T26 通用规则里"单卡80GB显存"仅作举例，非域门禁内容
}

# 域包文件（12-19 修）：命中域词是合法的（它们就是域内容本体），
# strict 模式下不算 offender。此前 overlay 文件既不在 allowlist 也不排除，
# strict 模式永远红灯——这是 strict 从没翻开的结构性原因之一。
OVERLAY_RE = re.compile(r"(?:_t0_|_t\d+_overlay|axes_t\d|domain-lexicon)")


def load_lexicon():
    words = []
    for line in LEXICON.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        words.append(line)
    return words


def scan():
    words = load_lexicon()
    hits = {}  # file -> {word: count}
    for f in sorted(list(PROMPTS_DIR.glob("*.md")) + list(PROMPTS_DIR.glob("*.tpl"))):
        text = f.read_text(encoding="utf-8")
        fh = {}
        for w in words:
            c = text.count(w)
            if c:
                fh[w] = c
        if fh:
            hits[f.name] = fh
    return hits


def main():
    strict = "--strict" in sys.argv
    hits = scan()
    if not hits:
        print("[pollution] 0 命中 — 通用层干净")
        return 0
    offenders = []
    for fname, fh in hits.items():
        total = sum(fh.values())
        is_allow = fname in ALLOWLIST
        is_overlay = bool(OVERLAY_RE.search(fname))
        tag = "allowlist" if is_allow else ("domain-pack" if is_overlay else "OFFEND")
        print(f"  [{tag}] {fname}: {total} 命中 — {fh}")
        if not is_allow and not is_overlay:
            offenders.append(fname)
    if strict and offenders:
        print(f"[pollution] STRICT FAIL: {offenders} 在 allowlist 外命中域词")
        return 1
    print(f"[pollution] {'strict 过' if strict else 'report 模式（不 fail）'} — allowlist 内 {len(hits)} 文件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
