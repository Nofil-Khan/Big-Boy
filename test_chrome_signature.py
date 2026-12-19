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


def offset_from_top(element, window_top):
    try:
        return element.rectangle().top - window_top
    except Exception:
        return "?"


def main():
    desktop = Desktop(backend="uia")

    for hwnd, title in chrome_windows():
        window = desktop.window(handle=hwnd)
        window_top = window.rectangle().top

        print("=" * 60)
        print("WINDOW", hwnd, "|", title)
        print("Window class:", window.element_info.class_name)

        tabs = window.descendants(control_type="TabItem")
        print("TabItems:", len(tabs))

        for tab in tabs:
            info = tab.element_info

            chain = []
            node = info.parent

            for _ in range(3):
                if node is None:
                    break
                chain.append(f"{node.control_type}:{node.class_name}")
                node = node.parent

            print(f"\n  {info.name[:45]!r}")
            print(f"     class={info.class_name!r} "
                  f"top_offset={offset_from_top(tab, window_top)}px")
            print(f"     parents: {' < '.join(chain)}")

        print("\nButtons with 'tab' in the name, near the top:")

        for button in window.descendants(control_type="Button"):
            name = button.element_info.name or ""
            offset = offset_from_top(button, window_top)

            if "tab" in name.lower() and isinstance(offset, int) and offset < 120:
                print(f"   {name!r} | class={button.element_info.class_name!r} "
                      f"| top_offset={offset}px")


if __name__ == "__main__":
    main()