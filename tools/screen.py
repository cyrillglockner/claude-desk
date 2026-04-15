import base64
import subprocess
import tempfile
import os

TOOL_DEFINITIONS = [
    {
        "name": "screen_capture",
        "description": "Take a screenshot of the current screen. Use this to see what the user is looking at, understand context from the screen, or verify the result of actions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "description": "Optional screen region to capture: 'full' (default), or coordinates as 'x,y,width,height'",
                    "default": "full",
                },
            },
        },
    },
]


def execute(tool_name: str, tool_input: dict) -> list:
    """Returns a list of content blocks (image + text) for the agent."""
    if tool_name == "screen_capture":
        return _capture(tool_input.get("region", "full"))
    return [{"type": "text", "text": f"Unknown screen tool: {tool_name}"}]


def _capture(region: str = "full") -> list:
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            path = f.name

        cmd = ["screencapture", "-x", path]

        if region != "full":
            try:
                x, y, w, h = map(int, region.split(","))
                cmd = ["screencapture", "-x", "-R", f"{x},{y},{w},{h}", path]
            except ValueError:
                pass

        subprocess.run(cmd, check=True, capture_output=True)

        with open(path, "rb") as f:
            data = base64.standard_b64encode(f.read()).decode("utf-8")

        os.unlink(path)

        return [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": data,
                },
            },
            {"type": "text", "text": "Screenshot captured successfully."},
        ]

    except Exception as e:
        return [{"type": "text", "text": f"Screenshot error: {e}"}]
