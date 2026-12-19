import os
import shutil
import subprocess
import sys
import time
import winreg

from tools.chrome import list_chrome_tabs


def find_chrome():
    key_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"

    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(root, key_path) as key:
                path, _ = winreg.QueryValueEx(key, None)

                if os.path.exists(path):
                    return path
        except OSError:
            pass

    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(variable)

        if base:
            path = os.path.join(
                base, "Google", "Chrome", "Application", "chrome.exe"
            )

            if os.path.exists(path):
                return path

    return shutil.which("chrome")


def snapshot():
    return {
        (t["window_id"], t["title"]): t
        for t in list_chrome_tabs()
        if t["kind"] != "error"
    }


url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"

if not url.startswith(("http://", "https://")):
    print("Refusing: only http and https URLs.")
    sys.exit()

chrome = find_chrome()
print("Chrome path:", chrome)

if not chrome:
    sys.exit()

before = snapshot()
windows_before = {key[0] for key in before}
print(f"Before: {len(before)} entries in {len(windows_before)} window(s)")

start = time.perf_counter()
subprocess.Popen([chrome, url])

found = None

while time.perf_counter() - start < 10:
    after = snapshot()
    new = [after[key] for key in after if key not in before]

    if new:
        found = new
        break

    time.sleep(0.3)

if not found:
    print("No new tab appeared within 10 seconds.")
    sys.exit()

print(f"\nNew entry appeared after {time.perf_counter() - start:.2f}s")

time.sleep(1.5)
after = snapshot()
windows_after = {key[0] for key in after}

print(f"After: {len(after)} entries in {len(windows_after)} window(s)")
print("New window(s):", windows_after - windows_before or "none")

for key, tab in after.items():
    if key not in before:
        print(f"  NEW: window={tab['window_id']} | {tab['title']} | "
              f"active={tab['active']}")

print("\nActive tabs now:")

for tab in after.values():
    if tab["active"]:
        print(f"  window={tab['window_id']} | {tab['title']}")

print("\nClose the new tab by hand when you're done.")