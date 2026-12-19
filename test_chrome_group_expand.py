import sys
import time
import win32gui
import win32process
import psutil
from pywinauto import Desktop
from tools.windows import switch_window

STATES = {0: "Collapsed", 1: "Expanded", 2: "PartiallyExpanded", 3: "LeafNode"}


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


def get_strip(window):
    strips = window.descendants(class_name="TabStrip")
    return strips[0] if strips else None


def real_tabs(strip):
    return [
        t for t in strip.descendants(control_type="TabItem")
        if t.element_info.class_name == "Tab"
    ]


def group_headers(strip):
    return [
        e for e in strip.descendants()
        if e.element_info.class_name == "TabGroupHeader"
    ]


def header_state(header):
    try:
        value = header.iface_expand_collapse.CurrentExpandCollapseState
        return STATES.get(value, f"?{value}")
    except Exception as error:
        return f"<{type(error).__name__}>"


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


def wait_for_state(header, wanted, timeout=2.0):
    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        if header_state(header) == wanted:
            return time.perf_counter() - start

        time.sleep(0.05)

    return None


def main():
    wanted = sys.argv[1].lower() if len(sys.argv) > 1 else None
    previous = win32gui.GetForegroundWindow()
    desktop = Desktop(backend="uia")

    for hwnd, title in chrome_windows():
        window = desktop.window(handle=hwnd)
        strip = get_strip(window)

        print("=" * 60)
        print("WINDOW", hwnd, "|", title)

        if strip is None:
            print("  no tab strip")
            continue

        headers = group_headers(strip)
        print(f"  {len(headers)} group header(s)")

        for header in headers:
            name = header.element_info.name
            suffix = name.rsplit(" - ", 1)[-1]
            print(f"   pattern state={header_state(header)!r} "
                  f"| name suffix={suffix!r}")
            print(f"   {name[:90]}")

        if not wanted:
            continue

        target = next(
            (
                h for h in headers
                if header_state(h) == "Collapsed"
                and wanted in h.element_info.name.lower()
            ),
            None
        )

        if target is None:
            print(f"\n  No collapsed group mentions {wanted!r}.")
            continue

        original = next((t for t in real_tabs(strip) if is_selected(t)), None)
        original_name = original.element_info.name if original else None
        before = {t.element_info.name for t in real_tabs(strip)}

        print("\n  Expanding the group...")
        target.iface_expand_collapse.Expand()

        took = wait_for_state(target, "Expanded")
        print("  Expanded state reached in:",
              f"{took:.2f}s" if took is not None else "NEVER")

        time.sleep(0.4)

        new_tabs = [
            t for t in real_tabs(strip)
            if t.element_info.name not in before
        ]

        print(f"  New tab elements: {len(new_tabs)}")

        for tab in new_tabs:
            name = tab.element_info.name
            tab.iface_selection_item.Select()
            url = read_url(window, name)
            print(f"    {name[:50]} | {url}")

        # Go back to the user's tab first, then collapse the group.
        if original_name:
            for tab in real_tabs(strip):
                if tab.element_info.name == original_name:
                    tab.iface_selection_item.Select()
                    break

        time.sleep(0.3)

        print("\n  Collapsing the group again...")
        target.iface_expand_collapse.Collapse()

        took = wait_for_state(target, "Collapsed")
        print("  Collapsed state reached in:",
              f"{took:.2f}s" if took is not None else "NEVER")

        time.sleep(0.3)
        after = {t.element_info.name for t in real_tabs(strip)}
        print("  Tab elements match the starting layout:", after == before)

    if win32gui.GetForegroundWindow() != previous:
        print("\nRestoring foreground:", switch_window(previous))


if __name__ == "__main__":
    main()