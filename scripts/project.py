"""Initialize or inventory a research project's local memory."""

import argparse
import os
import stat
from pathlib import Path
from urllib.parse import quote


DOCUMENTS = (
    "AGENTS.md", "01_Research.md", "02_Methods.md", "03_Results.md",
    "04_Decisions.md", "05_Progress.md",
)
FOLDERS = ("Raw_Data", "Figures", "Literature", "Manuscript", "Scripts")
TEMPLATES = Path(__file__).resolve().parents[1] / "assets" / "project"


def existing_kind(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    if not reparse:
        if stat.S_ISDIR(info.st_mode):
            return "directory"
        if stat.S_ISREG(info.st_mode):
            return "file"
    return "redirect or special entry"


def initialize(root, title):
    title = title.strip()
    if not title or len(title.splitlines()) != 1:
        raise ValueError("Provide a nonempty project title on one line")
    documents = {}
    for name in DOCUMENTS:
        documents[name] = (TEMPLATES / name).read_text(encoding="utf-8").replace("{{PROJECT_TITLE}}", title)
    checks = [(root, "directory")]
    checks.extend((root / name, "directory") for name in FOLDERS)
    checks.extend((root / name, "file") for name in DOCUMENTS)
    for path, expected in checks:
        actual = existing_kind(path)
        if actual is not None and actual != expected:
            raise ValueError(f"Expected {expected}, found {actual}: {path}")

    root.mkdir(parents=True, exist_ok=True)
    for name in FOLDERS:
        (root / name).mkdir(exist_ok=True)
    for name, content in documents.items():
        try:
            with (root / name).open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
        except FileExistsError:
            print(f"kept  {name}")
        else:
            print(f"added {name}")


def inventory(root):
    if existing_kind(root) != "directory":
        raise ValueError(f"Project root must be an existing directory: {root}")
    print("# Project file inventory")
    for name in FOLDERS:
        directory = root / name
        print(f"\n## {name}\n")
        if existing_kind(directory) != "directory":
            print("Directory unavailable.")
            continue
        files = []
        for current, directories, names in os.walk(directory, followlinks=False):
            folder = Path(current)
            directories[:] = [child for child in directories if existing_kind(folder / child) == "directory"]
            files.extend((folder / item).relative_to(root).as_posix()
                         for item in names if existing_kind(folder / item) == "file")
        if not files:
            print("No files indexed.")
        for relative in sorted(files, key=lambda item: (item.casefold(), item)):
            label = relative.replace("[", r"\[").replace("]", r"\]").replace("\n", " ")
            print(f"- [{label}]({quote(relative, safe='/')})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    init = actions.add_parser("init", help="Create missing project folders and memory files")
    init.add_argument("root", type=Path)
    init.add_argument("--title", required=True)
    listing = actions.add_parser("inventory", help="Print candidate Markdown links to project files")
    listing.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "init":
            initialize(args.root, args.title)
        else:
            inventory(args.root)
    except (OSError, ValueError) as error:
        parser.exit(2, f"project.py: {error}\n")


if __name__ == "__main__":
    main()
