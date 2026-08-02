from dataclasses import dataclass
from datetime import date, datetime

TASK_COLUMNS = ("task_id", "task_name", "owner", "status", "due_date")
TASK_STATUSES = ("Not Started", "In Progress", "Blocked", "Complete")
BLOCKED_TOOL_NAME = "get_blocked_tasks"


class SchemaError(ValueError):
    """Input does not match a BriefBot schema."""


def validate_task_headers(headers: tuple) -> dict[str, int]:
    columns = {}
    for field in TASK_COLUMNS:
        if headers.count(field) > 1:
            raise SchemaError(f"Duplicate required column: {field}")
        if field in headers:
            columns[field] = headers.index(field)
    missing = [field for field in TASK_COLUMNS if field not in columns]
    if missing:
        label = "column" if len(missing) == 1 else "columns"
        raise SchemaError(f"Missing required {label}: {', '.join(missing)}")
    return columns


@dataclass(frozen=True)
class Task:
    task_id: str
    task_name: str
    owner: str
    status: str
    due_date: date | None

    @classmethod
    def from_row(cls, row: dict[str, object], number: int) -> "Task":
        task_id = required_text(row["task_id"], "task_id", number)
        task_name = required_text(row["task_name"], "task_name", number)
        owner = required_text(row["owner"], "owner", number)
        status = required_text(row["status"], "status", number)
        if status not in TASK_STATUSES:
            raise SchemaError(f"Row {number}, status: expected one of {', '.join(TASK_STATUSES)}.")
        return cls(task_id, task_name, owner, status, parse_due_date(row["due_date"], number))


def required_text(value: object, field: str, row: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SchemaError(f"Row {row}, {field}: expected non-blank text.")
    return value


def parse_due_date(value: object, row: int) -> date | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            pass
        else:
            if parsed.isoformat() == value:
                return parsed
    raise SchemaError(f"Row {row}, due_date: expected an Excel date, YYYY-MM-DD, or a blank cell.")


def validate_tool_calls(message: dict) -> bool:
    """Accept either no call or one get_blocked_tasks call with empty arguments."""
    calls = message.get("tool_calls", [])
    if calls == []:
        return False
    if isinstance(calls, list) and len(calls) == 1 and isinstance(calls[0], dict):
        function = calls[0].get("function")
        if (
            isinstance(function, dict)
            and function.get("name") == BLOCKED_TOOL_NAME
            and function.get("arguments") == {}
        ):
            return True
    raise SchemaError("Ollama requested an unsupported tool call.")
