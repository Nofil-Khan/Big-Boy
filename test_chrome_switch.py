import sys
import time
from tools.chrome import list_chrome_tabs, switch_tab


def show(tabs):
    for tab in tabs:
        flags = []

        if tab.get("hidden"):
            flags.append("HIDDEN")
        if tab.get("active"):
            flags.append("active")

        print(f"[{tab['tab_id']}] {tab['kind']:11} | "
              f"group={tab.get('group')!s:8} | "
              f"{tab['title'][:50]} {' '.join(flags)}")


tabs = list_chrome_tabs()
show(tabs)

if len(sys.argv) < 2:
    print("\nUsage: python test_chrome_switch.py <tab_id>")
    sys.exit()

tab_id = int(sys.argv[1])
original = next((t for t in tabs if t.get("active")), None)

print(f"\nswitch_tab({tab_id}) ...")
start = time.perf_counter()
print(switch_tab(tab_id))
print(f"took {time.perf_counter() - start:.2f}s\n")

time.sleep(1)
after = list_chrome_tabs()
show(after)

if original is not None:
    again = next((t for t in after if t["title"] == original["title"]), None)

    if again is not None:
        print("\nGoing back to your original tab in 3 seconds...")
        time.sleep(3)
        print(switch_tab(again["tab_id"]))