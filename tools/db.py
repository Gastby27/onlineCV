#!/usr/bin/env python3
"""Manage the component archive (hardware_archive.json/.db) and the current build (current_build.json)."""
import argparse
import csv
import json
import os
import re
import sys
import sqlite3
import tempfile
import subprocess
from pathlib import Path
from render import render_site
from archive import load_archive, sync_db

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
if USE_COLOR and os.name == "nt":
    subprocess.run("", shell=True)  # enables ANSI escape codes in the Windows console


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ARCHIVE_PATH = DATA_DIR / "hardware_archive.json"
DB_PATH = ARCHIVE_PATH.with_suffix(".db")  # archive records are mirrored here
BUILD_PATH = DATA_DIR / "current_build.json"


def die(message):
    raise SystemExit(f"error: {message}")


# --- storage layer ---
def load_json(path: Path | str) -> (dict | SystemExit):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        die(f"cannot read {path}: {exc}")
    if not isinstance(data, dict):
        die(f"{path.name} must contain a JSON object")
    return data


def save_json(path: Path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    os.replace(tmp, path)  # atomic write


# --- helpers ---
def parse_set(pairs: str) -> (dict | SystemExit):
    changes = {}
    for pair in pairs:
        selector, sep, value = pair.partition("=")
        if not sep:
            die(f"invalid --set value '{pair}', expected SELECTOR=VALUE")
        changes[selector] = value
    return changes


def read_changes_file(source: str):
    """Accept a path to a JSON file or an inline JSON object string."""
    text = source.strip()
    if not text.startswith("{"):
        try:
            text = Path(source).read_text(encoding="utf-8")
        except OSError as exc:
            die(f"cannot read file '{source}': {exc}")
    try:
        changes = json.loads(text)
    except json.JSONDecodeError as exc:
        die(f"invalid JSON: {exc}")
    if not isinstance(changes, dict):
        die("JSON must be an object of SELECTOR: VALUE pairs")
    return changes


def resolve_slot(selector, keys):
    """Return the slot name for a selector that is either a slot name or a 0-based index."""
    if selector.isdigit():
        index = int(selector)
        if index >= len(keys):
            die(f"index {index} out of range (0-{len(keys) - 1})")
        return keys[index]
    if selector not in keys:
        die(f"unknown slot '{selector}' (existing: {', '.join(keys)})")
    return selector


def confirm(prompt):
    try:
        return input(prompt).strip().lower() in ("", "y", "yes")
    except EOFError:
        return False


def brand_regex(brand):
    return re.compile(rf"\b{re.escape(brand)}\b", re.IGNORECASE)


def ask_brand(text, brands):
    print(f"no listed brand found in '{text}' (listed: {', '.join(brands)})")
    try:
        answer = input("Brand: ").strip().lower()
    except EOFError:
        answer = ""
    lookup = {b.lower(): b for b in brands}
    if answer not in lookup:
        die("no valid brand given")
    return lookup[answer]


def checked_archive():
    try:
        return load_archive(ARCHIVE_PATH)
    except (OSError, ValueError) as exc:
        die(exc)


# --- commands ---
def cmd_show(args):
    for index, (slot, part) in enumerate(load_json(BUILD_PATH).items()):
        part_color = 90 if part == "blank" else 32  # grey for empty slots, green otherwise
        print(f"{paint(f'{index:>2}', 90)}  {paint(slot, 36)}: {paint(part, part_color)}")


def cmd_add(args):
    archive = checked_archive(load_json(ARCHIVE_PATH))
    categories = [k for k, v in archive.items() if isinstance(v, dict)]
    if args.category not in categories:
        die(f"unknown category '{args.category}' (existing: {', '.join(categories)})")
    brands = archive[args.category]
    text = " ".join(args.name.split())

    hits = [b for b in brands if brand_regex(b).search(text)]
    if len(hits) > 1:
        die(f"ambiguous brand in '{text}': {', '.join(hits)}")
    if hits:
        brand = hits[0]
        name = " ".join(brand_regex(brand).sub("", text, count=1).split())
    else:
        brand, name = ask_brand(text, list(brands)), text
    if not name:
        die("nothing left of the name after removing the brand")
    if any(name.lower() == n.lower() for n in brands[brand]):
        die(f"'{name}' already exists under {args.category}/{brand}")

    slot = keys = build = None
    if args.current:
        build = load_json(BUILD_PATH)
        keys = list(build)
        slot = resolve_slot(args.current, keys)

    print(f'category: {args.category}, brand: {brand}, name: "{name}"')
    if slot:
        print(f'current build: [{keys.index(slot)}] {slot} <- "{text}"')
    if not args.yes and not confirm("Proceed? [Y/n] "):
        raise SystemExit("aborted, nothing written")

    brands[brand].append(name)
    con = sqlite3.connect(DB_PATH)
    with con:  # rolled back if a save fails
        con.execute("CREATE TABLE IF NOT EXISTS components "
                    "(category TEXT, brand TEXT, name TEXT, UNIQUE (category, brand, name))")
        con.execute("INSERT OR IGNORE INTO components VALUES (?, ?, ?)", (args.category, brand, name))
        save_json(ARCHIVE_PATH, archive)
        if slot:
            build[slot] = text  # full string, brand included
            save_json(BUILD_PATH, build)
    con.close()


def cmd_update(args):
    raw = read_changes_file(args.file) if args.file else parse_set(args.set)
    build = load_json(BUILD_PATH)
    keys = list(build)

    changes = {}
    for selector, value in raw.items():
        slot = resolve_slot(selector, keys)
        if slot in changes:
            die(f"slot '{slot}' selected more than once")
        if not isinstance(value, str):
            die(f"value for '{selector}' must be a string")
        changes[slot] = value

    for slot, value in changes.items():
        print(f'key selected: [{keys.index(slot)}] {slot}, value: "{value}"')
    if not args.yes and not confirm("Proceed? [Y/n] "):
        raise SystemExit("aborted, nothing written")

    build.update(changes)
    save_json(BUILD_PATH, build)


def cmd_convert(args):
    build = load_json(BUILD_PATH)
    if args.csv:
        out = Path(args.output) if args.output else DATA_DIR / "current_build.csv"
        with out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(build))
            writer.writeheader()
            writer.writerow(build)
    else:
        out = Path(args.output) if args.output else DATA_DIR / "current_build.db"
        columns = ", ".join(f'"{key}" TEXT' for key in build)  # quoted: keys like cpu-fan
        names = ", ".join(f'"{key}"' for key in build)
        marks = ", ".join("?" * len(build))
        con = sqlite3.connect(out)
        with con:
            con.execute("DROP TABLE IF EXISTS current_build")
            con.execute(f"CREATE TABLE current_build ({columns})")
            con.execute(f"INSERT INTO current_build ({names}) VALUES ({marks})", list(build.values()))
        con.close()
    print(f"written 1 row with {len(build)} columns to {out}")


def cmd_render(args=None):
    try:
        render_site(load_json(BUILD_PATH))
    except (OSError, ValueError) as exc:
        die(f"page not rendered: {exc}")
    print("page rendered")

def cmd_validate(args):
    checked_archive()
    print(f"{ARCHIVE_PATH.name} is valid")

def cmd_sync(args):
    count = sync_db(checked_archive(), DB_PATH)
    print(f"{count} entries synced to {DB_PATH.name}")


def build_parser():
    parser = argparse.ArgumentParser(
        description=f"Manage the component archive ({ARCHIVE_PATH.name}) and the current build "
                    f"({BUILD_PATH.name}) in the data directory.",
        epilog="Run '%(prog)s COMMAND --help' for details on a command.",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p = sub.add_parser("show", help="print the current build with slot indexes",
                       description="Print every slot of the current build as 'INDEX  SLOT: PART'. "
                                   "The index (0-based) can be used to select a slot in 'update' and 'add -c'.")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser(
        "add", help="add a component to the archive (JSON and SQLite)",
        description="Add a component under its brand, in both the archive JSON file and the SQLite "
                    "database. The brand is a listed brand found in NAME (whole word, "
                    "case-insensitive); it is removed from the stored name. If none is found "
                    "you are asked for one. Fails without writing anything if the category is "
                    "unknown, the brand is ambiguous or the component already exists.",
    )
    p.add_argument("category", help="archive category, e.g. gpus (must already exist in the archive)")
    p.add_argument("name", help='full component string, brand included, e.g. "nvidia rtx 5070 12GB" (quote it)')
    p.add_argument("-c", "--current", metavar="SLOT",
                   help="also put the full string in the current build, in this slot "
                        "(name or 0-based index, see 'show')")
    p.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser(
        "update", help="replace parts in the current build",
        description="Replace the part of one or more existing slots, inline (--set) or from a JSON "
                    "file. A slot is selected by name or by 0-based index (see 'show'). The "
                    "selection is printed and must be confirmed. Fails without writing anything "
                    "if any selector does not match a slot. Use the value 'blank' for an empty slot.",
    )
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("-s", "--set", nargs="+", metavar="SELECTOR=VALUE",
                     help='one or more SELECTOR=VALUE pairs, where SELECTOR is a slot name or index; '
                          'quote values with spaces, e.g. --set "gpu=rtx 5070" 7=blank')
    src.add_argument("-f", "--file", metavar="PATH_OR_JSON",
                     help='path to a JSON file, or an inline JSON object, with selectors and new '
                          'parts, e.g. {"gpu": "rtx 5070", "7": "blank"}')
    p.add_argument("-y", "--yes", action="store_true", help="skip the confirmation prompt")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("convert", help="export the current build to CSV or SQLite",
                       description="Export the current build as a single row with one column per "
                                   "slot. The JSON file stays the source of truth; an existing "
                                   "output is overwritten.")
    fmt = p.add_mutually_exclusive_group(required=True)
    fmt.add_argument("--csv", action="store_true", help="export as a CSV file (header = slot names)")
    fmt.add_argument("--sql", action="store_true",
                     help="export as a SQLite database (table 'current_build', one column per slot)")
    p.add_argument("-o", "--output", metavar="PATH",
                   help="output path (default: data/current_build.csv or data/current_build.db)")
    p.set_defaults(func=cmd_convert)

    p = sub.add_parser("render", help="rebuild the HTML page from the current build",
                       description="Regenerate the current build cards in index.html. "
                                   "Empty ('blank') slots are skipped.")
    p.set_defaults(func=cmd_render)

    for name in ("add", "update"):
        sub.choices[name].add_argument("-r", "--render", action="store_true",
                                       help="rebuild the HTML page after saving")
        
    return parser

if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)
    if getattr(args, "render", False):
        cmd_render()