"""Check that this repository holds no data before it is pushed.

The challenge data are confidential: no data files, no notebook outputs (tables, figures, printed values) and no
dates of the data may leave this computer. Run this script from the repository root before every push:

    python check_public.py

It only uses the standard library and exits with code 1 if anything fails.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_SUFFIXES = {".parquet", ".csv", ".zip", ".pt", ".pth", ".pkl", ".pickle", ".npz", ".npy", ".h5", ".hdf5",
                 ".feather", ".xlsx", ".xls", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".svg", ".html", ".wav"}
MAX_BYTES = 2_000_000                                    # a clean notebook of this project stays far below this
DATE = re.compile(r"\b(19|20)\d\d-[01]\d-[0-3]\d\b")     # a date of the data, e.g. 2027-10-12
ALLOWED = ("release_students_2026-10-16_v1.8",)          # the name of the course release, not a date of the data
LOCAL_PATH = re.compile(r"[A-Za-z]:\\Users\\|/home/|/Users/")


def problems_in_notebook(path: Path) -> list[str]:
    """Outputs, attachments, widget states and execution counts in one notebook."""
    found = []
    notebook = json.loads(path.read_text(encoding="utf-8"))
    if "widgets" in notebook.get("metadata", {}):
        found.append("widget state in the notebook metadata")
    for number, cell in enumerate(notebook["cells"]):
        if cell.get("attachments"):
            found.append(f"cell {number}: attachment (an embedded picture)")
        if cell["cell_type"] == "code":
            if cell.get("outputs"):
                found.append(f"cell {number}: outputs")
            if cell.get("execution_count") is not None:
                found.append(f"cell {number}: execution count (the notebook was run)")
    return found


def problems_in_text(text: str) -> list[str]:
    """Dates of the data and local paths in any text file."""
    for name in ALLOWED:
        text = text.replace(name, "")
    found = [f"date {match.group(0)}" for match in DATE.finditer(text)]
    found += [f"local path {match.group(0)!r}" for match in LOCAL_PATH.finditer(text)]
    return found


def main() -> int:
    failures = []
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if not path.is_file() or ".git" in relative.parts or "__pycache__" in relative.parts:
            continue
        if path.name == Path(__file__).name:
            continue
        if path.suffix.lower() in DATA_SUFFIXES:
            failures.append((relative, "data or picture file"))
            continue
        if path.stat().st_size > MAX_BYTES:
            failures.append((relative, f"larger than {MAX_BYTES:,} bytes"))
        if path.suffix == ".ipynb":
            failures += [(relative, problem) for problem in problems_in_notebook(path)]
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            failures.append((relative, "binary file"))
            continue
        failures += [(relative, problem) for problem in problems_in_text(text)]

    if failures:
        print("NOT ready to push:")
        for relative, problem in failures:
            print(f"  {relative}: {problem}")
        return 1
    print("Ready to push: no data files, no outputs, no dates of the data, no local paths.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
