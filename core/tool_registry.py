from tools.chrome import list_chrome_tabs, switch_tab, type_text, open_site
from tools.application import open_application
from tools.windows import (
    get_active_window,
    switch_application,
    list_open_windows,
    switch_window
)

class ToolRegistry:

    def __init__(self):

        self.tools = {
            "open_application": open_application,
            "get_active_window": get_active_window,
            "switch_application": switch_application,
            "list_open_windows": list_open_windows,
            "switch_window": switch_window,
            "list_chrome_tabs": list_chrome_tabs,
            "switch_tab": switch_tab,
            "type_text": type_text,
            "open_site": open_site
        }

    def get_tools(self):
        hidden = {"list_open_windows", "list_chrome_tabs"}

        return [
            function
            for name, function in self.tools.items()
            if name not in hidden
        ]

    def execute(self, tool_name: str, arguments: dict):

        function = self.tools.get(tool_name)

        if function is None:
            return f"Unknown tool: {tool_name}"

        try:
            return function(**arguments)

        except (TypeError, ValueError) as error:
            return f"Invalid tool arguments: {error}"

        except Exception as error:
            return f"Tool execution failed: {error}"
