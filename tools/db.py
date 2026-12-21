#!/usr/bin/env python3
"""Manage the current_build object of data/hardware_archive_test.json."""
import argparse
import csv
import json
import os
import sqlite3
import tempfile
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JSON_PATH = DATA_DIR / "hardware_archive_test.json"
BUILD_KEY = "current_build"


def die(message):
    raise SystemExit(f"error: {message}")


# --- storage layer ---
def load():
    try:
        data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        die(f"cannot read {JSON_PATH}: {exc}")
    if not isinstance(data.get(BUILD_KEY), dict):
        die(f"'{BUILD_KEY}' object not found in {JSON_PATH.name}")
    return data


def save(data):
    fd, tmp = tempfile.mkstemp(dir=JSON_PATH.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    os.replace(tmp, JSON_PATH)  # atomic write


# --- helpers ---
def parse_set(pairs):
    changes = {}
    for pair in pairs:
        selector, sep, value = pair.partition("=")
        if not sep:
            die(f"invalid --set value '{pair}', expected SELECTOR=VALUE")
        changes[selector] = value
    return changes


def read_changes_file(source : str):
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


# --- commands ---
def cmd_show(args):
    for index, (slot, part) in enumerate(load()[BUILD_KEY].items()):
        print(f"{index:>2}  {slot}: {part}")


def cmd_update(args):
    raw = read_changes_file(args.file) if args.file else parse_set(args.set)
    data = load()
    build = data[BUILD_KEY]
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
    save(data)


def cmd_convert(args):
    build = load()[BUILD_KEY]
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


def build_parser():
    parser = argparse.ArgumentParser(
        description=f"Manage the '{BUILD_KEY}' object of data/{JSON_PATH.name}.",
        epilog="Run '%(prog)s COMMAND --help' for details on a command.",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p = sub.add_parser("show", help="print the current build with slot indexes",
                       description="Print every slot of the current build as 'INDEX  SLOT: PART'. "
                                   "The index (0-based) can be used to select a slot in 'update'.")
    p.set_defaults(func=cmd_show)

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
    p.add_argument("-y", "--yes", action="store_true",
                   help="skip the confirmation prompt")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("convert", help="export the current build to CSV or SQLite",
                   description="Export the current build as a single row with one column per "
                                "slot. The JSON file stays the source of truth; an existing "
                                "output is overwritten.")
    ...
    fmt = p.add_mutually_exclusive_group(required=True)
    fmt.add_argument("--csv", action="store_true", help="export as a CSV file (header = slot names)")
    fmt.add_argument("--sql", action="store_true", help="export as a SQLite database (table 'current_build', one column per slot)")

    p.add_argument("-o", "--output", metavar="PATH",
                   help="output path (default: data/current_build.csv or data/current_build.db)")
    p.set_defaults(func=cmd_convert)

    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)