import json
from http.client import HTTPConnection, HTTPException

from schemas import BLOCKED_TOOL_NAME, SchemaError, validate_tool_calls

DEFAULT_MODEL = "qwen3:1.7b"
BLOCKED_TOOL = {
    "type": "function",
    "function": {
        "name": BLOCKED_TOOL_NAME,
        "description": "List tasks marked Blocked in the selected Excel tracker.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
}


class AgentError(Exception):
    """Ollama could not return a usable tool decision."""


def select_blocked_tool(question: str, model: str) -> bool:
    message = chat(
        {
            "model": model,
            "stream": False,
            "options": {"temperature": 0},
            "tools": [BLOCKED_TOOL],
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are BriefBot, a project tracker assistant. "
                        "Call get_blocked_tasks when asked to list blocked tasks "
                        "or find what is holding up the project. The tracker is "
                        "already selected, and the tool takes no arguments. "
                        "For other requests, decline without calling a tool."
                    ),
                },
                {"role": "user", "content": question},
            ],
        }
    )
    try:
        return validate_tool_calls(message)
    except SchemaError as exc:
        raise AgentError(str(exc)) from exc


def chat(payload: dict) -> dict:
    connection = HTTPConnection("127.0.0.1", 11434, timeout=30)
    try:
        connection.request(
            "POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"}
        )
        response = connection.getresponse()
        if response.status == 404:
            raise AgentError(f"Model unavailable. Run: ollama pull {payload['model']}")
        if response.status != 200:
            raise AgentError(f"Ollama returned HTTP {response.status}. Use a tool-capable model.")
        data = json.loads(response.read())
    except TimeoutError as exc:
        raise AgentError("Ollama timed out. Try again.") from exc
    except (OSError, HTTPException) as exc:
        raise AgentError("Could not connect to local Ollama. Start Ollama and try again.") from exc
    except (ValueError, UnicodeError) as exc:
        raise AgentError("Ollama returned an invalid response.") from exc
    finally:
        connection.close()

    if not isinstance(data, dict) or not isinstance(data.get("message"), dict):
        raise AgentError("Ollama returned an invalid response.")
    return data["message"]
