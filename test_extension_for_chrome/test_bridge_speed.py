"""
Experiment 5: how fast is the bridge, and does the connection survive idling?

    python test_bridge_speed.py [IDLE_SECONDS]

Run it TWICE:
  1. Start it and do NOT touch the extension. This measures how long the
     extension takes to find a freshly started server on its own.
  2. Start it, then click reload on the extension. That is the best case.

IDLE_SECONDS (default 0): after the speed test, stay silent this long, then
ping again. Try 45 and 120. Needs: pip install websockets
"""
import asyncio
import itertools
import json
import re
import statistics
import sys
import time

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

HOST, PORT, WAIT_SECONDS = "127.0.0.1", 8765, 120
ALLOWED_ORIGIN = re.compile(r"chrome-extension://[a-p]{32}")
REPEATS = 50
counter = itertools.count(1)


async def ask(websocket, **request):
    request["id"] = f"req_{next(counter)}"
    await websocket.send(json.dumps(request))
    return json.loads(await asyncio.wait_for(websocket.recv(), timeout=10))


def summary(label, samples):
    ms = sorted(s * 1000 for s in samples)
    p95 = ms[min(len(ms) - 1, int(len(ms) * 0.95))]
    print(f"{label:28} min {ms[0]:6.1f} | median {statistics.median(ms):6.1f} "
          f"| p95 {p95:6.1f} | max {ms[-1]:6.1f}   (ms, {len(ms)} calls)")


async def timed(websocket, count, **request):
    samples = []

    for _ in range(count):
        start = time.perf_counter()
        reply = await ask(websocket, **request)

        if not reply.get("ok"):
            print("Extension error:", reply.get("error"))
            return samples

        samples.append(time.perf_counter() - start)

    return samples


def uia_comparison():
    try:
        from tools.chrome import list_chrome_tabs
    except Exception as error:
        print("(UIA comparison skipped:", error, ")")
        return

    samples = []

    for _ in range(5):
        start = time.perf_counter()
        list_chrome_tabs()
        samples.append(time.perf_counter() - start)

    summary("UIA list_chrome_tabs()", samples)


async def main():
    idle = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    arrivals = asyncio.Queue()

    async def handler(websocket):
        await arrivals.put((time.perf_counter(), websocket))
        await websocket.wait_closed()

    async with serve(handler, HOST, PORT, origins=[ALLOWED_ORIGIN]):
        started = time.perf_counter()
        print(f"Listening on ws://{HOST}:{PORT}. See the notes at the top of "
              "this file about reloading.\n")

        try:
            arrived, websocket = await asyncio.wait_for(
                arrivals.get(), timeout=WAIT_SECONDS)
        except asyncio.TimeoutError:
            print("No extension connected.")
            return

        print(f"CONNECTED {arrived - started:.2f}s after the server started\n")

        await timed(websocket, 3, action="ping")  # warm-up, not counted

        summary("ping (socket only)", await timed(websocket, REPEATS, action="ping"))
        summary("list_tabs (socket+Chrome)",
                await timed(websocket, REPEATS, action="list_tabs"))
        uia_comparison()

        if idle:
            print(f"\nIdle for {idle}s, then one ping...")
            await asyncio.sleep(idle)

            try:
                start = time.perf_counter()
                await ask(websocket, action="ping")
                print(f"Still connected. First ping after idle: "
                      f"{(time.perf_counter() - start) * 1000:.0f} ms")
            except (ConnectionClosed, asyncio.TimeoutError):
                print("The connection DROPPED while idle. Waiting for the "
                      "extension to reconnect...")
                dropped = time.perf_counter()

                try:
                    arrived, websocket = await asyncio.wait_for(
                        arrivals.get(), timeout=WAIT_SECONDS)
                    print(f"Reconnected {arrived - dropped:.1f}s later.")
                except asyncio.TimeoutError:
                    print("It did not reconnect within the wait time.")


if __name__ == "__main__":
    asyncio.run(main())
