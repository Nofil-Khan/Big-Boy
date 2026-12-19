import sys
from tools.chrome import list_chrome_tabs, switch_tab, type_text

if len(sys.argv) < 3:
    print('Usage: python test_chrome_type_tool.py <tab_id or -> "text" [field hint]')
    sys.exit()

for tab in list_chrome_tabs():
    flag = "HIDDEN" if tab.get("hidden") else ""
    print(f"[{tab['tab_id']}] {tab['kind']:11} | {tab['title'][:50]} {flag}")

if sys.argv[1] != "-":
    print("\n" + switch_tab(int(sys.argv[1])))

hint = sys.argv[3] if len(sys.argv) > 3 else ""

print("\n" + type_text(sys.argv[2], hint))