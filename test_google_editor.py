
from pywinauto import Desktop
from tools.windows import list_open_windows, switch_window


def inspect_google():
    windows = list_open_windows()

    chrome = next(
        (
            w for w in windows
            if "google" in w["title"].lower()
            and "chrome" in w["application"].lower()
        ),
        None
    )

    if not chrome:
        print("Google Chrome window not found.")
        return

    switch_window(chrome["window_id"])

    desktop = Desktop(backend="uia")
    window = desktop.window(handle=chrome["window_id"])

    print("\nSearching for editable elements...\n")

    for element in window.descendants(control_type="Edit"):
        try:
            info = element.element_info

            print("------------------------------")
            print("Name:", info.name)
            print("Class:", info.class_name)
            print("Automation ID:", info.automation_id)
            print("Control type:", info.control_type)

        except Exception:
            continue


if __name__ == "__main__":
    inspect_google()
