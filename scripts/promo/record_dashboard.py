"""Screencast the live dashboard during the real call, with wall-clock timestamps.

    uv run python scripts/promo/record_dashboard.py 90            # record for 90 seconds
    uv run python scripts/promo/record_dashboard.py 10 --out X    # a short test

Same idea as Session 1's record.py: Chrome DevTools "screencast" (JPEG frames pushed by the
browser whenever the page changes). Each frame is stored with time.time() (wall-clock epoch
seconds). The dashboard's own events (transcript, tool calls, interruptions, latency) carry the
same kind of timestamp, and Twilio's recording has a start time, so all three line up on one
clock. At the end we also save /api/state (every event with its timestamp).

Extra: when the agent's `create_return` tool shows up we flip to the Database tab (Returns) so
the new row is on camera, then back to the Live tab. Those switches are saved in meta.json.

Output (default WORK/dash/):  frames/f00000.jpg ...  meta.json  state.json
"""
import argparse, asyncio, base64, json, shutil, subprocess, time
import httpx, websockets
from common import CHROME, WORK

DASH = "http://localhost:8091"
PORT, W, H = 9333, 1600, 1000


async def run(seconds: float, out, follow_return: bool, url: str):
    out.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out / "frames", ignore_errors=True); (out / "frames").mkdir()
    profile = WORK / "chrome-profile"
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                               f"--window-size={W},{H}", "--hide-scrollbars", "--no-first-run", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):                                   # wait for DevTools to answer
            try:
                pages = [t for t in httpx.get(f"http://localhost:{PORT}/json").json() if t["type"] == "page"]
                if pages: break
            except Exception:
                pass
            await asyncio.sleep(0.2)
        async with websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=None) as cdp:
            n, pending, frames = 0, {}, []

            async def reader():
                async for raw in cdp:
                    m = json.loads(raw)
                    if m.get("method") == "Page.screencastFrame":
                        p = m["params"]
                        frames.append((time.time(), p["data"]))
                        await cdp.send(json.dumps({"id": 900000 + len(frames), "method": "Page.screencastFrameAck",
                                                   "params": {"sessionId": p["sessionId"]}}))
                    elif m.get("id") in pending:
                        pending.pop(m["id"]).set_result(m.get("result"))
            reader_task = asyncio.create_task(reader())

            async def call(method, **params):
                nonlocal n
                n += 1
                fut = asyncio.get_running_loop().create_future(); pending[n] = fut
                await cdp.send(json.dumps({"id": n, "method": method, "params": params}))
                return await fut
            js = lambda code: call("Runtime.evaluate", expression=code, returnByValue=True)

            await call("Page.enable")
            await call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)
            await call("Page.navigate", url=url)
            await asyncio.sleep(2.5)
            t_start = time.time()
            await call("Page.startScreencast", format="jpeg", quality=90, everyNthFrame=2)

            events, seen_return = [], False
            async with httpx.AsyncClient(timeout=2) as http:
                while time.time() - t_start < seconds:
                    await asyncio.sleep(0.4)
                    if not follow_return or seen_return:
                        continue
                    try:                                       # did the agent just create a return?
                        live = (await http.get(f"{DASH}/api/state")).json()["live"]
                    except Exception:
                        continue
                    if any(t["name"] == "create_return" and t["ts"] >= t_start for c in live for t in c["tools"]):
                        seen_return = True
                        await asyncio.sleep(1.2)
                        await js("document.querySelector('.tab[data-tab=database]').click()")
                        await asyncio.sleep(0.6)
                        await js("document.querySelector('.subtab[data-db=returns]')?.click()")
                        events.append({"t": time.time(), "what": "database_returns"})
                        await asyncio.sleep(5.5)
                        await js("document.querySelector('.tab[data-tab=live]').click()")
                        events.append({"t": time.time(), "what": "live"})
            t_end = time.time()
            await call("Page.stopScreencast")
            reader_task.cancel()
            state = httpx.get(f"{DASH}/api/state", timeout=5).json()
    finally:
        chrome.terminate()

    for i, (_, data) in enumerate(frames):
        (out / "frames" / f"f{i:05d}.jpg").write_bytes(base64.b64decode(data))
    (out / "state.json").write_text(json.dumps(state))
    (out / "meta.json").write_text(json.dumps({"t_start": t_start, "t_end": t_end, "size": [W, H],
                                               "frames": [t for t, _ in frames], "events": events}))
    print(f"{len(frames)} frames over {t_end - t_start:.1f}s  (first at +{frames[0][0] - t_start:.2f}s)")
    print(f"recording started at epoch {t_start:.3f}  ({time.strftime('%H:%M:%S', time.localtime(t_start))} local)")
    print(f"saved to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("seconds", type=float, help="how long to record")
    ap.add_argument("--out", default=str(WORK / "dash"))
    ap.add_argument("--url", default=f"{DASH}/#tab=live")
    ap.add_argument("--no-follow-return", action="store_true", help="stay on the Live tab all the time")
    a = ap.parse_args()
    from pathlib import Path
    asyncio.run(run(a.seconds, Path(a.out), not a.no_follow_return, a.url))
