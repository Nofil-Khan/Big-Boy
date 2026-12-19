import time
import win32gui
import win32process
import psutil
from pywinauto import Desktop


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


def main():
    desktop = Desktop(backend="uia")

    for hwnd, title in chrome_windows():
        print("=" * 60)
        print("WINDOW", hwnd, "|", title)

        window = desktop.window(handle=hwnd)

        start = time.perf_counter()
        tabs = window.descendants(control_type="TabItem")
        print(f"TabItems: {len(tabs)} (scan {time.perf_counter() - start:.2f}s)")

        for tab in tabs:
            try:
                selected = tab.iface_selection_item.CurrentIsSelected
            except Exception:
                selected = "?"
            marker = "[selected]" if selected is True else "[        ]"
            print("  ", marker, tab.element_info.name)

        start = time.perf_counter()
        edits = window.descendants(control_type="Edit")
        print(f"Edits: {len(edits)} (scan {time.perf_counter() - start:.2f}s)")

        for edit in edits:
            info = edit.element_info
            print("  ", repr(info.name), "|", info.class_name)


if __name__ == "__main__":
    main()