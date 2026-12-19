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


def find_tab_window(desktop):
    for hwnd, _ in chrome_windows():
        window = desktop.window(handle=hwnd)
        tabs = window.descendants(control_type="TabItem")
        if tabs:
            return hwnd, window, tabs
    return None, None, []


def is_selected(tab):
    try:
        return bool(tab.iface_selection_item.CurrentIsSelected)
    except Exception:
        return False


def wait_for_document(window, tab_name, timeout=5.0):
    """Poll until a Document whose name appears in the tab name exists."""
    start = time.perf_counter()
    seen = []

    while time.perf_counter() - start < timeout:
        try:
            documents = window.descendants(control_type="Document")
            seen = [d.element_info.name for d in documents]

            for document in documents:
                name = document.element_info.name
                if name and name in tab_name:
                    return document, time.perf_counter() - start, seen
        except Exception:
            pass

        time.sleep(0.1)

    return None, time.perf_counter() - start, seen


def print_edits(label, container):
    start = time.perf_counter()
    edits = container.descendants(control_type="Edit")
    elapsed = time.perf_counter() - start

    print(f"\n{label}: {len(edits)} Edit(s) in {elapsed:.2f}s")

    for edit in edits:
        info = edit.element_info
        print("   ", repr(info.name), "|", info.class_name)


def main():
    desktop = Desktop(backend="uia")
    hwnd, window, tabs = find_tab_window(desktop)

    if window is None:
        print("No Chrome window with a tab strip found.")
        return

    print("Using window:", hwnd, "|", win32gui.GetWindowText(hwnd))

    for index, tab in enumerate(tabs):
        marker = "*" if is_selected(tab) else " "
        print(f"  {index} [{marker}] {tab.element_info.name}")

    if len(sys.argv) < 2:
        print('\nRun again with part of a tab name, e.g.:')
        print('python test_chrome_tab_switch.py "character"')
        return

    query = sys.argv[1].lower()

    original = next((t for t in tabs if is_selected(t)), None)
    target = next(
        (
            t for t in tabs
            if query in t.element_info.name.lower() and not is_selected(t)
        ),
        None
    )

    if target is None:
        print("\nNo NON-active tab matches that text.")
        return

    target_name = target.element_info.name
    print("\nSelecting:", target_name)

    foreground_before = win32gui.GetForegroundWindow()

    target.iface_selection_item.Select()

    document, elapsed, seen = wait_for_document(window, target_name)

    foreground_after = win32gui.GetForegroundWindow()

    if document is None:
        print(f"TIMED OUT after {elapsed:.2f}s. Documents seen: {seen}")
    else:
        print(f"Document appeared after {elapsed:.2f}s:")
        print("   ", document.element_info.name)

        print_edits("Edits in WHOLE WINDOW", window)
        print_edits("Edits inside DOCUMENT", document)

    print("\nForeground changed by Select():",
          foreground_before != foreground_after)
    print("Chrome window is now foreground:",
          foreground_after == hwnd)

    # Put the user's tab back.
    if original is not None:
        try:
            original.iface_selection_item.Select()
            time.sleep(0.5)
            print("\nRestored original tab:", original.element_info.name)
        except Exception as error:
            print("\nCould not restore original tab:", error)


if __name__ == "__main__":
    main()