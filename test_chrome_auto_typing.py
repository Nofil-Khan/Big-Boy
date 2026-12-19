
import time
import pyautogui
from pywinauto import Desktop
from pywinauto.uia_defines import IUIA
from tools.windows import list_open_windows, switch_window


def type_in_chatgpt(text):
    # 1. Find ChatGPT's Chrome window
    windows = list_open_windows()

    chrome = next(
        (
            w for w in windows
            if "AI Laptop Assistant" in w["title"]
        ),
        None
    )

    if not chrome:
        print("ChatGPT window not found.")
        return

    # 2. Bring Chrome forward
    result = switch_window(chrome["window_id"])
    print(result)

    time.sleep(0.7)

    # 3. Find the ProseMirror editor
    desktop = Desktop(backend="uia")
    window = desktop.window(handle=chrome["window_id"])

    editor = None

    for element in window.descendants(control_type="Edit"):
        if element.element_info.class_name == "ProseMirror":
            editor = element
            break

    if editor is None:
        print("ChatGPT editor not found.")
        return

    print("Editor found!")

    # 4. Explicitly focus the editor
    editor.set_focus()
    time.sleep(0.3)

    # 5. Verify focus
    focused = IUIA().iuia.GetFocusedElement()

    print("Focused element:", focused.CurrentName)
    print("Control type:", focused.CurrentControlType)

    # 6. Type
    if focused.CurrentControlType != 50004:
        print("Editor did not receive focus.")
        return

    pyautogui.write(text, interval=0.03)

    print("Typing completed!")


if __name__ == "__main__":
    type_in_chatgpt(
        "Hello! Big Boy can now focus the editor automatically."
    )
