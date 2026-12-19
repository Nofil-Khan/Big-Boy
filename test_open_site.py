import sys
import time

import win32gui

from tools.chrome import open_site, list_chrome_tabs

if len(sys.argv) < 2:
    print('Usage: python test_open_site.py "site name or address"')
    sys.exit()

site = sys.argv[1]

before = [t for t in list_chrome_tabs() if t["kind"] != "error"]
print(f"Before: {len(before)} entries")

start = time.perf_counter()
result = open_site(site)
elapsed = time.perf_counter() - start

print("\nResult:", result)
print(f"Took {elapsed:.2f}s")

after = [t for t in list_chrome_tabs() if t["kind"] != "error"]
print(f"\nAfter: {len(after)} entries")

for tab in after:
    if tab.get("active"):
        print(f"  active: window={tab['window_id']} | {tab['title']}")

print("Foreground window:", win32gui.GetWindowText(win32gui.GetForegroundWindow()))