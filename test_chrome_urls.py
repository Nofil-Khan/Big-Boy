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


def is_selected(tab):
    try:
        return bool(tab.iface_selection_item.CurrentIsSelected)
    except Exception:
        return False


def wait_for_document(window, tab_name, timeout=2.0):
    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        try:
            for document in window.descendants(control_type="Document"):
                name = document.element_info.name
                if name and name in tab_name:
                    return document
        except Exception:
            pass

        time.sleep(0.05)

    return None


def address_bar_value(window):
    for edit in window.descendants(control_type="Edit"):
        if edit.element_info.class_name == "OmniboxViewViews":
            try:
                return edit.iface_value.CurrentValue
            except Exception as error:
                return f"<unreadable: {error}>"

    return "<no address bar>"


def document_value(document):
    try:
        return document.iface_value.CurrentValue
    except Exception as error:
        return f"<no value: {type(error).__name__}>"


def main():
    desktop = Desktop(backend="uia")
    total_start = time.perf_counter()
    windows = chrome_windows()

    print("Chrome windows found:", len(windows))

    for number, (hwnd, title) in enumerate(windows, start=1):
        window = desktop.window(handle=hwnd)
        tabs = window.descendants(control_type="TabItem")

        print("\n" + "=" * 60)
        print(f"WINDOW {number} | {hwnd} | {title}")
        print("Tabs:", len(tabs))

        if not tabs:
            print("  (no tab strip, skipping)")
            continue

        original = next((t for t in tabs if is_selected(t)), None)

        for index, tab in enumerate(tabs):
            name = tab.element_info.name
            start = time.perf_counter()

            tab.iface_selection_item.Select()
            document = wait_for_document(window, name)
            time.sleep(0.15)

            omnibox = address_bar_value(window)
            doc_value = document_value(document) if document else "<no document>"
            elapsed = time.perf_counter() - start

            print(f"\n  [{index}] {elapsed:.2f}s | {name[:60]}")
            print(f"       address bar : {omnibox}")
            print(f"       document val: {doc_value}")

        if original is not None:
            original.iface_selection_item.Select()
            print("\n  Restored:", original.element_info.name[:60])

    print(f"\nTotal: {time.perf_counter() - total_start:.2f}s")


if __name__ == "__main__":
    main()