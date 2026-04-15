# claude-desk

A personal AI assistant CLI that controls Google services and your browser. Powered by Claude — no MCP, no frameworks.

Google Workspace access (Gmail, Calendar, Sheets, Slides) is handled directly via the Google API Python Client and standard OAuth 2.0. No MCP server, no plugin, no middleware — just your credentials and the API.

## What it can do

- **Gmail** — search, read, send, draft, manage emails
- **Google Calendar** — view, create, update, delete events; find free time
- **Google Sheets** — read, write, create, append data
- **Google Slides** — view, create, edit presentations
- **Screen** — take screenshots to see what's on your screen
- **Chrome** — navigate, click, type, run JavaScript

Ask in plain English. Chain actions across services.

```
"What emails did I get today?"
"Schedule a 1h meeting with john@example.com tomorrow at 2pm"
"Read that email and add the event to my calendar"
"What's on my screen right now?"
"Open google.com and tell me what you see"
```

## Setup

### 1. Anthropic API key

Sign up at [console.anthropic.com](https://console.anthropic.com), create an API key.

```bash
cp .env.example .env
# Add your ANTHROPIC_API_KEY
```

### 2. Google API credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create or select a project
3. Enable these APIs: Gmail, Google Calendar, Google Sheets, Google Slides, Google Drive
4. Go to **Credentials → Create Credentials → OAuth client ID**
5. Choose **Desktop app**, download the JSON
6. Save it as `credentials.json` in this directory

On first run a browser window will open to authorize access. The token is stored at `~/.claude-desk/token.pickle` and reused on subsequent runs.

### 3. Install dependencies

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 4. Run

```bash
python main.py
```

## Commands

| Command | Action |
|---|---|
| `/help` | Show help |
| `/clear` | Reset conversation |
| `/quit` | Exit |

## Stack

- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) — `claude-opus-4-6`
- [Google API Python Client](https://github.com/googleapis/google-api-python-client)
- [Playwright](https://playwright.dev/python/) — browser control
- [Rich](https://github.com/Textualize/rich) — terminal UI
- No MCP, no LangChain, no frameworks
