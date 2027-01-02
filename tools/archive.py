"""Validate the component archive and mirror it into SQLite."""
import json
import re
import sqlite3
from pathlib import Path


def _unique_keys(pairs):
    """json silently keeps only the last duplicate key, so reject duplicates."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key '{key}' in the same object")
        result[key] = value
    return result


def _repeated(values):
    """Return the values that appear more than once, ignoring case and spacing."""
    seen, repeated = set(), []
    for value in values:
        key = " ".join(value.split()).lower()
        if key in seen:
            repeated.append(value)
        seen.add(key)
    return repeated


def find_errors(archive) -> list[str]:
    """Expected layout: {category: {brand: [name, ...]}}."""
    if not isinstance(archive, dict):
        return ["the top level must be an object"]
    errors = [f"duplicate category '{c}'" for c in _repeated(archive)]
    for category, brands in archive.items():
        if not isinstance(brands, dict):
            errors.append(f"{category}: must be an object of brands")
            continue
        errors += [f"{category}: duplicate brand '{b}'" for b in _repeated(brands)]
        for brand, names in brands.items():
            where = f"{category}/{brand}"
            if not isinstance(names, list):
                errors.append(f"{where}: must be a list")
                continue
            for name in names:
                if not isinstance(name, str) or not name.strip():
                    errors.append(f"{where}: invalid entry {name!r}")
                elif name != " ".join(name.split()):
                    errors.append(f"{where}: extra spaces in {name!r}")
                elif re.match(rf"{re.escape(brand)}\b", name, re.IGNORECASE):
                    errors.append(f"{where}: '{name}' starts with the brand name")
            strings = [n for n in names if isinstance(n, str)]
            errors += [f"{where}: duplicate entry '{n}'" for n in _repeated(strings)]
    return errors


def load_archive(path: Path) -> dict:
    """Load the archive, raising ValueError with every problem found."""
    archive = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)
    errors = find_errors(archive)
    if errors:
        raise ValueError(f"{path.name} is invalid:\n  " + "\n  ".join(errors))
    return archive


def sync_db(archive: dict, db_path: Path) -> int:
    """Make the components table an exact copy of the archive."""
    rows = [(category, brand, name)
            for category, brands in archive.items()
            for brand, names in brands.items()
            for name in names]
    con = sqlite3.connect(db_path)
    with con:  # delete and insert are one transaction
        con.execute("CREATE TABLE IF NOT EXISTS components "
                    "(category TEXT, brand TEXT, name TEXT, UNIQUE (category, brand, name))")
        con.execute("DELETE FROM components")
        con.executemany("INSERT INTO components VALUES (?, ?, ?)", rows)
    con.close()
    return len(rows)