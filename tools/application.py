
import json
import subprocess


def open_application(app_name: str) -> str:
    """
    Launch an application.

    Use this when the user explicitly asks to:
    - Open Chrome
    - Launch Notepad
    - Start Calculator

    Do NOT use this when the user wants an existing
    application brought to the foreground.
    """

    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"
        ],
        capture_output=True,
        text=True,
        timeout=10
    )

    if result.returncode != 0:
        return "Could not retrieve installed applications."

    try:
        apps = json.loads(result.stdout)
    except json.JSONDecodeError:
        return "Could not read the installed application list."

    if isinstance(apps, dict):
        apps = [apps]

    matches = [
        app for app in apps
        if app["Name"].casefold() == app_name.casefold()
    ]

    if not matches:
        return f"Application '{app_name}' was not found."

    if len(matches) > 1:
        return f"Multiple applications named '{app_name}' were found."

    app_id = matches[0]["AppID"]

    if not app_id:
        return f"No launch identifier found for {app_name}."

    try:
        subprocess.Popen(
            ["explorer.exe", f"shell:AppsFolder\\{app_id}"]
        )
        return f"Windows received the request to open {app_name}."

    except OSError as error:
        return f"Could not launch {app_name}: {error}"
