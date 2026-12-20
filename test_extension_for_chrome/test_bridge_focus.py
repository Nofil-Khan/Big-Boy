"""
Experiment 3: after the extension switches a tab, can Python bring Chrome forward?

    python test_bridge_focus.py                      -> lists the tabs
    python test_bridge_focus.py N METHOD [DELAY]

N       tab number from the list
METHOD  none      the extension only (what experiment 2 did)
        setfocus  our existing switch_window() from tools/windows.py
        attach    SetForegroundWindow with the input threads attached
        alt       a tapped Alt key, then SetForegroundWindow
DELAY   seconds to wait first. Click another app (e.g. Notepad) during the
        countdown to copy the voice case, where the terminal is NOT in front.

Run from the project root. Needs: pip install websockets
"""
import asyncio
import itertools
import json
import re
import sys
import time

import win32api
import win32con
import win32gui
import win32process
from websockets.asyncio.server import serve

from tools.chrome import _chrome_windows
from tools.windows import switch_window

HOST, PORT, WAIT_SECONDS = "127.0.0.1", 8765, 120
ALLOWED_ORIGIN = re.compile(r"chrome-extension://[a-p]{32}")
counter = itertools.count(1)


async def ask(websocket, **request):
    request["id"] = f"req_{next(counter)}"
    await websocket.send(json.dumps(request))
    return json.loads(await asyncio.wait_for(websocket.recv(), timeout=10))


def foreground_title():
    return win32gui.GetWindowText(win32gui.GetForegroundWindow())


def find_chrome(tab_title):
    windows = list(_chrome_windows())

    for hwnd, text in windows:
        if tab_title and tab_title[:30] in text:
            return hwnd

    return windows[0][0] if windows else None


def focus_none(hwnd):
    return "no attempt"


def focus_setfocus(hwnd):
    return switch_window(hwnd)


def focus_attach(hwnd):
    foreground = win32gui.GetForegroundWindow()
    other_thread = win32process.GetWindowThreadProcessId(foreground)[0]
    my_thread = win32api.GetCurrentThreadId()
    attached = False

    try:
        if other_thread != my_thread:
            win32process.AttachThreadInput(my_thread, other_thread, True)
            attached = True

        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        win32gui.SetForegroundWindow(hwnd)
        return "SetForegroundWindow called"

    except Exception as error:
        return f"failed: {type(error).__name__}: {error}"

    finally:
        if attached:
            win32process.AttachThreadInput(my_thread, other_thread, False)


def focus_alt(hwnd):
    win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
    win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)

    try:
        win32gui.SetForegroundWindow(hwnd)
        return "Alt tapped, SetForegroundWindow called"
    except Exception as error:
        return f"failed: {type(error).__name__}: {error}"


METHODS = {
    "none": focus_none,
    "setfocus": focus_setfocus,
    "attach": focus_attach,
    "alt": focus_alt,
}


def describe(tab, groups):
    group = groups.get(tab["groupId"])
    note = f" [{group['title']}{', collapsed' if group['collapsed'] else ''}]" if group else ""
    state = f" <{tab.get('status')}{', DISCARDED' if tab.get('discarded') else ''}>"
    return f"{tab['title'][:50]}{note}{state}"


async def run(websocket, wanted, method, delay):
    listing = await ask(websocket, action="list_tabs")
    groups = {g["id"]: g for g in listing["groups"]}
    tabs = listing["tabs"]
    original = next((t for t in tabs if t["active"]), None)
    numbered = {n: t for n, t in enumerate(tabs, start=1)}

    for number, tab in numbered.items():
        print(f"[{number}] {describe(tab, groups)}")

    if wanted is None:
        print("\nRun again: python test_bridge_focus.py N none|setfocus|attach|alt [DELAY]")
        return

    if wanted not in numbered or method not in METHODS:
        print("\nBad tab number or method.")
        return

    target = numbered[wanted]
    print(f"\nTarget: {target['title'][:60]}")
    print(f"Method: {method}")

    for left in range(delay, 0, -1):
        print(f"  acting in {left}s (click another app now if you want that case)...")
        await asyncio.sleep(1)

    print(f"\nForeground before: {foreground_title()!r}")

    start = time.perf_counter()
    result = await ask(websocket, action="activate_tab", tabId=target["id"])

    if not result.get("ok"):
        print("Extension refused:", result.get("error"))
        return

    await asyncio.sleep(0.4)
    hwnd = find_chrome(target["title"])
    outcome = METHODS[method](hwnd) if hwnd else "no Chrome window found"
    await asyncio.sleep(0.5)
    took = time.perf_counter() - start

    in_front = hwnd is not None and win32gui.GetForegroundWindow() == hwnd

    print(f"Focus attempt: {outcome}")
    print(f"Foreground after:  {foreground_title()!r}")
    print(f"Chrome in front: {in_front}   (total {took:.2f}s)")

    await asyncio.sleep(2)
    after = await ask(websocket, action="list_tabs")
    now = next((t for t in after["tabs"] if t["id"] == target["id"]), None)

    if now:
        print(f"Target tab state 2s later: status={now.get('status')} "
              f"discarded={now.get('discarded')}")

    print("\nRestoring in 4 seconds...")
    await asyncio.sleep(4)

    if result.get("expandedGroup"):
        await ask(websocket, action="set_group_collapsed",
                  groupId=result["groupId"], collapsed=True)

    if original and original["id"] != target["id"]:
        await ask(websocket, action="activate_tab", tabId=original["id"])

    print("Restored.")


async def main():
    wanted = int(sys.argv[1]) if len(sys.argv) > 1 else None
    method = sys.argv[2] if len(sys.argv) > 2 else "none"
    delay = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    done = asyncio.Event()

    async def handler(websocket):
        print("Extension connected.\n")

        try:
            await run(websocket, wanted, method, delay)
        finally:
            done.set()

    print(f"Listening on ws://{HOST}:{PORT}  (waiting up to {WAIT_SECONDS}s)\n")

    async with serve(handler, HOST, PORT, origins=[ALLOWED_ORIGIN]):
        try:
            await asyncio.wait_for(done.wait(), timeout=WAIT_SECONDS)
        except asyncio.TimeoutError:
            print("No extension connected.")


if __name__ == "__main__":
    asyncio.run(main())
