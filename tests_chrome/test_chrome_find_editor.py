
import win32gui
from pywinauto import Desktop
from tools.windows import list_open_windows, switch_window


def find_chatgpt_editor():
    windows = list_open_windows()

    chrome = next(
        (
            w for w in windows
            if "AI Laptop Assistant" in w["title"]
        ),
        None
    )

    if not chrome:
        print("ChatGPT Chrome window not found.")
        return

    switch_window(chrome["window_id"])

    desktop = Desktop(backend="uia")
    window = desktop.window(handle=chrome["window_id"])

    print("\nSearching for ChatGPT editor...\n")

    for element in window.descendants():
        try:
            name = element.element_info.name
            control_type = element.element_info.control_type
            class_name = element.element_info.class_name

            if (
                "ask chatgpt" in name.lower()
                or "prosemirror" in class_name.lower()
            ):
                print("FOUND!")
                print("Name:", name)
                print("Control type:", control_type)
                print("Class:", class_name)
                print("Wrapper:", element)

        except Exception:
            continue


if __name__ == "__main__":
    find_chatgpt_editor()
