"""
Experiment 1: wait for the Chrome extension, ask it for every tab, print them.
Needs:  pip install websockets
"""
import asyncio
import json
import re

from websockets.asyncio.server import serve

HOST = "127.0.0.1"          # loopback only: never reachable from the network
PORT = 8765
WAIT_SECONDS = 90

# Web pages cannot forge this header, so it keeps ordinary sites out.
# (A token will be added later; other extensions could still connect.)
ALLOWED_ORIGIN = re.compile(r"chrome-extension://[a-p]{32}")


async def main():
    done = asyncio.Event()

    async def handler(websocket):
        print("Extension connected.")

        await websocket.send(json.dumps({"id": "req_1", "action": "list_tabs"}))
        reply = json.loads(await asyncio.wait_for(websocket.recv(), timeout=10))

        if not reply.get("ok"):
            print("Extension reported an error:", reply.get("error"))
            done.set()
            return

        groups = {g["id"]: g for g in reply["groups"]}
        types = {w["id"]: w["type"] for w in reply["windows"]}

        print(f"\n{len(reply['tabs'])} tab(s), {len(groups)} group(s), "
              f"{len(types)} window(s)\n")

        for tab in reply["tabs"]:
            group = groups.get(tab["groupId"])
            label = group["title"] if group else "-"
            state = ""

            if group and group["collapsed"]:
                state = " (group collapsed)"

            flags = ("active " if tab["active"] else "") + \
                    ("audible " if tab.get("audible") else "")

            print(f"window {tab['windowId']} [{types.get(tab['windowId'], '?')}] "
                  f"| group {label}{state} | {flags}")
            print(f"    {tab['title'][:60]}")
            print(f"    {tab['url']}")

        done.set()

    print(f"Listening on ws://{HOST}:{PORT}  (waiting up to {WAIT_SECONDS}s)")
    print("Load or reload the extension in chrome://extensions now.\n")

    async with serve(handler, HOST, PORT, origins=[ALLOWED_ORIGIN]):
        try:
            await asyncio.wait_for(done.wait(), timeout=WAIT_SECONDS)
        except asyncio.TimeoutError:
            print("No extension connected. Is it loaded and enabled?")


if __name__ == "__main__":
    asyncio.run(main())
