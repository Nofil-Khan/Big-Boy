# tools/chrome.py

import re
import time

import psutil
import pyautogui
import win32gui
import win32process
from pywinauto import Desktop
from pywinauto.uia_defines import IUIA
from pywinauto.uia_element_info import UIAElementInfo

from tools.windows import switch_window

# Temporary IDs from the most recent snapshot.
# Real elements are re-found at action time, never stored (they go stale).
_snapshot = {}
_snapshot_time = 0.0

# A tab list older than this is treated as out of date.
SNAPSHOT_MAX_AGE_SECONDS = 60

GROUP_SUFFIX = re.compile(r" - Part of group (.+?)$")
STATE_SUFFIX = re.compile(r" - (Collapsed|Expanded)$")
HEADER = re.compile(r"^group (.+?) - \d+ tabs?,\s*(.*)$")


def _chrome_windows():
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


def _tab_strip(window):
    strips = window.descendants(class_name="TabStrip")
    return strips[0] if strips else None


def _is_selected(tab):
    try:
        return bool(tab.iface_selection_item.CurrentIsSelected)
    except Exception:
        return False


def _group_state(header):
    try:
        state = header.iface_expand_collapse.CurrentExpandCollapseState
        return "collapsed" if state == 0 else "expanded"
    except Exception:
        return "unknown"


def _parse_header(name):
    """
    ' group DSA/CP - 3 tabs, •  Title A, •  Title B - Collapsed'
    -> ('DSA/CP', ['Title A', 'Title B'])
    Returns (None, []) if the format is not what we expect.
    """
    text = STATE_SUFFIX.sub("", name.strip())
    match = HEADER.match(text)

    if not match:
        return None, []

    group, rest = match.groups()
    titles = [
        t.strip() for t in re.split(r",?\s*•", rest) if t.strip()
    ]

    return group, titles


def list_chrome_tabs() -> list:
    """
    Snapshot of every Chrome tab we can know about, including tabs
    hidden inside collapsed groups. Read-only: changes nothing.
    """
    global _snapshot, _snapshot_time

    desktop = Desktop(backend="uia")
    entries = []

    for hwnd, window_title in sorted(_chrome_windows()):
        try:
            window = desktop.window(handle=hwnd)
            strip = _tab_strip(window)

            if strip is None:
                entries.append({
                    "window_id": hwnd,
                    "kind": "app_window",
                    "title": window_title,
                    "group": None,
                    "hidden": False,
                    "active": None
                })
                continue

            for element in strip.descendants():
                info = element.element_info

                if info.class_name == "Tab":
                    name = info.name or ""
                    group = GROUP_SUFFIX.search(name)

                    entries.append({
                        "window_id": hwnd,
                        "kind": "browser_tab",
                        "title": GROUP_SUFFIX.sub("", name),
                        "group": group.group(1) if group else None,
                        "hidden": False,
                        "active": _is_selected(element)
                    })

                elif info.class_name == "TabGroupHeader":
                    if _group_state(element) != "collapsed":
                        continue

                    group, titles = _parse_header(info.name or "")

                    for title in titles:
                        entries.append({
                            "window_id": hwnd,
                            "kind": "browser_tab",
                            "title": title,
                            "group": group,
                            "hidden": True,
                            "active": False
                        })

        except Exception as error:
            entries.append({
                "window_id": hwnd,
                "kind": "error",
                "title": window_title,
                "error": str(error)
            })

    _snapshot = {}
    _snapshot_time = time.time()

    for number, entry in enumerate(entries, start=1):
        entry["tab_id"] = number
        _snapshot[number] = entry

    return entries


def _find_header(strip, group):
    for element in strip.descendants():
        info = element.element_info

        if info.class_name == "TabGroupHeader":
            parsed, _ = _parse_header(info.name or "")

            if parsed == group:
                return element

    return None


def _find_tab(strip, title):
    exact = []
    prefix = []

    for element in strip.descendants():
        info = element.element_info

        if info.class_name != "Tab":
            continue

        name = GROUP_SUFFIX.sub("", info.name or "")

        if name == title:
            exact.append(element)
        elif name.startswith(title):
            prefix.append(element)

    return exact or prefix


def _expand_group(window, group, timeout=2.0):
    """
    Expand a collapsed group by clicking its header.
    The UIA Expand() call is refused by Chrome, so a real click is used.
    Returns True once the header reports 'expanded'.
    """
    strip = _tab_strip(window)
    header = _find_header(strip, group) if strip else None

    if header is None:
        return False

    if _group_state(header) == "expanded":
        return True

    x, y = pyautogui.position()
    header.click_input()
    pyautogui.moveTo(x, y)

    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        strip = _tab_strip(window)
        header = _find_header(strip, group) if strip else None

        if header is not None and _group_state(header) == "expanded":
            time.sleep(0.2)
            return True

        time.sleep(0.05)

    return False


def switch_tab(tab_id: int) -> str:
    """
    Switch to a Chrome tab using its tab_id from the Chrome tab list.
    Expands a collapsed tab group if the tab is inside one.

    Args:
        tab_id: The tab_id exactly as shown in the current tab list.
    """

    if not isinstance(tab_id, int) or isinstance(tab_id, bool):
        return "Invalid tab ID."

    if time.time() - _snapshot_time > SNAPSHOT_MAX_AGE_SECONDS:
        return (
            "The tab list is out of date. "
            "Ask the user to repeat the request."
        )

    entry = _snapshot.get(tab_id)

    if entry is None:
        return "Unknown tab ID. The tab list may be out of date."

    hwnd = entry["window_id"]

    if not win32gui.IsWindow(hwnd):
        return "This Chrome window no longer exists."

    if entry["kind"] == "app_window":
        return switch_window(hwnd)

    if entry["kind"] != "browser_tab":
        return "This entry cannot be switched to."

    result = switch_window(hwnd)

    if win32gui.GetForegroundWindow() != hwnd:
        return f"Could not bring Chrome to the front: {result}"

    window = Desktop(backend="uia").window(handle=hwnd)

    if entry["hidden"]:
        if not _expand_group(window, entry["group"]):
            return f"Could not expand the group '{entry['group']}'."

    strip = _tab_strip(window)

    if strip is None:
        return "Could not find Chrome's tab strip."

    matches = _find_tab(strip, entry["title"])

    if not matches:
        return "Tab not found. It may have been closed or renamed."

    if len(matches) > 1:
        return "Several tabs share that title, so none was selected."

    tab = matches[0]
    tab.iface_selection_item.Select()
    time.sleep(0.2)

    if _is_selected(tab):
        return f"Switched to {entry['title']}."

    return "The tab did not become active."


CODE_EDITOR_MARKERS = ("monaco", "cm-content")


def _switch_succeeded(result: str) -> bool:
    """switch_tab returns plain messages; these are its two success forms."""
    return result.startswith(("Switched to", "Successfully switched"))


def _foreground_chrome_window():
    hwnd = win32gui.GetForegroundWindow()

    if not hwnd:
        return None

    _, pid = win32process.GetWindowThreadProcessId(hwnd)

    try:
        if psutil.Process(pid).name().lower() != "chrome.exe":
            return None
    except psutil.Error:
        return None

    return hwnd


def _active_document(window, timeout=2.0):
    """The page of the active tab. App windows have one page and no strip."""
    strip = _tab_strip(window)
    tab_name = None

    if strip is not None:
        for element in strip.descendants():
            if (
                element.element_info.class_name == "Tab"
                and _is_selected(element)
            ):
                tab_name = element.element_info.name or ""
                break

        if tab_name is None:
            return None

    start = time.perf_counter()

    while time.perf_counter() - start < timeout:
        try:
            documents = window.descendants(control_type="Document")

            if tab_name is not None:
                for document in documents:
                    name = document.element_info.name

                    if name and name in tab_name:
                        return document

            elif len(documents) == 1:
                return documents[0]
        except Exception:
            pass

        time.sleep(0.1)

    return None


def _is_writable(element):
    try:
        return not element.iface_value.CurrentIsReadOnly
    except Exception:
        return False


def _is_password(element):
    try:
        return bool(element.element_info.element.CurrentIsPassword)
    except Exception:
        return None  # unknown


def _read_value(element):
    try:
        return element.iface_value.CurrentValue or ""
    except Exception:
        return ""


def _find_fields(document):
    fields = []

    for kind in ("Edit", "ComboBox"):
        for element in document.descendants(control_type=kind):
            try:
                if (
                    element.is_visible()
                    and element.is_enabled()
                    and _is_writable(element)
                ):
                    fields.append(element)
            except Exception:
                continue

    return fields


def _focus_matches(field):
    """True if the focused element is the field or sits inside it."""
    focused = IUIA().iuia.GetFocusedElement()
    node = UIAElementInfo(focused)

    for _ in range(8):
        if node is None:
            return False

        if node == field.element_info:
            return True

        node = node.parent

    return False


def type_text(text: str, tab_id: int = 0, field_hint: str = "") -> str:
    """
    Type text at the end of a text field in Chrome. Never presses
    Enter or submits anything.

    Args:
        text: The plain, single-line text to type.
        tab_id: The tab to type in, exactly as shown in the Chrome tab
            list. The tool switches to it first. Use 0 only when
            Chrome is already in front.
        field_hint: Leave empty unless the user names the field,
            for example "search".
    """

    if not isinstance(text, str) or not text.strip():
        return "There is no text to type."

    if "\n" in text or "\r" in text:
        return "Refusing: multi-line text would press Enter."

    if not text.isascii():
        return "Refusing: only plain ASCII text can be typed for now."

    # Switch and type in one call, so a slow model call can't sit
    # between the two steps and let focus drift away from Chrome.
    if tab_id:
        result = switch_tab(tab_id)

        if not _switch_succeeded(result):
            return result

    hwnd = _foreground_chrome_window()

    if hwnd is None:
        return "Chrome is not the window in front. Switch to a Chrome tab first."

    window = Desktop(backend="uia").window(handle=hwnd)
    document = _active_document(window)

    if document is None:
        return "Could not find the page of the active tab."

    # An empty scan is not an answer, so retry before giving up.
    fields = []
    start = time.perf_counter()

    while time.perf_counter() - start < 3.0:
        fields = _find_fields(document)

        if fields:
            break

        time.sleep(0.2)

    all_fields = fields
    hint = field_hint.strip().lower()

    if hint:
        fields = [
            f for f in all_fields
            if hint in (f.element_info.name or "").lower()
        ]

        # Tell the model what exists, so it can correct a bad hint.
        if not fields and all_fields:
            names = [
                repr(f.element_info.name or f.element_info.class_name)
                for f in all_fields
            ]
            return (
                f"No text field matches '{field_hint}'. "
                f"Fields on this page: {', '.join(names)}."
            )

    if not fields:
        return "No visible text field found on this page."

    if len(fields) > 1:
        names = [repr(f.element_info.name) for f in fields]
        return (
            f"More than one text field matches: {', '.join(names)}. "
            "Nothing was typed."
        )

    field = fields[0]
    label = field.element_info.name or field.element_info.class_name
    class_name = field.element_info.class_name or ""

    if any(marker in class_name for marker in CODE_EDITOR_MARKERS):
        return (
            f"Refusing: '{label}' is a code editor, where typing "
            "would be auto-formatted."
        )

    if _is_password(field) is True:
        return "Refusing: this is a password field."

    field.set_focus()
    time.sleep(0.3)

    if win32gui.GetForegroundWindow() != hwnd:
        return "Chrome lost focus. Nothing was typed."

    if not _focus_matches(field):
        return f"Could not focus '{label}'. Nothing was typed."

    pyautogui.hotkey("ctrl", "end")
    pyautogui.write(text, interval=0.03)
    time.sleep(0.3)

    after = _read_value(field)

    if after.rstrip().endswith(text.strip()):
        return f"Typed into '{label}'."

    return f"Typed into '{label}', but could not confirm the text arrived."