import time
import win32con
import win32gui
import win32process
import psutil
from pywinauto import Application


def get_active_window() -> dict:
    """
    Get information about the currently active Windows application.
    """

    hwnd = win32gui.GetForegroundWindow()

    if not hwnd:
        return {"error": "Could not identify the active window."}

    title = win32gui.GetWindowText(hwnd)

    _, pid = win32process.GetWindowThreadProcessId(hwnd)

    try:
        process = psutil.Process(pid)

        return {
            "window_title": title,
            "process_name": process.name(),
            "process_id": pid
        }

    except psutil.Error:
        return {
            "window_title": title,
            "process_name": "Unknown",
            "process_id": pid
        }

def switch_application(app_name: str) -> str:
    """
    Bring an already running application to the foreground.

    Use when the user asks to:
    - Switch to Chrome
    - Bring Notepad to front
    - Focus VS Code
    - Go back to Calculator

    This function does NOT launch applications.
    """

    app_name = app_name.casefold().strip()

    if not app_name:
        return "Please provide an application name."

    matching_windows = []

    # Find all visible windows matching the requested application.
    def collect_windows(hwnd, _):

        if not win32gui.IsWindowVisible(hwnd):
            return

        title = win32gui.GetWindowText(hwnd)

        if not title:
            return

        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        try:
            process_name = psutil.Process(pid).name()

            if (
                app_name in title.casefold()
                or app_name in process_name.casefold()
                or app_name + ".exe" == process_name.casefold()
            ):
                matching_windows.append({
                    "hwnd": hwnd,
                    "title": title,
                    "process": process_name
                })

        except psutil.Error:
            pass

    win32gui.EnumWindows(collect_windows, None)

    # No matching application found.
    if not matching_windows:
        return (
            f"No running window found for '{app_name}'. "
            "The application may not be open."
        )

    # Prefer exact process-name matches.
    exact_matches = [
        window for window in matching_windows
        if window["process"].casefold() in (
            app_name,
            app_name + ".exe"
        )
    ]

    selected = exact_matches[0] if exact_matches else matching_windows[0]

    hwnd = selected["hwnd"]

    try:
        # Restore the window if minimized.
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        # Connect to the existing window using pywinauto.
        app = Application(backend="win32").connect(handle=hwnd)

        window = app.window(handle=hwnd)

        # Request foreground activation.
        window.set_focus()

        time.sleep(0.3)

        # Verify that Windows actually switched to it.
        active_hwnd = win32gui.GetForegroundWindow()

        if active_hwnd == hwnd:
            return f"Successfully switched to {selected['title']}."

        return (
            f"Found '{selected['title']}', but Windows "
            "prevented it from becoming the foreground window."
        )

    except Exception as error:

        return (
            f"Found '{selected['title']}', but activation failed. "
            f"Error: {error}"
        )
def list_open_windows() -> list:
    """
    List all visible, open application windows.

    Returns window ID, title and application name.
    """

    windows = []

    def collect_windows(hwnd, _):

        if not win32gui.IsWindowVisible(hwnd):
            return

        title = win32gui.GetWindowText(hwnd).strip()

        if not title:
            return

        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        try:
            process = psutil.Process(pid)

            windows.append({
                "window_id": hwnd,
                "title": title,
                "application": process.name()
            })

        except psutil.Error:
            pass

    win32gui.EnumWindows(collect_windows, None)

    return windows


def switch_window(window_id: int) -> str:
    """
    Activate a specific window using its discovered window ID.
    """

    if not isinstance(window_id, int) or isinstance(window_id, bool):
        return "Invalid window ID."

    if not win32gui.IsWindow(window_id):
        return "This window no longer exists."

    if not win32gui.IsWindowVisible(window_id):
        return "This window is not visible."

    try:
        if win32gui.IsIconic(window_id):
            win32gui.ShowWindow(window_id, win32con.SW_RESTORE)

        app = Application(backend="win32").connect(
            handle=window_id
        )

        window = app.window(handle=window_id)
        window.set_focus()

        time.sleep(0.3)

        if win32gui.GetForegroundWindow() == window_id:
            title = win32gui.GetWindowText(window_id)
            return f"Successfully switched to {title}."

        return "Windows prevented this window from becoming active."

    except Exception as error:
        return f"Could not activate window: {error}"
