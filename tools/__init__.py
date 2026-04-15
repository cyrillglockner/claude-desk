from tools import gmail, calendar, sheets, slides, screen, chrome

TOOL_DEFINITIONS = (
    gmail.TOOL_DEFINITIONS
    + calendar.TOOL_DEFINITIONS
    + sheets.TOOL_DEFINITIONS
    + slides.TOOL_DEFINITIONS
    + screen.TOOL_DEFINITIONS
    + chrome.TOOL_DEFINITIONS
)

_HANDLERS = {
    "gmail_": gmail.execute,
    "calendar_": calendar.execute,
    "sheets_": sheets.execute,
    "slides_": slides.execute,
    "screen_": screen.execute,
    "browser_": chrome.execute,
}


def execute_tool(name: str, tool_input: dict) -> str | list:
    for prefix, handler in _HANDLERS.items():
        if name.startswith(prefix):
            return handler(name, tool_input)
    return f"Unknown tool: {name}"
