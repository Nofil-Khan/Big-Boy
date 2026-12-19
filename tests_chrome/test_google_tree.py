
from pywinauto import Desktop
import win32gui
import win32process
import psutil

windows = []

def callback(hwnd, _):
    if not win32gui.IsWindowVisible(hwnd):
        return

    _, pid = win32process.GetWindowThreadProcessId(hwnd)

    try:
        if psutil.Process(pid).name().lower() == "chrome.exe":
            windows.append(hwnd)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass


win32gui.EnumWindows(callback, None)

if not windows:
    print("Chrome not found.")

else:
    chrome = Desktop(backend="uia").window(handle=windows[0])

    print("========== DOCUMENTS ==========")

    documents = chrome.descendants(control_type="Document")

    for document in documents:
        print(
            repr(document.element_info.name),
            "|",
            document.element_info.class_name
        )

    print("\nTotal documents:", len(documents))
