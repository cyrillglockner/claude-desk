import base64
import json
from typing import Optional

# Playwright browser is managed as a lazy singleton
_playwright = None
_browser = None
_page = None


TOOL_DEFINITIONS = [
    {
        "name": "browser_navigate",
        "description": "Navigate the Chrome browser to a URL.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The URL to navigate to"},
                "wait_for": {
                    "type": "string",
                    "description": "What to wait for after navigation: 'load' (default), 'networkidle', 'domcontentloaded'",
                    "default": "load",
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "browser_get_content",
        "description": "Get the text content of the current browser page.",
        "input_schema": {
            "type": "object",
            "properties": {
                "selector": {
                    "type": "string",
                    "description": "Optional CSS selector to get content from a specific element. If omitted, returns full page text.",
                },
                "max_length": {
                    "type": "integer",
                    "description": "Max characters to return (default: 5000)",
                    "default": 5000,
                },
            },
        },
    },
    {
        "name": "browser_screenshot",
        "description": "Take a screenshot of the current browser page.",
        "input_schema": {
            "type": "object",
            "properties": {
                "full_page": {
                    "type": "boolean",
                    "description": "Capture full scrollable page (default: false, captures visible viewport only)",
                    "default": False,
                },
            },
        },
    },
    {
        "name": "browser_click",
        "description": "Click an element on the current browser page.",
        "input_schema": {
            "type": "object",
            "properties": {
                "selector": {"type": "string", "description": "CSS selector or text to click (e.g., 'button#submit', 'text=Sign In')"},
            },
            "required": ["selector"],
        },
    },
    {
        "name": "browser_type",
        "description": "Type text into an input field on the current browser page.",
        "input_schema": {
            "type": "object",
            "properties": {
                "selector": {"type": "string", "description": "CSS selector for the input field"},
                "text": {"type": "string", "description": "Text to type"},
                "clear_first": {
                    "type": "boolean",
                    "description": "Clear the field before typing (default: true)",
                    "default": True,
                },
            },
            "required": ["selector", "text"],
        },
    },
    {
        "name": "browser_evaluate",
        "description": "Execute JavaScript in the current browser page and return the result.",
        "input_schema": {
            "type": "object",
            "properties": {
                "script": {"type": "string", "description": "JavaScript code to execute. Return a value to see it."},
            },
            "required": ["script"],
        },
    },
    {
        "name": "browser_get_url",
        "description": "Get the current URL of the browser.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "browser_close",
        "description": "Close the browser.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
]


def _get_page():
    global _playwright, _browser, _page
    if _page is None or _page.is_closed():
        from playwright.sync_api import sync_playwright
        _playwright = sync_playwright().start()
        _browser = _playwright.chromium.launch(headless=False, args=["--no-sandbox"])
        _page = _browser.new_page()
    return _page


def execute(tool_name: str, tool_input: dict) -> str | list:
    global _playwright, _browser, _page

    try:
        if tool_name == "browser_navigate":
            page = _get_page()
            wait_for = tool_input.get("wait_for", "load")
            page.goto(tool_input["url"], wait_until=wait_for, timeout=30000)
            return f"Navigated to: {page.url}\nTitle: {page.title()}"

        elif tool_name == "browser_get_content":
            page = _get_page()
            selector = tool_input.get("selector")
            max_len = tool_input.get("max_length", 5000)
            if selector:
                element = page.query_selector(selector)
                text = element.inner_text() if element else f"Element not found: {selector}"
            else:
                text = page.inner_text("body")
            return text[:max_len] if text else "(empty page)"

        elif tool_name == "browser_screenshot":
            page = _get_page()
            data = page.screenshot(full_page=tool_input.get("full_page", False))
            encoded = base64.standard_b64encode(data).decode("utf-8")
            return [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": "image/png", "data": encoded},
                },
                {"type": "text", "text": f"Browser screenshot of: {page.url}"},
            ]

        elif tool_name == "browser_click":
            page = _get_page()
            selector = tool_input["selector"]
            if selector.startswith("text="):
                page.get_by_text(selector[5:]).first.click()
            else:
                page.click(selector)
            return f"Clicked: {selector}"

        elif tool_name == "browser_type":
            page = _get_page()
            selector = tool_input["selector"]
            text = tool_input["text"]
            if tool_input.get("clear_first", True):
                page.fill(selector, text)
            else:
                page.type(selector, text)
            return f"Typed into {selector}"

        elif tool_name == "browser_evaluate":
            page = _get_page()
            result = page.evaluate(tool_input["script"])
            return json.dumps(result, indent=2) if result is not None else "(no return value)"

        elif tool_name == "browser_get_url":
            page = _get_page()
            return page.url

        elif tool_name == "browser_close":
            if _page:
                _page.close()
                _page = None
            if _browser:
                _browser.close()
                _browser = None
            if _playwright:
                _playwright.stop()
                _playwright = None
            return "Browser closed."

        return f"Unknown browser tool: {tool_name}"

    except Exception as e:
        return f"Browser error: {e}"
