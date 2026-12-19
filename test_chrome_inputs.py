import sys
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


def wait_for_document(window, tab_name, timeout=5.0):
    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        try:
            for document in window.descendants(control_type="Document"):
                name = document.element_info.name
                if name and name in tab_name:
                    return document
        except Exception:
            pass

        time.sleep(0.1)

    return None


def describe(element):
    info = element.element_info

    try:
        rect = element.rectangle()
        position = f"L{rect.left} T{rect.top} {rect.width()}x{rect.height()}"
    except Exception:
        position = "?"

    try:
        value = element.iface_value
        writable = "writable" if not value.CurrentIsReadOnly else "read-only"
    except Exception:
        writable = "no Value pattern"

    try:
        visible = element.is_visible()
        enabled = element.is_enabled()
    except Exception:
        visible = enabled = "?"

    return (
        f"{info.control_type:9} | name={info.name!r} | "
        f"class={info.class_name!r} | auto_id={info.automation_id!r}\n"
        f"{'':12}visible={visible} enabled={enabled} | "
        f"{position} | {writable}"
    )


def main():
    if len(sys.argv) < 2:
        print('Usage: python test_chrome_inputs.py "part of tab name"')
        return

    query = sys.argv[1].lower()
    desktop = Desktop(backend="uia")

    for hwnd, _ in chrome_windows():
        window = desktop.window(handle=hwnd)
        tabs = window.descendants(control_type="TabItem")

        if tabs:
            break
    else:
        print("No Chrome window with tabs found.")
        return

    original = next((t for t in tabs if is_selected(t)), None)

    target = next(
        (t for t in tabs if query in t.element_info.name.lower()),
        None
    )

    if target is None:
        print("No tab matches that text.")
        return

    target_name = target.element_info.name
    print("Tab:", target_name)

    target.iface_selection_item.Select()
    document = wait_for_document(window, target_name)

    if document is None:
        print("Document did not appear.")
        return

    start = time.perf_counter()
    elements = document.descendants()
    print(f"Scanned {len(elements)} elements in "
          f"{time.perf_counter() - start:.2f}s\n")

    print("========== INPUT CANDIDATES ==========")

    count = 0

    for element in elements:
        try:
            info = element.element_info
            kind = info.control_type
            name = (info.name or "").lower()

            if kind in ("Edit", "ComboBox") or "search" in name:
                print(describe(element))
                print()
                count += 1
        except Exception:
            continue

    print("Candidates:", count)

    if original is not None and original is not target:
        time.sleep(0.5)
        original.iface_selection_item.Select()
        print("Restored:", original.element_info.name)


if __name__ == "__main__":
    main()