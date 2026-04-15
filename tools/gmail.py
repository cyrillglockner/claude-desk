import base64
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from googleapiclient.discovery import build

from auth import get_credentials

TOOL_DEFINITIONS = [
    {
        "name": "gmail_search",
        "description": "Search Gmail messages using Gmail search syntax. Returns a list of matching emails with subject, sender, date, and snippet.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Gmail search query. Examples: 'from:someone@email.com', 'subject:meeting', 'is:unread', 'after:2024/01/01'",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 10)",
                    "default": 10,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "gmail_read",
        "description": "Read the full content of a specific Gmail message by its ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message_id": {
                    "type": "string",
                    "description": "The Gmail message ID (obtained from gmail_search)",
                },
            },
            "required": ["message_id"],
        },
    },
    {
        "name": "gmail_send",
        "description": "Send an email via Gmail.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address"},
                "subject": {"type": "string", "description": "Email subject"},
                "body": {"type": "string", "description": "Email body (plain text or HTML)"},
                "cc": {"type": "string", "description": "CC email address (optional)"},
                "html": {"type": "boolean", "description": "Whether body is HTML (default: false)"},
            },
            "required": ["to", "subject", "body"],
        },
    },
    {
        "name": "gmail_draft",
        "description": "Create a draft email in Gmail without sending it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address"},
                "subject": {"type": "string", "description": "Email subject"},
                "body": {"type": "string", "description": "Email body"},
                "cc": {"type": "string", "description": "CC email address (optional)"},
            },
            "required": ["to", "subject", "body"],
        },
    },
    {
        "name": "gmail_list_labels",
        "description": "List all Gmail labels/folders.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "gmail_trash",
        "description": "Move a Gmail message to trash.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string", "description": "The Gmail message ID to trash"},
            },
            "required": ["message_id"],
        },
    },
    {
        "name": "gmail_mark_read",
        "description": "Mark a Gmail message as read.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message_id": {"type": "string", "description": "The Gmail message ID to mark as read"},
            },
            "required": ["message_id"],
        },
    },
]


def _get_service():
    return build("gmail", "v1", credentials=get_credentials())


def _decode_body(payload):
    """Extract plain text body from message payload."""
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    elif payload.get("mimeType") == "text/html":
        data = payload.get("body", {}).get("data", "")
        if data:
            return f"[HTML] {base64.urlsafe_b64decode(data).decode('utf-8', errors='replace')}"
    elif "parts" in payload:
        for part in payload["parts"]:
            text = _decode_body(part)
            if text:
                return text
    return ""


def execute(tool_name: str, tool_input: dict) -> str:
    try:
        service = _get_service()
        user_id = "me"

        if tool_name == "gmail_search":
            query = tool_input["query"]
            max_results = tool_input.get("max_results", 10)
            result = service.users().messages().list(userId=user_id, q=query, maxResults=max_results).execute()
            messages = result.get("messages", [])
            if not messages:
                return "No messages found."

            output = []
            for msg in messages:
                m = service.users().messages().get(userId=user_id, id=msg["id"], format="metadata",
                                                    metadataHeaders=["Subject", "From", "Date"]).execute()
                headers = {h["name"]: h["value"] for h in m.get("payload", {}).get("headers", [])}
                output.append({
                    "id": msg["id"],
                    "subject": headers.get("Subject", "(no subject)"),
                    "from": headers.get("From", ""),
                    "date": headers.get("Date", ""),
                    "snippet": m.get("snippet", ""),
                })
            return json.dumps(output, indent=2)

        elif tool_name == "gmail_read":
            message_id = tool_input["message_id"]
            m = service.users().messages().get(userId=user_id, id=message_id, format="full").execute()
            headers = {h["name"]: h["value"] for h in m.get("payload", {}).get("headers", [])}
            body = _decode_body(m.get("payload", {}))
            return json.dumps({
                "id": message_id,
                "subject": headers.get("Subject", "(no subject)"),
                "from": headers.get("From", ""),
                "to": headers.get("To", ""),
                "date": headers.get("Date", ""),
                "body": body[:5000] if body else "(no body)",
            }, indent=2)

        elif tool_name == "gmail_send":
            msg = MIMEMultipart() if tool_input.get("cc") else MIMEText(tool_input["body"], "html" if tool_input.get("html") else "plain")
            if tool_input.get("cc"):
                msg.attach(MIMEText(tool_input["body"], "html" if tool_input.get("html") else "plain"))
                msg["Cc"] = tool_input["cc"]
            msg["To"] = tool_input["to"]
            msg["Subject"] = tool_input["subject"]
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            service.users().messages().send(userId=user_id, body={"raw": raw}).execute()
            return f"Email sent to {tool_input['to']} with subject: {tool_input['subject']}"

        elif tool_name == "gmail_draft":
            msg = MIMEText(tool_input["body"])
            msg["To"] = tool_input["to"]
            msg["Subject"] = tool_input["subject"]
            if tool_input.get("cc"):
                msg["Cc"] = tool_input["cc"]
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            draft = service.users().drafts().create(userId=user_id, body={"message": {"raw": raw}}).execute()
            return f"Draft created with ID: {draft['id']}"

        elif tool_name == "gmail_list_labels":
            result = service.users().labels().list(userId=user_id).execute()
            labels = [{"id": l["id"], "name": l["name"]} for l in result.get("labels", [])]
            return json.dumps(labels, indent=2)

        elif tool_name == "gmail_trash":
            service.users().messages().trash(userId=user_id, id=tool_input["message_id"]).execute()
            return f"Message {tool_input['message_id']} moved to trash."

        elif tool_name == "gmail_mark_read":
            service.users().messages().modify(
                userId=user_id,
                id=tool_input["message_id"],
                body={"removeLabelIds": ["UNREAD"]},
            ).execute()
            return f"Message {tool_input['message_id']} marked as read."

        return f"Unknown Gmail tool: {tool_name}"

    except Exception as e:
        return f"Gmail error: {e}"
