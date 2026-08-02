import argparse
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from agent import DEFAULT_MODEL, AgentError, select_blocked_tool
from schemas import SchemaError, Task, validate_task_headers


def main() -> None:
    parser = argparse.ArgumentParser(description="List blocked project tasks.")
    commands = parser.add_subparsers(dest="command", required=True)
    blocked_command = commands.add_parser("blocked", help="List blocked tasks directly")
    blocked_command.add_argument("workbook", type=Path, help="Path to the .xlsx tracker")
    ask_command = commands.add_parser("ask", help="Ask about blockers in natural language")
    ask_command.add_argument("workbook", type=Path, help="Path to the .xlsx tracker")
    ask_command.add_argument("question", help="Question about the tracker")
    ask_command.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model to use")
    args = parser.parse_args()
    path = args.workbook
    if path.suffix.lower() != ".xlsx":
        parser.error("Expected an .xlsx workbook.")

    if args.command == "ask":
        if not args.question.strip():
            parser.error("Enter a question about blocked tasks.")
        try:
            selected = select_blocked_tool(args.question, args.model)
        except AgentError as exc:
            parser.exit(1, f"BriefBot: {exc}\n")
        if not selected:
            print("I can list blocked tasks from this tracker. Try asking what is holding up the project.")
            return

    try:
        with path.open("rb") as source:
            workbook = load_workbook(source, read_only=True, data_only=True)
            try:
                blocked = read_blocked_tasks(workbook.worksheets[0])
            finally:
                workbook.close()
    except SchemaError as exc:
        parser.error(str(exc))
    except FileNotFoundError:
        parser.error(f"Workbook not found: {path}")
    except (OSError, BadZipFile, InvalidFileException, ParseError, KeyError, IndexError):
        parser.error(f"Could not read Excel workbook: {path}")

    if not blocked:
        print("No blocked tasks found.")
        return

    for task in blocked:
        print(f"{task.task_id} | {task.task_name} | {task.owner} | {task.due_date or 'No due date'}")


def read_blocked_tasks(sheet) -> list[Task]:
    rows = sheet.iter_rows(values_only=True)
    columns = validate_task_headers(next(rows, ()))
    blocked = []
    for number, row in enumerate(rows, start=2):
        values = {field: row[index] for field, index in columns.items()}
        if all(value is None for value in values.values()):
            continue
        task = Task.from_row(values, number)
        if task.status == "Blocked":
            blocked.append(task)
    return blocked


if __name__ == "__main__":
    main()
