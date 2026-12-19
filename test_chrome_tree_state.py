import time
from collections import Counter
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


def safe_type(element):
    try:
        return element.element_info.control_type
    except Exception:
        return "?"


def snapshot(window, label):
    start = time.perf_counter()
    elements = window.descendants()
    elapsed = time.perf_counter() - start

    counts = Counter(safe_type(e) for e in elements)

    print(f"\n[{label}] {len(elements)} elements in {elapsed:.2f}s")
    print("  ", dict(counts.most_common(8)))

    documents = window.descendants(control_type="Document")
    print("   Documents:", [d.element_info.name for d in documents])


def main():
    desktop = Desktop(backend="uia")

    for hwnd, title in chrome_windows():
        print("=" * 60)
        print("WINDOW", hwnd, "|", title)

        window = desktop.window(handle=hwnd)

        snapshot(window, "BEFORE bringing forward")

        for tab in window.descendants(control_type="TabItem"):
            try:
                raw = tab.iface_selection_item.CurrentIsSelected
                print("   tab:", repr(raw), type(raw).__name__,
                      "|", tab.element_info.name[:45])
            except Exception as error:
                print("   tab: error", error)

        print("\n  ", switch_window(hwnd))
        time.sleep(1)

        snapshot(window, "AFTER bringing forward")

        for edit in window.descendants(control_type="Edit"):
            info = edit.element_info
            print("   Edit:", repr(info.name), "|", info.class_name)

            if info.class_name == "OmniboxViewViews":
                try:
                    print("   Address bar value:", edit.iface_value.CurrentValue)
                except Exception as error:
                    print("   Address bar unreadable:", type(error).__name__, error)


if __name__ == "__main__":
    main()
    