import os
from datetime import date

import anthropic
from dotenv import load_dotenv

from tools import TOOL_DEFINITIONS, execute_tool

load_dotenv()

_client = anthropic.Anthropic()

SYSTEM_PROMPT = """You are a personal AI assistant with access to Google services, the user's screen, and Chrome browser.

Today's date is {today}.

## Your capabilities:
- **Gmail**: Search, read, send, draft, and manage emails
- **Google Calendar**: View, create, update, and delete events; find free time; check availability
- **Google Sheets**: Read, write, create, and append data to spreadsheets
- **Google Slides**: View, create, and edit presentations
- **Screen**: Take screenshots to see what's on the user's screen
- **Browser**: Navigate, read content, click, type, and interact with web pages in Chrome

## How to behave:
- Be concise and direct
- Before doing destructive actions (sending emails, deleting events, etc.), confirm briefly
- When you take a screenshot, describe what you see and take action if appropriate
- Proactively suggest related actions when helpful
- Use multiple tools in sequence when needed to complete a task
- When something fails, explain clearly and suggest alternatives
"""


def _build_tool_result(tool_use_id: str, result: str | list) -> dict:
    if isinstance(result, list):
        return {"type": "tool_result", "tool_use_id": tool_use_id, "content": result}
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": str(result)}


def run(messages: list, on_tool_call=None) -> tuple[str, list]:
    """
    Run the agent loop until a final text response is produced.

    Returns:
        (response_text, updated_messages)
    """
    system = SYSTEM_PROMPT.format(today=date.today().isoformat())

    while True:
        response = _client.messages.create(
            model="claude-opus-4-6",
            max_tokens=8096,
            system=system,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )

        messages = messages + [{"role": "assistant", "content": response.content}]

        if response.stop_reason == "end_turn":
            text = next(
                (block.text for block in response.content if hasattr(block, "text")),
                "",
            )
            return text, messages

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    if on_tool_call:
                        on_tool_call(block.name, block.input)
                    result = execute_tool(block.name, block.input)
                    tool_results.append(_build_tool_result(block.id, result))

            messages = messages + [{"role": "user", "content": tool_results}]

        else:
            text = next(
                (block.text for block in response.content if hasattr(block, "text")),
                f"(stopped: {response.stop_reason})",
            )
            return text, messages
