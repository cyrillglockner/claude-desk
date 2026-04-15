import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule

import agent

console = Console()
messages = []

HELP_TEXT = """
**Commands:**
- `/help`    — Show this help
- `/clear`   — Clear conversation history
- `/quit`    — Exit

**What I can do:**
- Read and send Gmail
- Manage your Google Calendar
- Read and edit Google Sheets & Slides
- Take a screenshot of your screen
- Control Chrome browser

Just ask in plain English. Examples:
- "What emails did I get today?"
- "Schedule a 1h meeting with john@example.com tomorrow at 2pm"
- "What's on my screen right now?"
- "Open google.com and tell me what you see"
"""


def show_banner():
    console.print(Rule("[bold blue]claude-desk[/bold blue]", style="blue"))
    console.print("[dim]Type [bold]/help[/bold] for available commands or just ask me anything.[/dim]\n")


def on_tool_call(tool_name: str, tool_input: dict):
    args_preview = ", ".join(f"{k}={repr(v)[:40]}" for k, v in tool_input.items())
    console.print(f"  [dim]→ {tool_name}({args_preview})[/dim]")


def chat(user_input: str):
    global messages
    messages.append({"role": "user", "content": user_input})

    with console.status("[bold green]Thinking...[/bold green]", spinner="dots"):
        response_text, messages = agent.run(messages, on_tool_call=on_tool_call)

    console.print(
        Panel(
            Markdown(response_text),
            title="[bold green]claude-desk[/bold green]",
            border_style="green",
            padding=(1, 2),
        )
    )


def main():
    show_banner()

    while True:
        try:
            user_input = Prompt.ask("\n[bold blue]You[/bold blue]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye![/dim]")
            sys.exit(0)

        if not user_input:
            continue

        if user_input.lower() in ("/quit", "/exit", "quit", "exit"):
            console.print("[dim]Goodbye![/dim]")
            sys.exit(0)

        if user_input.lower() == "/clear":
            messages = []
            console.clear()
            show_banner()
            console.print("[dim]Conversation cleared.[/dim]")
            continue

        if user_input.lower() == "/help":
            console.print(Panel(Markdown(HELP_TEXT), title="Help", border_style="blue"))
            continue

        chat(user_input)


if __name__ == "__main__":
    main()
