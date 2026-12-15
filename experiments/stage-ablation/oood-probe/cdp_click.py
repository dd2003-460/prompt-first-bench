import asyncio, json, urllib.request, websockets

def http_json(path, method="GET"):
    req = urllib.request.Request(f"http://127.0.0.1:9222{path}", method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())

targets = [t for t in http_json("/json/list") if t.get("type")=="page" and "arena.ai" in (t.get("url") or "")]
ws_url = targets[0]["webSocketDebuggerUrl"]

async def main():
    async with websockets.connect(ws_url, max_size=None) as ws:
        mid = 0
        async def send(method, params=None):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == mid:
                    return m.get("result", {})
        # hook window.open FIRST (persist across the click)
        await send("Runtime.evaluate", {"expression": "window.__cap=[]; const _o=window.open; window.open=function(u){window.__cap.push(u);return null;}; 'hooked'", "returnByValue": True})
        r = await send("Runtime.evaluate", {"expression": """(() => {
            const d = [...document.querySelectorAll('[role=dialog],[class*=modal]')].pop();
            const b = d ? [...d.querySelectorAll('button,a')].find(x => /Continue with Google/i.test((x.innerText||''))) : null;
            if (!b) return 'NOBTN';
            const r = b.getBoundingClientRect();
            return JSON.stringify({x: r.x + r.width/2, y: r.y + r.height/2});
        })()""", "returnByValue": True})
        pos = json.loads(r["result"]["value"])
        for et, extra in [("mouseMoved",{}),("mousePressed",{"button":"left","clickCount":1}),("mouseReleased",{"button":"left","clickCount":1})]:
            await send("Input.dispatchMouseEvent", {"type": et, "x": pos["x"], "y": pos["y"], "button":"left", "clickCount":1, **extra})
        await asyncio.sleep(6)
        r = await send("Runtime.evaluate", {"expression": "JSON.stringify(window.__cap)", "returnByValue": True})
        print("CAPTURED:", r["result"]["value"])

asyncio.run(main())
