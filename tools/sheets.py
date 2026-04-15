import json

from googleapiclient.discovery import build

from auth import get_credentials

TOOL_DEFINITIONS = [
    {
        "name": "sheets_list",
        "description": "List Google Sheets spreadsheets in Drive.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional name search filter"},
                "max_results": {"type": "integer", "description": "Max files to return (default: 20)", "default": 20},
            },
        },
    },
    {
        "name": "sheets_read",
        "description": "Read data from a Google Sheets spreadsheet range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "spreadsheet_id": {"type": "string", "description": "The spreadsheet ID"},
                "range": {
                    "type": "string",
                    "description": "A1 notation range (e.g., 'Sheet1!A1:D10', 'A1:Z100'). Defaults to all data.",
                    "default": "A1:Z1000",
                },
            },
            "required": ["spreadsheet_id"],
        },
    },
    {
        "name": "sheets_write",
        "description": "Write data to a Google Sheets spreadsheet range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "spreadsheet_id": {"type": "string", "description": "The spreadsheet ID"},
                "range": {"type": "string", "description": "A1 notation range to write to (e.g., 'Sheet1!A1')"},
                "values": {
                    "type": "array",
                    "items": {"type": "array"},
                    "description": "2D array of values to write. Each inner array is a row.",
                },
            },
            "required": ["spreadsheet_id", "range", "values"],
        },
    },
    {
        "name": "sheets_create",
        "description": "Create a new Google Sheets spreadsheet.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Title of the new spreadsheet"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "sheets_get_info",
        "description": "Get metadata about a spreadsheet (sheet names, dimensions, etc.).",
        "input_schema": {
            "type": "object",
            "properties": {
                "spreadsheet_id": {"type": "string", "description": "The spreadsheet ID"},
            },
            "required": ["spreadsheet_id"],
        },
    },
    {
        "name": "sheets_append",
        "description": "Append rows to the end of a Google Sheet.",
        "input_schema": {
            "type": "object",
            "properties": {
                "spreadsheet_id": {"type": "string", "description": "The spreadsheet ID"},
                "range": {"type": "string", "description": "Sheet name or range to append to (e.g., 'Sheet1')"},
                "values": {
                    "type": "array",
                    "items": {"type": "array"},
                    "description": "2D array of values to append.",
                },
            },
            "required": ["spreadsheet_id", "range", "values"],
        },
    },
]


def _get_sheets_service():
    return build("sheets", "v4", credentials=get_credentials())


def _get_drive_service():
    return build("drive", "v3", credentials=get_credentials())


def execute(tool_name: str, tool_input: dict) -> str:
    try:
        if tool_name == "sheets_list":
            drive = _get_drive_service()
            q = "mimeType='application/vnd.google-apps.spreadsheet'"
            if tool_input.get("query"):
                q += f" and name contains '{tool_input['query']}'"
            result = drive.files().list(q=q, pageSize=tool_input.get("max_results", 20),
                                        fields="files(id, name, modifiedTime)").execute()
            files = result.get("files", [])
            if not files:
                return "No spreadsheets found."
            return json.dumps([{"id": f["id"], "name": f["name"], "modified": f.get("modifiedTime", "")}
                               for f in files], indent=2)

        elif tool_name == "sheets_read":
            sheets = _get_sheets_service()
            range_notation = tool_input.get("range", "A1:Z1000")
            result = sheets.spreadsheets().values().get(
                spreadsheetId=tool_input["spreadsheet_id"],
                range=range_notation,
            ).execute()
            values = result.get("values", [])
            if not values:
                return "No data found in the specified range."
            return json.dumps(values, indent=2)

        elif tool_name == "sheets_write":
            sheets = _get_sheets_service()
            sheets.spreadsheets().values().update(
                spreadsheetId=tool_input["spreadsheet_id"],
                range=tool_input["range"],
                valueInputOption="USER_ENTERED",
                body={"values": tool_input["values"]},
            ).execute()
            return f"Data written to {tool_input['range']} in spreadsheet {tool_input['spreadsheet_id']}"

        elif tool_name == "sheets_create":
            sheets = _get_sheets_service()
            spreadsheet = sheets.spreadsheets().create(
                body={"properties": {"title": tool_input["title"]}}
            ).execute()
            return f"Spreadsheet created: '{tool_input['title']}'\nID: {spreadsheet['spreadsheetId']}\nURL: {spreadsheet.get('spreadsheetUrl', '')}"

        elif tool_name == "sheets_get_info":
            sheets = _get_sheets_service()
            result = sheets.spreadsheets().get(spreadsheetId=tool_input["spreadsheet_id"]).execute()
            info = {
                "title": result["properties"]["title"],
                "spreadsheet_id": result["spreadsheetId"],
                "url": result.get("spreadsheetUrl", ""),
                "sheets": [
                    {
                        "title": s["properties"]["title"],
                        "sheet_id": s["properties"]["sheetId"],
                        "row_count": s["properties"]["gridProperties"]["rowCount"],
                        "col_count": s["properties"]["gridProperties"]["columnCount"],
                    }
                    for s in result.get("sheets", [])
                ],
            }
            return json.dumps(info, indent=2)

        elif tool_name == "sheets_append":
            sheets = _get_sheets_service()
            sheets.spreadsheets().values().append(
                spreadsheetId=tool_input["spreadsheet_id"],
                range=tool_input["range"],
                valueInputOption="USER_ENTERED",
                body={"values": tool_input["values"]},
            ).execute()
            return f"Rows appended to {tool_input['range']} in spreadsheet {tool_input['spreadsheet_id']}"

        return f"Unknown sheets tool: {tool_name}"

    except Exception as e:
        return f"Sheets error: {e}"
