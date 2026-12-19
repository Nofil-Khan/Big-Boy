import time
from tools.chrome import list_chrome_tabs

start = time.perf_counter()
tabs = list_chrome_tabs()
elapsed = time.perf_counter() - start

print(f"{len(tabs)} entries in {elapsed:.2f}s\n")

for tab in tabs:
    flags = []

    if tab.get("hidden"):
        flags.append("HIDDEN")
    if tab.get("active"):
        flags.append("active")

    print(f"[{tab['tab_id']}] {tab['kind']:11} | "
          f"group={tab.get('group')!s:8} | "
          f"{tab['title'][:55]} {' '.join(flags)}")