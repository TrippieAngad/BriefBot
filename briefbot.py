import argparse

from openpyxl import load_workbook

#CLI arguments
parser = argparse.ArgumentParser(description="List blocked project tasks.")
parser.add_argument("command", choices=["blocked"])
parser.add_argument("workbook", help="Path to the Excel tracker")
args = parser.parse_args()

#pars args
workbook = load_workbook(args.workbook, read_only=True)
try:
    sheet = workbook.worksheets[0]
    found = False

    for row in sheet.iter_rows(min_row=2, values_only=True):
        if row[3] == "Blocked":
            task_id, task_name, owner, _, due_date = row[:5]
            print(f"{task_id} | {task_name} | {owner} | {due_date or 'No due date'}")
            found = True

    if not found:
        print("No blocked tasks found.")
finally:
    workbook.close()