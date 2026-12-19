import sys
import time
import pyautogui
import win32gui
import win32process
import psutil
from pywinauto import Desktop
from pywinauto.uia_defines import IUIA
from pywinauto.uia_element_info import UIAElementInfo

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


def is_writable(element):
    try:
        return not element.iface_value.CurrentIsReadOnly
    except Exception:
        return False


def find_fields(document):
    fields = []

    for kind in ("Edit", "ComboBox"):
        for element in document.descendants(control_type=kind):
            try:
                if (
                    element.is_visible()
                    and element.is_enabled()
                    and is_writable(element)
                ):
                    fields.append(element)
            except Exception:
                continue

    return fields


def wait_for_fields(document, timeout=3.0):
    """An empty scan is not an answer: retry before giving up."""
    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        fields = find_fields(document)

        if fields:
            return fields

        time.sleep(0.2)

    return []


def read_value(element):
    try:
        return element.iface_value.CurrentValue
    except Exception as error:
        return f"<unreadable: {error}>"


def describe(element):
    info = element.element_info
    return f"{info.control_type} | name={info.name!r} | class={info.class_name!r}"


def main():
    if len(sys.argv) < 4:
        print('Usage: python test_chrome_type.py "tab text" "field hint or -" '
              '"text to type" [keys|setvalue]')
        return

    tab_query = sys.argv[1].lower()
    hint = sys.argv[2].lower()
    text = sys.argv[3]
    method = sys.argv[4] if len(sys.argv) > 4 else "keys"

    if "\n" in text or "\r" in text:
        print("Refusing: text contains a newline (it would press Enter).")
        return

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
        (t for t in tabs if tab_query in t.element_info.name.lower()),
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

    fields = wait_for_fields(document)

    print(f"\nWritable, visible fields: {len(fields)}")
    for field in fields:
        print("  ", describe(field))

    if hint != "-":
        fields = [
            f for f in fields
            if hint in (f.element_info.name or "").lower()
        ]
        print(f"After hint {hint!r}: {len(fields)}")

    if len(fields) == 0:
        print("\nNo matching field. Nothing typed.")
    elif len(fields) > 1:
        print("\nAmbiguous: more than one candidate. Nothing typed.")
    else:
        field = fields[0]
        print("\nTarget:", describe(field))
        print("Value before:", repr(read_value(field)))

        if method == "keys":
            if win32gui.GetForegroundWindow() != hwnd:
                print("Chrome is not the foreground window. Aborting.")
            else:
                field.set_focus()
                time.sleep(0.3)

                focused = IUIA().iuia.GetFocusedElement()
                node = UIAElementInfo(focused)

                print("Focus chain (focused element first):")

                target_in_chain = False

                for _ in range(6):
                    if node is None:
                        break

                    try:
                        if node == field.element_info:
                            target_in_chain = True
                    except Exception:
                        pass

                    print("   ", node.control_type, "|",
                          repr(node.name), "|", node.class_name)

                    node = node.parent

                print("Target is the focused element or its ancestor:",
                      target_in_chain)

                if target_in_chain:
                    pyautogui.write(text, interval=0.03)
                else:
                    print("Target not in focus chain. Nothing typed.")

        elif method == "setvalue":
            field.iface_value.SetValue(text)

        else:
            print("Unknown method:", method)

        time.sleep(0.3)
        print("Value after: ", repr(read_value(field)))

    if original is not None and original is not target:
        print("\nRestoring your original tab in 4 seconds...")
        time.sleep(3)
        original.iface_selection_item.Select()


if __name__ == "__main__":
    main()