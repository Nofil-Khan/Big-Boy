
import time
import win32gui
import win32process
import psutil
import pyautogui

def type_in_chrome(text):
    hwnd = win32gui.GetForegroundWindow()

    if not hwnd:
        print("No active window.")
        return

    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    process_name = psutil.Process(pid).name()

    if process_name.lower() != "chrome.exe":
        print("Please make Chrome active first.")
        return

    print("Chrome detected.")
    print("Typing in 2 seconds...")
    time.sleep(2)

    pyautogui.write(text, interval=0.03)

    print("Typing completed.")


if __name__ == "__main__":
    type_in_chrome("Hello! Big Boy is typing.")
