# from pywinauto import Desktop

# desktop = Desktop(backend="uia")

# windows = desktop.windows()

# # for window in windows:
# #     print(window.window_text())


# for window in windows:
#     print({
#         "title": window.window_text(),
#         "handle": window.handle,
#         "process_id": window.process_id(),
#         "class_name": window.class_name(),
#         "rectangle": str(window.rectangle())
#     })

# # we can identify the window using the title , and access it used the handle


# from pywinauto import Desktop

# desktop = Desktop(backend="uia")

# calculator = desktop.window(title="Calculator")

# calculator.print_control_identifiers(depth=10)
"""Dialog - 'Calculator'    (L50, T40, R468, B715)
['CalculatorDialog', 'Dialog', 'Calculator', 'CalculatorDialog0', 'CalculatorDialog1', 'Dialog0', 'Dialog1', 'Calculator0', 'Calculator1']
child_window(title="Calculator", control_type="Window")
   | 
   | Dialog - 'Calculator'    (L226, T41, R459, B81)
   | ['CalculatorDialog2', 'Dialog2', 'Calculator2']
   | child_window(title="Calculator", auto_id="TitleBar", control_type="Window")
   |    | 
   |    | Menu - 'System'    (L0, T0, R0, B0)
   |    | ['System', 'Menu', 'SystemMenu', 'System0', 'System1']
   |    | child_window(title="System", auto_id="SystemMenuBar", control_type="MenuBar")
   |    | 
   |    | Button - 'Minimize Calculator'    (L288, T41, R345, B81)
   |    | ['Minimize Calculator', 'Minimize CalculatorButton', 'Button', 'Button0', 'Button1']
   |    | child_window(title="Minimize Calculator", auto_id="Minimize", control_type="Button")
   |    | 
   |    | Button - 'Maximize Calculator'    (L345, T41, R402, B81)
   |    | ['Maximize Calculator', 'Maximize CalculatorButton', 'Button2']
   |    | child_window(title="Maximize Calculator", auto_id="Maximize", control_type="Button")
   |    | 
   |    | Button - 'Close Calculator'    (L402, T41, R459, B81)
   |    | ['Close Calculator', 'Button3', 'Close CalculatorButton']
   |    | child_window(title="Close Calculator", auto_id="Close", control_type="Button")
   | 
   | Dialog - 'Calculator'    (L59, T41, R459, B706)
   | ['CalculatorDialog3', 'Dialog3', 'Calculator3']
   | child_window(title="Calculator", control_type="Window")
   |    | 
   |    | Static - 'Calculator'    (L119, T51, R188, B71)
   |    | ['Calculator4', 'Static', 'CalculatorStatic', 'Static0', 'Static1']
   |    | child_window(title="Calculator", auto_id="AppName", control_type="Text")
   |    | 
   |    | Custom - ''    (L59, T81, R459, B706)
   |    | ['CalculatorCustom', 'Custom']
   |    | child_window(auto_id="NavView", control_type="Custom")
   | 
   | Pane - ''    (L59, T81, R459, B706)
   | ['CalculatorPane', 'Pane']"""
   
   
   
   
# from pywinauto import Desktop

# desktop = Desktop(backend="uia")
# calculator = desktop.window(title="Calculator")

# button = calculator.child_window(
#     auto_id="Maximize",
#     control_type="Button"
# )

# button.invoke(
"""TRYING TO MAXIMIZE THE CALC APP"""




# from pywinauto import Desktop
# calculator = Desktop(backend="uia").window(
#     title="Calculator"
# )

# actions = [
#     "clearButton",
#     "num7Button",
#     "multiplyButton",
#     "num8Button",
#     "equalButton"
# ]

# for action in actions:
#     calculator.child_window(
#         auto_id=action,
#         control_type="Button"
#     ).invoke()
    
    
"""TRYING TO PERFORM SOME CALC , AND IT WORKED"""



# from pywinauto import Desktop

# calculator = Desktop(backend="uia").window(
#     title="Calculator"
# )

# actions = [
#     "clearButton",
#     "num7Button",
#     "multiplyButton",
#     "num8Button",
#     "equalButton"
# ]

# for action in actions:
#     calculator.child_window(
#         auto_id=action,
#         control_type="Button"
#     ).invoke()

# result = calculator.child_window(
#     auto_id="CalculatorResults",
#     control_type="Text"
# ).window_text()

# print(result)

"""GOT AN ERROR that CE and C have different id"""

# from pywinauto import Desktop

# calculator = Desktop(backend="uia").window(
#     title="Calculator"
# )

# for button in calculator.descendants(control_type="Button"):
#     print(
#         repr(button.window_text()),
#         repr(button.element_info.automation_id)
#     )

"""OK so dynamically calculater changes clear with clear entry"""

# from pywinauto import Desktop

# calculator = Desktop(backend="uia").window(
#     title="Calculator"
# )

# buttons = calculator.descendants(control_type="Button")

# for button in buttons:
#     if button.window_text() in ["Clear", "Clear entry"]:
#         print("Found:", button.window_text())
#         print("ID:", button.element_info.automation_id)

#         button.invoke()
#         break
# else:
#     print("No matching button found")


"""ONE THING I HAVE RELAISED THAT DYNAMIC APPLICATION STATE CHANGES THE WAY TO APPROACH THIS PROJECT"""

"""Trying to explore google chrome"""
# from pywinauto import Desktop
# from collections import Counter
# import time

# time.sleep(5)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# elements = chrome.descendants()

# counts = Counter(
#     element.element_info.control_type
#     for element in elements
# )

# for control_type, count in counts.most_common():
#     print(control_type, ":", count)

# print("Total elements:", len(elements))


"""OK so google chrome lets us have the knowledge of certain webpages"""
# from pywinauto import Desktop
# import time

# time.sleep(5)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# document = chrome.child_window(
#     control_type="Document"
# )

# search = document.child_window(
#     title="Search",
#     control_type="Edit"
# )

# search.iface_value.SetValue("Artificial Intelligence")

# print(search.get_value())


"""damn we got the error :- pywinauto.findwindows.ElementNotFoundError: {'title': 'Search', 'control_type': 'Edit', 'top_level_only': False, 'parent': <uia_element_info.UIAElementInfo - 'Google', , None>, 'backend': 'uia'}"""

# from pywinauto import Desktop
# import time

# time.sleep(2)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# document = chrome.child_window(control_type="Document")

# textbox = None

# for element in document.descendants(control_type="Edit"):
#     name = element.element_info.name
#     if name == "Ask ChatGPT" and element.is_visible() and element.is_enabled():
#         textbox = element
#         break

# if textbox is None:
#     print("Textbox not found")
# else:
#     print("Found textbox:", textbox.element_info.name)
#     print("Visible:", textbox.is_visible())
#     print("Enabled:", textbox.is_enabled())

#     textbox.iface_value.SetValue("Hello, I am Big Boy!")
#     print("Current value:", textbox.iface_value.CurrentValue)

# """ok so it takes some time for the browser to render the text hence we need to put on a sleep"""


# expected = "Hello, I am Big Boy!"

# textbox.iface_value.SetValue(expected)

# start = time.monotonic()

# while time.monotonic() - start < 3:

#     if textbox.iface_value.CurrentValue == expected:
#         print("Success!")
#         print("Latency:", time.monotonic() - start)
#         break

#     time.sleep(0.05)

# else:
#     print("Verification timed out")

"""
Found textbox: Ask ChatGPT
Visible: True
Enabled: True
Current value: 

Success!
Latency: 0.09400000000096043
"""

# from pywinauto import Desktop
# import time

# time.sleep(2)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# document = chrome.child_window(control_type="Document")

# patterns = [
#     "invoke",
#     "value",
#     "text",
#     "scroll",
#     "scroll_item",
#     "selection",
#     "selection_item",
#     "toggle",
#     "expand_collapse",
#     "range_value"
# ]

# for element in document.descendants():

#     if not element.is_visible():
#         continue

#     name = element.element_info.name

#     if not name:
#         continue

#     supported = []

#     for pattern in patterns:
#         try:
#             getattr(element, f"iface_{pattern}")
#             supported.append(pattern)
#         except Exception:
#             continue

#     if supported:
#         print({
#             "name": name,
#             "type": element.element_info.control_type,
#             "actions": supported
#         })


"""TRYING TO UNDERSTAND THE COVERAGE OF HOW GOOGLE CHROME ACCESIBILITY"""

# from pywinauto import Desktop
# import time

# time.sleep(2)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# documents = chrome.descendants(control_type="Document")

# print("Total documents:", len(documents))

# for document in documents:

#     elements = document.descendants()

#     names = [
#         element.element_info.name
#         for element in elements
#     ]

#     print({
#         "document": document.element_info.name,
#         "visible": document.is_visible(),
#         "total_elements": len(elements),
#         "example_text_found": any(
#             "Example Domain" in name
#             for name in names
#         )
#     })

"""Can we access the tabs which are active but not opened in chrome"""
# from pywinauto import Desktop
# import win32gui
# import time

# time.sleep(2)

# foreground = win32gui.GetForegroundWindow()

# print("Foreground:", win32gui.GetWindowText(foreground))

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*"
# )

# documents = chrome.descendants(control_type="Document")

# for document in documents:
#     print({
#         "document": document.element_info.name,
#         "visible": document.is_visible(),
#         "elements": len(document.descendants())
#     })



# from pywinauto import Desktop
# import time

# time.sleep(2)

# chrome = Desktop(backend="uia").window(
#     title_re=".*Google Chrome.*",
#     visible_only=False
# )

# print("Minimized:", chrome.is_minimized())

# documents = chrome.descendants(control_type="Document")

# print("Total documents:", len(documents))

# for document in documents:
#     print({
#         "document": document.element_info.name,
#         "visible": document.is_visible(),
#         "elements": len(document.descendants())
#     })



# from pywinauto import Desktop
# import time

# time.sleep(2)

# desktop = Desktop(backend="uia")

# windows = desktop.windows(
#     title_re=".*Google Chrome.*",
#     visible_only=False
# )

# print("Chrome windows:", len(windows))

# for window in windows:

#     print("\nWindow:", window.window_text())
#     print("Handle:", window.handle)
#     print("Minimized:", window.is_minimized())

#     documents = window.descendants(control_type="Document")

#     for document in documents:
#         print({
#             "document": document.element_info.name,
#             "elements": len(document.descendants())
#         })




"""TRYING FOR VS CODE"""



# from pywinauto import Desktop
# from collections import Counter
# import time

# time.sleep(2)

# vscode = Desktop(backend="uia").window(
#     title_re=".*Visual Studio Code.*"
# )

# elements = vscode.descendants()

# counts = Counter(
#     element.element_info.control_type
#     for element in elements
# )

# print("Total elements:", len(elements))

# for control_type, count in counts.most_common():
#     print(control_type, ":", count)

# print("\nInteractive elements:")

# for element in elements:
#     info = element.element_info

#     if info.control_type in [
#         "Button", "Edit", "TreeItem",
#         "TabItem", "Document", "MenuItem"
#     ]:
#         print({
#             "name": info.name,
#             "type": info.control_type,
#             "auto_id": info.automation_id
#         })


# from pywinauto import Desktop
# import time

# time.sleep(2)

# vscode = Desktop(backend="uia").window(
#     title_re=".*Visual Studio Code.*"
# )

# for element in vscode.descendants(control_type="Edit"):

#     if element.element_info.name == "explore.py":

#         try:
#             text = element.iface_text.DocumentRange.GetText(-1)

#             print("Characters:", len(text))
#             print("Content:\n", text[:1000])

#         except Exception as e:
#             print(type(e).__name__, str(e))

#         break
# else:
#     print("Editor not found")
    
"""ok so we can see the text in the file using this"""

# from pywinauto import Desktop
# from pathlib import Path
# import time

# time.sleep(2)

# vscode = Desktop(backend="uia").window(
#     title_re=".*Visual Studio Code.*"
# )

# actual_text = Path(__file__).read_text(encoding="utf-8-sig")

# for element in vscode.descendants(control_type="Edit"):

#     if element.element_info.name == "explore.py":

#         text = element.iface_text.DocumentRange.GetText(-1)

#         print("Actual characters:", len(actual_text))
#         print("Accessible characters:", len(text))
#         print("Coverage:", round(len(text) / len(actual_text) * 100, 2), "%")

#         print("First line:", text.splitlines()[0] if text else "")
#         print("Last line:", text.splitlines()[-1] if text else "")

#         break



# from pywinauto import Desktop
# import time

# time.sleep(2)

# explorer = Desktop(backend="uia").window(
#     class_name="CabinetWClass"
# )

# for element in explorer.descendants():
#     info = element.element_info

#     if info.name:
#         print({
#             "name": info.name,
#             "type": info.control_type,
#             "auto_id": info.automation_id
#         })

"""We can only retrieve a small part of the actual file"""

# import win32gui
# import win32process
# import time

# time.sleep(2)

# hwnd = win32gui.GetForegroundWindow()
# _, pid = win32process.GetWindowThreadProcessId(hwnd)

# print({
#     "title": win32gui.GetWindowText(hwnd),
#     "class": win32gui.GetClassName(hwnd),
#     "handle": hwnd,
#     "process_id": pid,
#     "visible": win32gui.IsWindowVisible(hwnd)
# })


# import subprocess
# import win32gui
# import time

# subprocess.Popen(["explorer.exe"])

# time.sleep(2)

# def callback(hwnd, _):
#     if win32gui.GetClassName(hwnd) in [
#         "CabinetWClass", "ExploreWClass"
#     ]:
#         print({
#             "title": win32gui.GetWindowText(hwnd),
#             "class": win32gui.GetClassName(hwnd),
#             "handle": hwnd,
#             "visible": win32gui.IsWindowVisible(hwnd)
#         })

# win32gui.EnumWindows(callback, None)

# from pywinauto import Desktop
# import time

# time.sleep(2)

# explorer = Desktop(backend="uia").window(
#     handle=263282
# )

# for element in explorer.descendants():
#     info = element.element_info

#     if info.name:
#         print({
#             "name": info.name,
#             "type": info.control_type,
#             "auto_id": info.automation_id
#         })
        
        
        
"""PUTTING THIS ON HOLD"""