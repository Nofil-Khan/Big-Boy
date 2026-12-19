# tools/chrome.py

import os
import re
import shutil
import subprocess
import time
import winreg
from urllib.parse import urlparse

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


# ---------------------------------------------------------------
# Opening websites
# ---------------------------------------------------------------

# Known sites. "titles" are lowercase words that usually appear in a tab
# title. They only decide which tabs are tried FIRST: every candidate is
# then checked against its real address, so a YouTube video titled
# "How to use ChatGPT" is not mistaken for ChatGPT itself.
SITES = {
    "chatgpt": {
        "url": "https://chatgpt.com",
        "domains": ["chatgpt.com"],
        "titles": ["chatgpt"],
    },
    "claude": {
        "url": "https://claude.ai",
        "domains": ["claude.ai"],
        "titles": ["claude"],
    },
    "youtube": {
        "url": "https://www.youtube.com",
        "domains": ["youtube.com"],
        "titles": ["youtube"],
    },
    "gmail": {
        "url": "https://mail.google.com",
        "domains": ["mail.google.com"],
        "titles": ["gmail"],
    },
    "leetcode": {
        "url": "https://leetcode.com",
        "domains": ["leetcode.com"],
        "titles": ["leetcode"],
    },
    "github": {
        "url": "https://github.com",
        "domains": ["github.com"],
        "titles": ["github"],
    },
}

HOST_PATTERN = re.compile(
    r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$"
)


def _resolve_site(site):
    """
    Turn a site name or web address into a target dict:
    {"url": ..., "domains": [...], "titles": [...]}.
    Returns (target, None) or (None, error message).
    """

    text = site.strip() if isinstance(site, str) else ""

    if not text:
        return None, "No site was given."

    if len(text) > 2000 or re.search(r"\s", text):
        return None, f"'{text[:60]}' is not a valid site name or web address."

    known = SITES.get(text.lower())

    if known:
        return known, None

    candidate = text if "://" in text else "https://" + text
    parsed = urlparse(candidate)

    if parsed.scheme not in ("http", "https"):
        return None, "Refusing: only http and https addresses can be opened."

    host = (parsed.hostname or "").lower()

    if "@" in parsed.netloc or not HOST_PATTERN.match(host):
        return None, (
            f"'{text[:60]}' is not a known site name or web address."
        )

    core = host[4:] if host.startswith("www.") else host

    return {
        "url": candidate,
        "domains": [core],
        "titles": [core.split(".")[0]],
    }, None


def _url_matches(url, domains):
    """True if the address belongs to one of the domains (or a subdomain)."""

    if not url:
        return False

    if "://" not in url:
        url = "https://" + url

    host = (urlparse(url).hostname or "").lower()

    return any(host == d or host.endswith("." + d) for d in domains)


def _read_active_url(hwnd):
    """Full address of the active tab in a window, or None if unreadable."""

    try:
        window = Desktop(backend="uia").window(handle=hwnd)
        document = _active_document(window, timeout=1.5)

        if document is None:
            return None

        return document.iface_value.CurrentValue or None

    except Exception:
        return None


def _find_chrome():
    key_path = (
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
    )

    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(root, key_path) as key:
                path, _ = winreg.QueryValueEx(key, None)

                if os.path.exists(path):
                    return path
        except OSError:
            pass

    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(variable)

        if base:
            path = os.path.join(
                base, "Google", "Chrome", "Application", "chrome.exe"
            )

            if os.path.exists(path):
                return path

    return shutil.which("chrome")


def open_site(site: str) -> str:
    """
    Open a website in Chrome. If a tab for that site is already open,
    switch to it; otherwise open the site in a new tab.

    Args:
        site: A site name such as "chatgpt", "claude", "youtube",
            "gmail", "leetcode" or "github", or a web address such
            as "reddit.com".
    """

    target, error = _resolve_site(site)

    if error:
        return error

    tabs = [t for t in list_chrome_tabs() if t["kind"] != "error"]

    def title_hit(entry):
        title = entry["title"].lower()
        return any(word in title for word in target["titles"])

    # Tabs whose title looks right go first, the active one before the
    # rest. All other visible tabs are only tried by their address.
    by_title = sorted(
        (t for t in tabs if title_hit(t)),
        key=lambda t: not t.get("active")
    )

    by_address = [
        t for t in tabs
        if not title_hit(t)
        and t["kind"] == "browser_tab"
        and not t["hidden"]
    ]

    originals = {
        t["window_id"]: t for t in tabs
        if t["kind"] == "browser_tab" and t.get("active")
    }

    touched = set()
    match = None

    for entry in by_title + by_address:
        result = switch_tab(entry["tab_id"])

        if not _switch_succeeded(result):
            continue

        touched.add(entry["window_id"])
        url = _read_active_url(entry["window_id"])

        if url is None:
            # Address unreadable: trust the title, but only for title hits.
            accepted = title_hit(entry)
        else:
            accepted = _url_matches(url, target["domains"])

        if accepted:
            match = entry
            break

    # Put back the tabs the search moved, except in the window that matched.
    keep = match["window_id"] if match else None
    others = [h for h in touched if h != keep and h in originals]

    for hwnd in others:
        switch_tab(originals[hwnd]["tab_id"])

    if match:
        if others:
            switch_tab(match["tab_id"])  # bring the matching window back up

        return f"Switched to the open tab: {match['title']}"

    # Nothing open for this site: open a new tab.
    chrome = _find_chrome()

    if chrome is None:
        return "Could not find Chrome on this computer."

    before = {(t["window_id"], t["title"]) for t in tabs}

    # The URL always starts with http:// or https://, and is passed as a
    # list item (no shell), so it cannot be read as a Chrome option.
    subprocess.Popen([chrome, target["url"]])

    opened = None
    deadline = time.time() + 10

    while time.time() < deadline:
        time.sleep(0.3)

        current = [t for t in list_chrome_tabs() if t["kind"] != "error"]

        opened = next(
            (
                t for t in current
                if t.get("active")
                and (t["window_id"], t["title"]) not in before
            ),
            None
        )

        if opened:
            break

    if opened is None:
        return "Asked Chrome to open the site, but no new tab appeared."

    if win32gui.GetForegroundWindow() != opened["window_id"]:
        switch_window(opened["window_id"])

    return f"Opened a new tab: {opened['title']}"