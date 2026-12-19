import sys
import time
import pyautogui
import win32gui
from pywinauto import Desktop
from pywinauto.uia_defines import IUIA
from tools.windows import switch_window
from test_chrome_group_expand import (
    chrome_windows,
    get_strip,
    real_tabs,
    group_headers,
    header_state,
)


def refetch(window, wanted):
    """Elements go stale after state changes, so find the header again."""
    strip = get_strip(window)

    for header in group_headers(strip):
        if wanted in header.element_info.name.lower():
            return header

    return None


def bring_forward(hwnd):
    switch_window(hwnd)
    time.sleep(0.3)


def via_pattern(hwnd, window, header, action):
    bring_forward(hwnd)
    getattr(header.iface_expand_collapse, action)()


def via_view_child(hwnd, window, header, action):
    name = header.element_info.name

    for element in get_strip(window).descendants():
        info = element.element_info

        if info.class_name == "View" and info.name == name:
            getattr(element.iface_expand_collapse, action)()
            return

    raise RuntimeError("no inner View element found")


def via_keyboard(hwnd, window, header, action):
    bring_forward(hwnd)
    header.set_focus()
    time.sleep(0.3)

    focused = IUIA().iuia.GetFocusedElement()
    name = focused.CurrentName or ""

    print("   focused:", focused.CurrentClassName, "|", name[:50])

    if "group" not in name.lower():
        raise RuntimeError("focus is not on the group header; Enter not sent")

    pyautogui.press("enter")


def via_mouse(hwnd, window, header, action):
    bring_forward(hwnd)
    x, y = pyautogui.position()
    header.click_input()
    pyautogui.moveTo(x, y)


METHODS = [
    ("pattern, Chrome in front", via_pattern),
    ("pattern on inner View element", via_view_child),
    ("keyboard: focus header + Enter", via_keyboard),
    ("mouse click, cursor restored", via_mouse),
]


def tab_names(window):
    return {t.element_info.name for t in real_tabs(get_strip(window))}


def main():
    if len(sys.argv) < 2:
        print('Usage: python test_chrome_expand_methods.py '
              '"word in group header"')
        return

    wanted = sys.argv[1].lower()
    previous = win32gui.GetForegroundWindow()
    desktop = Desktop(backend="uia")

    for hwnd, _ in chrome_windows():
        window = desktop.window(handle=hwnd)

        if get_strip(window) is not None:
            break
    else:
        print("No Chrome window with a tab strip.")
        return

    header = refetch(window, wanted)

    if header is None or header_state(header) != "Collapsed":
        print("No COLLAPSED group matches that word. Collapse it first.")
        return

    before = tab_names(window)
    winner = None

    for label, method in METHODS:
        print(f"\nTrying: {label}")

        try:
            method(hwnd, window, header, "Expand")
        except Exception as error:
            print("   failed:", type(error).__name__, error)

        time.sleep(0.4)

        header = refetch(window, wanted)
        state = header_state(header) if header else "<header gone>"
        print("   state now:", state)

        if state == "Expanded":
            winner = (label, method)
            break

    if winner is None:
        print("\nNo method expanded the group.")
    else:
        label, method = winner
        grown = tab_names(window) - before

        print("\nWinner:", label)
        print("New tab elements:", len(grown))

        for name in sorted(grown):
            print("   ", name[:60])

        print("\nCollapsing again with the same method...")

        try:
            method(hwnd, window, header, "Collapse")
        except Exception as error:
            print("   failed:", type(error).__name__, error)

        time.sleep(0.4)

        header = refetch(window, wanted)
        print("   state now:", header_state(header) if header else "<gone>")
        print("Layout matches the start:", tab_names(window) == before)

    if win32gui.GetForegroundWindow() != previous:
        print("\nRestoring foreground:", switch_window(previous))


if __name__ == "__main__":
    main()