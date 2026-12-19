import win32gui
import win32process
import psutil
from pywinauto import Desktop

PATTERNS = ["expand_collapse", "invoke", "selection_item", "toggle"]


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


def supported(element):
    found = []

    for pattern in PATTERNS:
        try:
            getattr(element, f"iface_{pattern}")
            found.append(pattern)
        except Exception:
            pass

    return found


def main():
    desktop = Desktop(backend="uia")

    for hwnd, title in chrome_windows():
        window = desktop.window(handle=hwnd)
        strips = window.descendants(class_name="TabStrip")

        print("=" * 60)
        print("WINDOW", hwnd, "|", title)

        if not strips:
            print("  no tab strip")
            continue

        elements = strips[0].descendants()
        tabs = [e for e in elements if e.element_info.class_name == "Tab"]
        print(f"  Tab elements: {len(tabs)}\n")

        for element in elements:
            info = element.element_info

            if info.class_name == "Tab":
                continue

            parent = info.parent
            if parent is not None and parent.class_name == "Tab":
                continue  # a tab's own icon/close button

            try:
                rect = element.rectangle()
                size = f"{rect.width()}x{rect.height()}"
            except Exception:
                size = "?"

            print(f"  {info.control_type:10} | name={info.name!r} | "
                  f"class={info.class_name!r} | size={size} | "
                  f"{supported(element)}")


if __name__ == "__main__":
    main()