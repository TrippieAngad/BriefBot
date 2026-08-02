# BriefBot

BriefBot is a local AI agent that answers one kind of project question: which tasks are blocked?

## Setup

From the project root, create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Ask BriefBot

Start [Ollama](https://ollama.com/) and download the default model. If you use the Ollama desktop app, open it to start the server. Otherwise, run `ollama serve` in a separate terminal.

```bash
ollama pull qwen3:1.7b
python briefbot.py ask data/project_tasks.xlsx "What's holding up the project?"
```

Ollama receives the question and a description of the `get_blocked_tasks` tool. If the model requests that tool, Python reads the workbook you selected and prints matching rows. The workbook contents stay in the Python process. Use `--model NAME` with another installed, tool-capable model if needed.

## List blocked tasks directly

```bash
python briefbot.py blocked data/project_tasks.xlsx
```

The direct command works without Ollama. Both demo commands print the blocked task from the sample tracker:

```text
WD-001 | Review homepage copy | Maya | 2026-11-30
```

To use your own `.xlsx` tracker, put `task_id`, `task_name`, `owner`, `status`, and `due_date` in the first row of the first worksheet. The columns can appear in any order. BriefBot prints rows where `status` is exactly `Blocked`. A blank deadline displays as `No due date`. BriefBot opens the workbook in read-only mode.

Required headers must appear exactly once. Task IDs, names, and owners must be non-blank text. Status must be `Not Started`, `In Progress`, `Blocked`, or `Complete`. Deadlines accept Excel dates, `YYYY-MM-DD` text, or blank cells. Extra columns and rows with all five task fields empty are ignored. BriefBot reports the Excel row number and field for invalid values.

The agent accepts at most one tool call. The only available tool is `get_blocked_tasks`, which takes an empty arguments object.

## Run the tests

```bash
python -m unittest discover -s tests -v
```
