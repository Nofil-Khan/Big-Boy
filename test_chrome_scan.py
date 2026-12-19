import sys
import time
import win32gui
import win32process
import psutil
from pywinauto import Desktop
from tools.windows import switch_window


def chrome_windows():
    found = []

    def callback(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return

        title = win32gui.GetWindowText(hwnd).strip()
        if not title:
            return

        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        try:
            if psutil.Process(pid).name().lower() == "chrome.exe":
                found.append((hwnd, title))
        except psutil.Error:
            pass

    win32gui.EnumWindows(callback, None)
    return found


def tab_strip_tabs(window):
    strips = window.descendants(class_name="TabStrip")

    if not strips:
        return []

    return [
        tab for tab in strips[0].descendants(control_type="TabItem")
        if tab.element_info.class_name == "Tab"
    ]


def is_selected(tab):
    try:
        return bool(tab.iface_selection_item.CurrentIsSelected)
    except Exception:
        return False


def read_url(window, tab_name, timeout=1.5):
    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        try:
            for document in window.descendants(control_type="Document"):
                name = document.element_info.name

                if name and name in tab_name:
                    return document.iface_value.CurrentValue
        except Exception:
            pass

        time.sleep(0.05)

    return None


def main():
    wanted = sys.argv[1].lower() if len(sys.argv) > 1 else None

    previous = win32gui.GetForegroundWindow()
    desktop = Desktop(backend="uia")
    total_start = time.perf_counter()

    touched = []
    match = None

    windows = chrome_windows()
    print("Chrome windows found:", len(windows))

    for hwnd, title in windows:
        window = desktop.window(handle=hwnd)

        start = time.perf_counter()
        tabs = tab_strip_tabs(window)
        strip_time = time.perf_counter() - start

        print("\n" + "=" * 60)
        print(f"WINDOW {hwnd} | {title}")

        if not tabs:
            print(f"  no tab strip ({strip_time:.2f}s): single-page window")
            continue

        print(f"  {len(tabs)} tab(s), strip scan {strip_time:.2f}s")

        original = next((t for t in tabs if is_selected(t)), None)
        touched.append((window, original))

        for index, tab in enumerate(tabs):
            name = tab.element_info.name
            start = time.perf_counter()

            tab.iface_selection_item.Select()
            url = read_url(window, name)

            print(f"  [{index}] {time.perf_counter() - start:.2f}s | "
                  f"{name[:45]} | {url}")

            if wanted and url and wanted in url.lower():
                match = (hwnd, name, url)
                break

        if match:
            break

    # Put each window back on the tab it started on.
    for window, original in touched:
        if original is not None:
            try:
                original.iface_selection_item.Select()
            except Exception as error:
                print("Could not restore a tab:", error)

    print("\n" + "=" * 60)
    print("Match:", match if wanted else "(scan only)")
    print(f"Scan time: {time.perf_counter() - total_start:.2f}s")

    after_scan = win32gui.GetForegroundWindow()
    print("Foreground after scan is the starting window:",
          after_scan == previous)

    if after_scan != previous:
        print("Restoring foreground:", switch_window(previous))
        time.sleep(0.3)
        print("Foreground is now the starting window:",
              win32gui.GetForegroundWindow() == previous)


if __name__ == "__main__":
    main()