
import json
import subprocess

from ollama import chat


MODEL = "qwen3.5:4b"

SYSTEM_PROMPT = """
You are a Windows desktop assistant.

Your job is to understand the user's instructions and use
the available tools to carry them out.

Rules:
- Use tools when the user requests an action.
- Never invent tools or their arguments.
- If you cannot perform an action, explain why.
- Do not claim an action succeeded unless the tool confirms it.
- Keep your responses concise.
"""


def open_application(app_name: str) -> str:
    """
    Open an installed Windows application.

    Args:
        app_name: The display name of the application.
    """

    # Get the installed applications from Windows.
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

    # Only accept an exact application name for now.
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


# Only these functions can be executed by the agent.
AVAILABLE_TOOLS = {
    "open_application": open_application
}


def run_agent(user_input: str):

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input}
    ]

    # Limit the number of tool-calling rounds.
    for _ in range(5):

        response = chat(
            model=MODEL,
            messages=messages,
            tools=[open_application],
            options={"temperature": 0}
        )

        messages.append(response.message)

        tool_calls = response.message.tool_calls

        if not tool_calls:
            print("\nBig Boy:", response.message.content)
            return

        for tool_call in tool_calls:

            name = tool_call.function.name
            arguments = tool_call.function.arguments

            print(f"\n[Tool requested: {name}]")
            print(f"[Arguments: {arguments}]")

            function = AVAILABLE_TOOLS.get(name)

            if function is None:
                result = "Error: This tool is not available."

            else:
                try:
                    result = function(**arguments)
                except (TypeError, ValueError) as error:
                    result = f"Invalid tool arguments: {error}"
                except Exception as error:
                    result = f"Tool execution failed: {error}"

            print("[Tool result]", result)

            messages.append({
                "role": "tool",
                "tool_name": name,
                "content": str(result)
            })

    print("\nBig Boy: I reached the maximum number of actions.")


if __name__ == "__main__":

    print("BIG BOY BRAIN")
    print("Type 'exit' to quit.\n")

    while True:
        command = input("You: ").strip()

        if command.lower() == "exit":
            break

        if command:
            run_agent(command)
