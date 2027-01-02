"""Render site data into the HTML page, between section markers."""
import html
import re
from pathlib import Path

PAGE_PATH = Path(__file__).resolve().parent.parent / "index.html"


def render_section(page: Path, name: str, cards: list[str]) -> None:
    """Replace everything between the section markers with the given cards."""
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    pattern = re.compile(f"{re.escape(start)}.*?{re.escape(end)}", re.DOTALL)
    block = "\n".join([start, *cards, end])
    new_text, count = pattern.subn(lambda _: block, page.read_text(encoding="utf-8"))
    if count != 1:
        raise ValueError(f"expected one '{name}' section in {page.name}, found {count}")
    page.write_text(new_text, encoding="utf-8")


def part_card(slot: str, part: str) -> str:
    return (f'<article class="card"><h3>{html.escape(slot)}</h3>'
            f"<p>{html.escape(part)}</p></article>")


def render_site(build: dict, page: Path = PAGE_PATH) -> None:
    cards = [part_card(slot, part) for slot, part in build.items() if part != "blank"]
    render_section(page, "current-build", cards)