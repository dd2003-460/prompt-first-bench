"""qwen4 异族反方审查 (2026-12-15): 把交叉验证结论包喂给 8000 的 Qwen4-35B-A3B,
让它对 4 条质疑逐条表态。注意: qwen4 作判官不可靠 (0.3846, 8/56 JUDGE_ERROR),
但作开放式审查者是不同用法 —— 这里只取其立场与理由, 不取其二值判定。
用法: python3 review_qwen4.py <packet.md> <out.txt>
"""
import json, sys, urllib.request

URL = "http://127.0.0.1:8000/v1/chat/completions"
MODEL = "Qwen4-35B-A3B-oQ4e-mtp"

SYS = """你是一个严格的学术审稿人（反方角色）。你会收到一份实验结论包，其中包含一个声称的结果和若干反方质疑。
你的任务：对每条质疑逐条给出明确立场（确认/否定/不确定）+ 理由，不要和稀泥。
你可以质疑方法、指出漏洞、但也承认做得对的地方。用中文回答，条理清晰。"""

def main():
    packet = open(sys.argv[1]).read()
    user = f"""以下是实验结论包（含最新 holdout 实测更新）：

{packet}

请对「请从反方审查」一节的 4 条质疑逐条表态（确认/否定/不确定 + 理由），
并结合结论包末尾的 Q7 holdout 更新和对照实验更新，评估整体声明的可信度。"""
    req = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": SYS},
                     {"role": "user", "content": user}],
        "temperature": 0.3,
        "max_tokens": 6000,
    }).encode()
    r = urllib.request.Request(URL, data=req, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=900) as resp:
        d = json.load(resp)
    txt = d["choices"][0]["message"]["content"]
    open(sys.argv[2], "w").write(txt)
    print(f"[qwen4-review] {len(txt)} chars -> {sys.argv[2]}")

if __name__ == "__main__":
    main()
