"""
Experiment 4: does the page paint, and in which order should we act?

    python test_bridge_render.py                       -> lists the tabs
    python test_bridge_render.py N METHOD ORDER [DELAY]

N       tab number from the list
METHOD  setfocus | attach | alt          (how Chrome is brought forward)
ORDER   tab_first    switch the tab, then bring Chrome forward
        focus_first  bring Chrome forward, then switch the tab
DELAY   seconds to wait first (click the same other app every time)

After acting it takes a screenshot of the page area and reports how much
the pixels vary. A blank page has almost no variation. Run from the project
root. Needs: pip install websockets
"""
import asyncio
import ctypes
import itertools
import json
import re
import sys
import time

import win32gui
from PIL import ImageGrab, ImageStat
from websockets.asyncio.server import serve

from test_bridge_focus import METHODS, find_chrome, foreground_title
from tools.chrome import _chrome_windows

HOST, PORT, WAIT_SECONDS = "127.0.0.1", 8765, 120
ALLOWED_ORIGIN = re.compile(r"chrome-extension://[a-p]{32}")
BLANK_BELOW = 4.0   # pixel standard deviation under this means "looks blank"
counter = itertools.count(1)

try:
    ctypes.windll.user32.SetProcessDPIAware()  # screenshot and window rect agree
except Exception:
    pass


async def ask(websocket, **request):
    request["id"] = f"req_{next(counter)}"
    await websocket.send(json.dumps(request))
    return json.loads(await asyncio.wait_for(websocket.recv(), timeout=10))


def page_variation(hwnd):
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    box = (left + 20, top + 130, right - 20, bottom - 20)  # below the toolbar
    image = ImageGrab.grab(bbox=box).convert("L").resize((64, 64))
    return ImageStat.Stat(image).stddev[0]


def report(label, hwnd):
    in_front = hwnd is not None and win32gui.GetForegroundWindow() == hwnd

    if hwnd is None:
        print(f"{label}: no Chrome window found")
        return

    if not in_front:
        print(f"{label}: Chrome NOT in front -> not measured "
              "(the screenshot would show some other window)")
        return

    spread = page_variation(hwnd)
    verdict = "BLANK" if spread < BLANK_BELOW else "painted"
    print(f"{label}: in front={in_front} | page variation={spread:.1f} -> {verdict}")


async def run(websocket, wanted, method, order, delay):
    listing = await ask(websocket, action="list_tabs")
    tabs = listing["tabs"]
    groups = {g["id"]: g for g in listing["groups"]}
    original = next((t for t in tabs if t["active"]), None)
    numbered = {n: t for n, t in enumerate(tabs, start=1)}

    for number, tab in numbered.items():
        group = groups.get(tab["groupId"])
        note = f" [{group['title']}]" if group else ""
        print(f"[{number}] {tab['title'][:55]}{note}")

    if wanted is None:
        print("\nRun again: python test_bridge_render.py N setfocus|attach|alt "
              "tab_first|focus_first [DELAY]")
        return

    if wanted not in numbered or method not in METHODS or order not in (
            "tab_first", "focus_first"):
        print("\nBad arguments.")
        return

    target = numbered[wanted]
    print(f"\nTarget: {target['title'][:60]} | {method} | {order}")

    for left in range(delay, 0, -1):
        print(f"  acting in {left}s (click your other app now)...")
        await asyncio.sleep(1)

    print(f"\nForeground before: {foreground_title()!r}")

    windows = sorted(_chrome_windows())
    hwnd = windows[0][0] if windows else None

    if order == "focus_first":
        if hwnd:
            print("Focus attempt:", METHODS[method](hwnd))
            await asyncio.sleep(0.4)

        result = await ask(websocket, action="activate_tab", tabId=target["id"])
    else:
        result = await ask(websocket, action="activate_tab", tabId=target["id"])
        await asyncio.sleep(0.4)
        hwnd = find_chrome(target["title"]) or hwnd

        if hwnd:
            print("Focus attempt:", METHODS[method](hwnd))

    if not result.get("ok"):
        print("Extension refused:", result.get("error"))
        return

    await asyncio.sleep(0.8)
    report("After switching", hwnd)

    print("\nRestoring your original tab in 3 seconds...")
    await asyncio.sleep(3)

    if result.get("expandedGroup"):
        await ask(websocket, action="set_group_collapsed",
                  groupId=result["groupId"], collapsed=True)

    if original and original["id"] != target["id"]:
        await ask(websocket, action="activate_tab", tabId=original["id"])

    await asyncio.sleep(0.8)
    report("After restore  ", hwnd)


async def main():
    wanted = int(sys.argv[1]) if len(sys.argv) > 1 else None
    method = sys.argv[2] if len(sys.argv) > 2 else "setfocus"
    order = sys.argv[3] if len(sys.argv) > 3 else "tab_first"
    delay = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    done = asyncio.Event()

    async def handler(websocket):
        print("Extension connected.\n")

        try:
            await run(websocket, wanted, method, order, delay)
        finally:
            done.set()

    print(f"Listening on ws://{HOST}:{PORT}\n")

    async with serve(handler, HOST, PORT, origins=[ALLOWED_ORIGIN]):
        try:
            await asyncio.wait_for(done.wait(), timeout=WAIT_SECONDS)
        except asyncio.TimeoutError:
            print("No extension connected.")


if __name__ == "__main__":
    asyncio.run(main())