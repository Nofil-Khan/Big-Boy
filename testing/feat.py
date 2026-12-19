# from pywinauto import Desktop
# import time

# time.sleep(2)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# for element in chrome.descendants(control_type="Group"):

#     if element.element_info.name == "Conversation":

#         scroll = element.iface_scroll

#         print("Before:", scroll.CurrentVerticalScrollPercent)

#         scroll.Scroll(0, 1)

#         time.sleep(0.5)

#         print("After:", scroll.CurrentVerticalScrollPercent)
#         break
# else:
#     print("Conversation not found")

"""CHANGING THE TAB IN CHROME FROM NAME"""
# from pywinauto import Desktop
# import time

# time.sleep(2)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# for tab in chrome.descendants(control_type="TabItem"):

#     if "Marks Summary" in tab.element_info.name:

#         selection = tab.iface_selection_item

#         print("Before:", selection.CurrentIsSelected)

#         selection.Select()

#         time.sleep(0.5)

#         print("After:", selection.CurrentIsSelected)
#         break
# else:
#     print("Tab not found")


"""SWITCH BETWEEN APPLICATIONS"""
# import win32gui
# import win32con
# import time

# time.sleep(2)

# windows = []

# def callback(hwnd, _):
#     if win32gui.IsWindowVisible(hwnd):
#         title = win32gui.GetWindowText(hwnd)

#         if title.endswith("Google Chrome"):
#             windows.append(hwnd)

# win32gui.EnumWindows(callback, None)

# if len(windows) == 1:
#     hwnd = windows[0]

#     print("Target:", win32gui.GetWindowText(hwnd))

#     if win32gui.IsIconic(hwnd):
#         win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

#     try:
#         win32gui.SetForegroundWindow(hwnd)
#     except Exception as e:
#         print("Activation error:", e)

#     time.sleep(0.2)

#     print("Success:", win32gui.GetForegroundWindow() == hwnd)

# else:
#     print("Matching windows:", len(windows))



# import win32gui
# import win32con
# import win32process
# import psutil
# import time

# app_name = input("Application name: ").lower().strip()
# target = app_name.removesuffix(".exe") + ".exe"

# windows = []

# def callback(hwnd, _):

#     if not win32gui.IsWindowVisible(hwnd):
#         return

#     if not win32gui.GetWindowText(hwnd):
#         return

#     _, pid = win32process.GetWindowThreadProcessId(hwnd)

#     try:
#         process_name = psutil.Process(pid).name().lower()

#         if process_name == target:
#             windows.append(hwnd)

#     except (psutil.NoSuchProcess, psutil.AccessDenied):
#         pass

# win32gui.EnumWindows(callback, None)

# if len(windows) == 1:
#     hwnd = windows[0]

#     if win32gui.IsIconic(hwnd):
#         win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

#     win32gui.SetForegroundWindow(hwnd)

#     time.sleep(0.2)

#     print("Success:", win32gui.GetForegroundWindow() == hwnd)

# elif not windows:
#     print("Application window not found")

# else:
#     print("Multiple matching windows:")
#     for hwnd in windows:
#         print(hwnd, win32gui.GetWindowText(hwnd))



# import subprocess
# import json

# result = subprocess.run(
#     [
#         "powershell",
#         "-NoProfile",
#         "-Command",
#         "Get-StartApps | ConvertTo-Json"
#     ],
#     capture_output=True,
#     text=True,
#     check=True
# )

# apps = json.loads(result.stdout)

# for app in apps:
#     print(app)

# print("Total applications:", len(apps))





"""Launch installed applications using AppID"""
# import subprocess

# app_id = "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"

# subprocess.Popen([
#     "explorer.exe",
#     f"shell:AppsFolder\\{app_id}"
# ])


"""Launch an application dynamically by name"""
# import subprocess
# import json

# result = subprocess.run(
#     [
#         "powershell",
#         "-NoProfile",
#         "-Command",
#         "Get-StartApps | ConvertTo-Json"
#     ],
#     capture_output=True,
#     text=True,
#     check=True
# )

# apps = json.loads(result.stdout)

# name = input("Application name: ").strip().lower()

# matches = [
#     app for app in apps
#     if app["Name"].lower() == name
# ]

# if len(matches) == 1:
#     app_id = matches[0]["AppID"]

#     print("Launching:", matches[0]["Name"])

#     subprocess.Popen([
#         "explorer.exe",
#         f"shell:AppsFolder\\{app_id}"
#     ])

# elif not matches:
#     print("Application not found")

# else:
#     print("Multiple applications found")


"""Execute actions in background applications"""
# from pywinauto import Desktop
# import win32gui
# import time

# time.sleep(2)

# foreground_before = win32gui.GetForegroundWindow()

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# for element in chrome.descendants(control_type="Group"):

#     if element.element_info.name == "Conversation":

#         scroll = element.iface_scroll

#         print("Scroll before:", scroll.CurrentVerticalScrollPercent)

#         scroll.Scroll(2, 0)

#         time.sleep(0.5)

#         print("Scroll after:", scroll.CurrentVerticalScrollPercent)
#         break
# else:
#     print("Conversation not found")

# foreground_after = win32gui.GetForegroundWindow()

# print("Foreground before:", win32gui.GetWindowText(foreground_before))
# print("Foreground after:", win32gui.GetWindowText(foreground_after))
# print("Focus preserved:", foreground_before == foreground_after)




"""Keyboard simulation using PyAutoGUI"""
# import pyautogui as pg
# import subprocess
# import win32gui
# import tempfile
# import time

# with tempfile.NamedTemporaryFile(
#     prefix="BigBoyTest_",
#     suffix=".txt",
#     delete=False
# ) as file:
#     path = file.name

# subprocess.Popen(["notepad.exe", path])

# time.sleep(2)

# title = win32gui.GetWindowText(
#     win32gui.GetForegroundWindow()
# )

# if "BigBoyTest_" in title:
#     pg.write("Hello, I am Big Boy!", interval=0.05)
#     print("Keyboard input completed")
# else:
#     print("Unexpected window:", title)



"""Mouse control"""

# import pyautogui as pg
# import time

# time.sleep(2)

# width, height = pg.size()

# print("Screen resolution:", width, height)
# print("Initial position:", pg.position())

# pg.moveTo(width // 2, height // 2, duration=1)

# print("Final position:", pg.position())



"""Control system volume"""
# from pycaw.pycaw import AudioUtilities
# import time

# device = AudioUtilities.GetSpeakers()
# volume = device.EndpointVolume

# print("Device:", device.FriendlyName)
# print("Before:", round(volume.GetMasterVolumeLevelScalar() * 100), "%")

# volume.SetMasterVolumeLevelScalar(0.30, None)

# time.sleep(0.2)

# print("After:", round(volume.GetMasterVolumeLevelScalar() * 100), "%")



"""Find files dynamically"""
from pathlib import Path
import time

directory = Path.cwd()
query = input("Find file: ").strip().lower()

start = time.perf_counter()

matches = []

for path in directory.rglob("*"):
    if path.is_file() and query in path.name.lower():
        matches.append(path)

for i, path in enumerate(matches, start=1):
    print(i, path)

print("Total matches:", len(matches))
print("Time taken:", time.perf_counter() - start)