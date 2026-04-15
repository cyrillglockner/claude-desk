import json
from datetime import datetime, timezone

from googleapiclient.discovery import build

from auth import get_credentials

TOOL_DEFINITIONS = [
    {
        "name": "calendar_list_events",
        "description": "List calendar events within a time range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "time_min": {
                    "type": "string",
                    "description": "Start of range in ISO format (e.g., '2026-03-11T00:00:00'). Defaults to now.",
                },
                "time_max": {
                    "type": "string",
                    "description": "End of range in ISO format (e.g., '2026-03-18T23:59:59'). Defaults to 7 days from now.",
                },
                "calendar_id": {
                    "type": "string",
                    "description": "Calendar ID (default: 'primary')",
                    "default": "primary",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Max events to return (default: 20)",
                    "default": 20,
                },
                "query": {
                    "type": "string",
                    "description": "Free text search within events",
                },
            },
        },
    },
    {
        "name": "calendar_create_event",
        "description": "Create a new calendar event.",
        "input_schema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "Event title"},
                "start": {"type": "string", "description": "Start time in ISO format (e.g., '2026-03-15T14:00:00')"},
                "end": {"type": "string", "description": "End time in ISO format (e.g., '2026-03-15T15:00:00')"},
                "description": {"type": "string", "description": "Event description"},
                "location": {"type": "string", "description": "Event location"},
                "attendees": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of attendee email addresses",
                },
                "timezone": {
                    "type": "string",
                    "description": "Timezone (e.g., 'America/New_York'). Defaults to 'America/Montreal'",
                    "default": "America/Montreal",
                },
                "all_day": {
                    "type": "boolean",
                    "description": "Whether this is an all-day event. If true, use YYYY-MM-DD format for start/end.",
                },
            },
            "required": ["summary", "start", "end"],
        },
    },
    {
        "name": "calendar_update_event",
        "description": "Update an existing calendar event.",
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {"type": "string", "description": "The event ID to update"},
                "calendar_id": {"type": "string", "description": "Calendar ID (default: 'primary')", "default": "primary"},
                "summary": {"type": "string", "description": "New event title"},
                "start": {"type": "string", "description": "New start time in ISO format"},
                "end": {"type": "string", "description": "New end time in ISO format"},
                "description": {"type": "string", "description": "New event description"},
                "location": {"type": "string", "description": "New event location"},
            },
            "required": ["event_id"],
        },
    },
    {
        "name": "calendar_delete_event",
        "description": "Delete a calendar event.",
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {"type": "string", "description": "The event ID to delete"},
                "calendar_id": {"type": "string", "description": "Calendar ID (default: 'primary')", "default": "primary"},
            },
            "required": ["event_id"],
        },
    },
    {
        "name": "calendar_find_free_time",
        "description": "Find free time slots in the calendar.",
        "input_schema": {
            "type": "object",
            "properties": {
                "time_min": {"type": "string", "description": "Start of search range in ISO format"},
                "time_max": {"type": "string", "description": "End of search range in ISO format"},
                "min_duration_minutes": {
                    "type": "integer",
                    "description": "Minimum free slot duration in minutes (default: 30)",
                    "default": 30,
                },
            },
            "required": ["time_min", "time_max"],
        },
    },
    {
        "name": "calendar_list_calendars",
        "description": "List all available calendars.",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
]


def _get_service():
    return build("calendar", "v3", credentials=get_credentials())


def _to_rfc3339(dt_str: str, tz: str = "America/Montreal") -> str:
    """Ensure datetime string has timezone info."""
    if "Z" in dt_str or "+" in dt_str or (len(dt_str) > 19 and dt_str[19] in "+-"):
        return dt_str
    return dt_str + ":00" if len(dt_str) == 16 else dt_str


def execute(tool_name: str, tool_input: dict) -> str:
    try:
        service = _get_service()

        if tool_name == "calendar_list_events":
            now = datetime.now(timezone.utc).isoformat()
            time_min = tool_input.get("time_min", now)
            time_max = tool_input.get("time_max")
            calendar_id = tool_input.get("calendar_id", "primary")
            max_results = tool_input.get("max_results", 20)

            kwargs = dict(
                calendarId=calendar_id,
                timeMin=time_min if "Z" in time_min or "+" in time_min else time_min + "Z",
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime",
            )
            if time_max:
                kwargs["timeMax"] = time_max if "Z" in time_max or "+" in time_max else time_max + "Z"
            if tool_input.get("query"):
                kwargs["q"] = tool_input["query"]

            result = service.events().list(**kwargs).execute()
            events = result.get("items", [])
            if not events:
                return "No events found in the specified range."

            output = []
            for e in events:
                start = e.get("start", {})
                end = e.get("end", {})
                output.append({
                    "id": e["id"],
                    "summary": e.get("summary", "(no title)"),
                    "start": start.get("dateTime", start.get("date", "")),
                    "end": end.get("dateTime", end.get("date", "")),
                    "location": e.get("location", ""),
                    "description": e.get("description", "")[:200] if e.get("description") else "",
                    "attendees": [a["email"] for a in e.get("attendees", [])],
                })
            return json.dumps(output, indent=2)

        elif tool_name == "calendar_create_event":
            tz = tool_input.get("timezone", "America/Montreal")
            all_day = tool_input.get("all_day", False)

            if all_day:
                start = {"date": tool_input["start"][:10]}
                end = {"date": tool_input["end"][:10]}
            else:
                start = {"dateTime": tool_input["start"], "timeZone": tz}
                end = {"dateTime": tool_input["end"], "timeZone": tz}

            body = {
                "summary": tool_input["summary"],
                "start": start,
                "end": end,
            }
            if tool_input.get("description"):
                body["description"] = tool_input["description"]
            if tool_input.get("location"):
                body["location"] = tool_input["location"]
            if tool_input.get("attendees"):
                body["attendees"] = [{"email": e} for e in tool_input["attendees"]]

            event = service.events().insert(calendarId="primary", body=body).execute()
            return f"Event created: '{event['summary']}' (ID: {event['id']})\nLink: {event.get('htmlLink', '')}"

        elif tool_name == "calendar_update_event":
            event_id = tool_input["event_id"]
            calendar_id = tool_input.get("calendar_id", "primary")
            event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()

            if tool_input.get("summary"):
                event["summary"] = tool_input["summary"]
            if tool_input.get("description"):
                event["description"] = tool_input["description"]
            if tool_input.get("location"):
                event["location"] = tool_input["location"]
            if tool_input.get("start"):
                tz = event.get("start", {}).get("timeZone", "America/Montreal")
                event["start"] = {"dateTime": tool_input["start"], "timeZone": tz}
            if tool_input.get("end"):
                tz = event.get("end", {}).get("timeZone", "America/Montreal")
                event["end"] = {"dateTime": tool_input["end"], "timeZone": tz}

            updated = service.events().update(calendarId=calendar_id, eventId=event_id, body=event).execute()
            return f"Event updated: '{updated['summary']}'"

        elif tool_name == "calendar_delete_event":
            calendar_id = tool_input.get("calendar_id", "primary")
            service.events().delete(calendarId=calendar_id, eventId=tool_input["event_id"]).execute()
            return f"Event {tool_input['event_id']} deleted."

        elif tool_name == "calendar_find_free_time":
            time_min = tool_input["time_min"]
            time_max = tool_input["time_max"]
            min_dur = tool_input.get("min_duration_minutes", 30)

            body = {
                "timeMin": time_min if "Z" in time_min else time_min + "Z",
                "timeMax": time_max if "Z" in time_max else time_max + "Z",
                "items": [{"id": "primary"}],
            }
            result = service.freebusy().query(body=body).execute()
            busy = result.get("calendars", {}).get("primary", {}).get("busy", [])

            time_min_dt = datetime.fromisoformat(time_min.replace("Z", "+00:00"))
            time_max_dt = datetime.fromisoformat(time_max.replace("Z", "+00:00"))

            free_slots = []
            cursor = time_min_dt
            for b in busy:
                b_start = datetime.fromisoformat(b["start"].replace("Z", "+00:00"))
                b_end = datetime.fromisoformat(b["end"].replace("Z", "+00:00"))
                if (b_start - cursor).total_seconds() >= min_dur * 60:
                    free_slots.append({"start": cursor.isoformat(), "end": b_start.isoformat()})
                cursor = max(cursor, b_end)
            if (time_max_dt - cursor).total_seconds() >= min_dur * 60:
                free_slots.append({"start": cursor.isoformat(), "end": time_max_dt.isoformat()})

            return json.dumps(free_slots, indent=2) if free_slots else "No free slots found."

        elif tool_name == "calendar_list_calendars":
            result = service.calendarList().list().execute()
            cals = [{"id": c["id"], "name": c["summary"], "primary": c.get("primary", False)}
                    for c in result.get("items", [])]
            return json.dumps(cals, indent=2)

        return f"Unknown calendar tool: {tool_name}"

    except Exception as e:
        return f"Calendar error: {e}"
