import json

from googleapiclient.discovery import build

from auth import get_credentials

TOOL_DEFINITIONS = [
    {
        "name": "slides_list",
        "description": "List Google Slides presentations in Drive.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Optional name search filter"},
                "max_results": {"type": "integer", "description": "Max files to return (default: 20)", "default": 20},
            },
        },
    },
    {
        "name": "slides_get",
        "description": "Get the content and structure of a Google Slides presentation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "presentation_id": {"type": "string", "description": "The presentation ID"},
            },
            "required": ["presentation_id"],
        },
    },
    {
        "name": "slides_create",
        "description": "Create a new Google Slides presentation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Title of the new presentation"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "slides_add_text_slide",
        "description": "Add a new slide with a title and body text to a presentation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "presentation_id": {"type": "string", "description": "The presentation ID"},
                "title": {"type": "string", "description": "Slide title"},
                "body": {"type": "string", "description": "Slide body text"},
            },
            "required": ["presentation_id", "title", "body"],
        },
    },
    {
        "name": "slides_update_text",
        "description": "Replace text in a Google Slides presentation (find and replace).",
        "input_schema": {
            "type": "object",
            "properties": {
                "presentation_id": {"type": "string", "description": "The presentation ID"},
                "find": {"type": "string", "description": "Text to find"},
                "replace": {"type": "string", "description": "Text to replace with"},
            },
            "required": ["presentation_id", "find", "replace"],
        },
    },
]


def _get_slides_service():
    return build("slides", "v1", credentials=get_credentials())


def _get_drive_service():
    return build("drive", "v3", credentials=get_credentials())


def _extract_text_from_shape(shape):
    """Extract all text from a shape's text elements."""
    texts = []
    text_content = shape.get("text", {})
    for elem in text_content.get("textElements", []):
        run = elem.get("textRun")
        if run:
            texts.append(run.get("content", ""))
    return "".join(texts).strip()


def execute(tool_name: str, tool_input: dict) -> str:
    try:
        if tool_name == "slides_list":
            drive = _get_drive_service()
            q = "mimeType='application/vnd.google-apps.presentation'"
            if tool_input.get("query"):
                q += f" and name contains '{tool_input['query']}'"
            result = drive.files().list(q=q, pageSize=tool_input.get("max_results", 20),
                                        fields="files(id, name, modifiedTime)").execute()
            files = result.get("files", [])
            if not files:
                return "No presentations found."
            return json.dumps([{"id": f["id"], "name": f["name"], "modified": f.get("modifiedTime", "")}
                               for f in files], indent=2)

        elif tool_name == "slides_get":
            slides_svc = _get_slides_service()
            pres = slides_svc.presentations().get(presentationId=tool_input["presentation_id"]).execute()

            output = {
                "title": pres["title"],
                "presentation_id": pres["presentationId"],
                "slide_count": len(pres.get("slides", [])),
                "slides": [],
            }
            for i, slide in enumerate(pres.get("slides", []), 1):
                slide_info = {"slide_number": i, "slide_id": slide["objectId"], "content": []}
                for element in slide.get("pageElements", []):
                    shape = element.get("shape", {})
                    if shape:
                        text = _extract_text_from_shape(shape)
                        if text:
                            shape_type = shape.get("shapeType", "UNKNOWN")
                            slide_info["content"].append({"type": shape_type, "text": text})
                output["slides"].append(slide_info)
            return json.dumps(output, indent=2)

        elif tool_name == "slides_create":
            slides_svc = _get_slides_service()
            pres = slides_svc.presentations().create(
                body={"title": tool_input["title"]}
            ).execute()
            return f"Presentation created: '{tool_input['title']}'\nID: {pres['presentationId']}"

        elif tool_name == "slides_add_text_slide":
            slides_svc = _get_slides_service()
            pres_id = tool_input["presentation_id"]

            slide_id = f"slide_{pres_id[:8]}_{len(tool_input['title'])}"
            title_id = f"title_{slide_id}"
            body_id = f"body_{slide_id}"

            requests = [
                {"createSlide": {"objectId": slide_id, "slideLayoutReference": {"predefinedLayout": "TITLE_AND_BODY"}}},
                {"createShape": {
                    "objectId": title_id,
                    "shapeType": "TEXT_BOX",
                    "elementProperties": {
                        "pageObjectId": slide_id,
                        "size": {"height": {"magnitude": 1500000, "unit": "EMU"}, "width": {"magnitude": 6000000, "unit": "EMU"}},
                        "transform": {"scaleX": 1, "scaleY": 1, "translateX": 457200, "translateY": 274638, "unit": "EMU"},
                    },
                }},
                {"insertText": {"objectId": title_id, "text": tool_input["title"]}},
                {"createShape": {
                    "objectId": body_id,
                    "shapeType": "TEXT_BOX",
                    "elementProperties": {
                        "pageObjectId": slide_id,
                        "size": {"height": {"magnitude": 3500000, "unit": "EMU"}, "width": {"magnitude": 6000000, "unit": "EMU"}},
                        "transform": {"scaleX": 1, "scaleY": 1, "translateX": 457200, "translateY": 1600000, "unit": "EMU"},
                    },
                }},
                {"insertText": {"objectId": body_id, "text": tool_input["body"]}},
            ]
            slides_svc.presentations().batchUpdate(
                presentationId=pres_id,
                body={"requests": requests},
            ).execute()
            return f"Slide added to presentation {pres_id} with title: '{tool_input['title']}'"

        elif tool_name == "slides_update_text":
            slides_svc = _get_slides_service()
            requests = [{
                "replaceAllText": {
                    "containsText": {"text": tool_input["find"], "matchCase": True},
                    "replaceText": tool_input["replace"],
                }
            }]
            result = slides_svc.presentations().batchUpdate(
                presentationId=tool_input["presentation_id"],
                body={"requests": requests},
            ).execute()
            replacements = result.get("replies", [{}])[0].get("replaceAllText", {}).get("occurrencesChanged", 0)
            return f"Replaced {replacements} occurrence(s) of '{tool_input['find']}' with '{tool_input['replace']}'"

        return f"Unknown slides tool: {tool_name}"

    except Exception as e:
        return f"Slides error: {e}"
