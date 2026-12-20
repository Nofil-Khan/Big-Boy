"""
Experiment 2: activate a tab through the extension.
    python test_bridge_activate.py        -> lists the tabs with numbers
    python test_bridge_activate.py 3      -> activates tab number 3
Run it from your terminal (the terminal should be in front when it starts).
"""
import asyncio
import itertools
import json
import re
import sys
import time

import win32gui
from websockets.asyncio.server import serve

HOST, PORT, WAIT_SECONDS = "127.0.0.1", 8765, 90
ALLOWED_ORIGIN = re.compile(r"chrome-extension://[a-p]{32}")
counter = itertools.count(1)


async def ask(websocket, **request):
    request["id"] = f"req_{next(counter)}"
    await websocket.send(json.dumps(request))
    reply = json.loads(await asyncio.wait_for(websocket.recv(), timeout=10))
    return reply


def foreground_title():
    return win32gui.GetWindowText(win32gui.GetForegroundWindow())


async def run(websocket, wanted):
    listing = await ask(websocket, action="list_tabs")

    if not listing.get("ok"):
        print("Error:", listing.get("error"))
        return

    groups = {g["id"]: g for g in listing["groups"]}
    tabs = listing["tabs"]
    original = next((t for t in tabs if t["active"]), None)

    # The model would only ever see these small numbers, never Chrome's IDs.
    numbered = {number: tab for number, tab in enumerate(tabs, start=1)}

    for number, tab in numbered.items():
        group = groups.get(tab["groupId"])
        note = f" [{group['title']}{', collapsed' if group['collapsed'] else ''}]" if group else ""
        print(f"[{number}] {tab['title'][:55]}{note}")

    if wanted is None:
        print("\nRun again with a number to activate that tab.")
        return

    if wanted not in numbered:
        print(f"\nNo tab number {wanted}.")
        return

    target = numbered[wanted]
    print(f"\nForeground before: {foreground_title()!r}")

    start = time.perf_counter()
    result = await ask(websocket, action="activate_tab", tabId=target["id"])
    took = time.perf_counter() - start

    print(f"Reply in {took:.2f}s: {result}")

    if not result.get("ok"):
        print("\nThe extension refused the action, so nothing was changed.")
        print("If it says 'unknown action', reload the extension on chrome://extensions.")
        return

    await asyncio.sleep(0.5)
    print(f"Foreground after:  {foreground_title()!r}")

    after = await ask(websocket, action="list_tabs")
    now_active = [t["title"] for t in after["tabs"]
                  if t["active"] and t["windowId"] == target["windowId"]]
    print("Active tab in that window now:", now_active)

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
    done = asyncio.Event()

    async def handler(websocket):
        print("Extension connected.\n")

        try:
            await run(websocket, wanted)
        finally:
            done.set()

    print(f"Listening on ws://{HOST}:{PORT}  (waiting up to {WAIT_SECONDS}s)")
    print("Reload the extension in chrome://extensions if it doesn't connect.\n")

    async with serve(handler, HOST, PORT, origins=[ALLOWED_ORIGIN]):
        try:
            await asyncio.wait_for(done.wait(), timeout=WAIT_SECONDS)
        except asyncio.TimeoutError:
            print("No extension connected.")


if __name__ == "__main__":
    asyncio.run(main())