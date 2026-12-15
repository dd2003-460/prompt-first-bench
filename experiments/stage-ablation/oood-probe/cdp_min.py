#!/usr/bin/env python3
"""Minimal CDP driver for ego-lite (port 9222). Usage:
  python3 cdp_min.py nav <url>            -> open url in new tab, wait ready, print title
  python3 cdp_min.py eval <js> [target]   -> evaluate js in newest matching tab (substring of url/title)
  python3 cdp_min.py tabs                 -> list tabs
  python3 cdp_min.py snap <target>        -> print body innerText (truncated)
"""
import asyncio, json, sys, urllib.request

PORT = 9222

def http_json(path, method="GET"):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

def tabs():
    return [t for t in http_json("/json/list") if t.get("type") == "page"]

def find_tab(substr):
    for t in tabs():
        if substr in (t.get("url") or "") + (t.get("title") or ""):
            return t
    return None

class CDP:
    def __init__(self, ws_url):
        self.ws_url = ws_url
        self._id = 0
    async def send(self, method, params=None, timeout=30):
        import websockets
        self._id += 1
        mid = self._id
        async with websockets.connect(self.ws_url, max_size=None) as ws:
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(f"{method}: {msg['error']}")
                    return msg.get("result", {})
    async def eval(self, expr, timeout=30):
        r = await self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True}, timeout=timeout)
        res = r.get("result", {})
        if "value" in res:
            return res["value"]
        return res

async def new_tab(url):
    # modern chrome uses PUT
    try:
        return http_json(f"/json/new?{urllib.parse.quote(url, safe='')}", method="PUT")
    except Exception:
        return http_json(f"/json/new?{urllib.parse.quote(url, safe='')}", method="POST")

async def main():
    cmd = sys.argv[1]
    if cmd == "tabs":
        for t in tabs():
            print(f"{t.get('id')} | {(t.get('title') or '')[:50]} | {(t.get('url') or '')[:80]}")
        return
    if cmd == "nav":
        url = sys.argv[2]
        t = await new_tab(url)
        print(f"opened {t.get('id')}")
        cdp = CDP(t["webSocketDebuggerUrl"])
        for _ in range(40):
            await asyncio.sleep(1.5)
            try:
                st = await cdp.eval("document.readyState + '|' + document.title")
            except Exception as e:
                continue
            if st.startswith("complete|"):
                print(f"READY {st}")
                return
        print(f"TIMEOUT last={st}")
        return
    if cmd == "eval":
        expr = sys.argv[2]
        substr = sys.argv[3] if len(sys.argv) > 3 else ""
        t = find_tab(substr)
        if not t:
            print("NO TAB MATCH"); return
        cdp = CDP(t["webSocketDebuggerUrl"])
        v = await cdp.eval(expr, timeout=60)
        print(json.dumps(v, ensure_ascii=False)[:8000] if not isinstance(v, str) else v[:8000])
        return
    if cmd == "snap":
        substr = sys.argv[2]
        t = find_tab(substr)
        if not t:
            print("NO TAB MATCH"); return
        cdp = CDP(t["webSocketDebuggerUrl"])
        v = await cdp.eval("document.body ? document.body.innerText.slice(0,6000) : '(no body)'", timeout=60)
        print(v)
        return

import urllib.parse
asyncio.run(main())
