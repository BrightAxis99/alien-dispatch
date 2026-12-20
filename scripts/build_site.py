"""Build the public web pages in docs/ from the dispatches in dispatches/.

docs/index.html shows the newest dispatch.
docs/YYYY-MM-DD.html keeps every edition.
docs/archive.html lists them all.

The design matches the "What the Humans Were Doing This Week" page.
The dispatch text is never changed. Only its layout is.
"""

import datetime
import html
import pathlib
import re

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
TEMPLATE = (ROOT / "scripts" / "page_template.html").read_text()

TITLE = "What the Humans Were Doing This Week"
BYLINE = "Field notes from an alien correspondent, newly arrived and very fond of the locals"
SITE_URL = "https://brightaxis99.github.io/alien-dispatch/"

# Transmission 013 went out on Saturday, December 19, 2026. One per week after that.
FIRST_NUMBER = 13
FIRST_DATE = datetime.date(2026, 12, 19)


def fill(**values: str) -> str:
    page = TEMPLATE
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)
    return page


def edition_date(stem: str) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(stem[:10])
    except ValueError:
        return None


def nice_date(stem: str) -> str:
    day = edition_date(stem)
    if not day:
        return stem
    return f"{day:%A}, {day:%B} {day.day}, {day.year}"


def short_date(stem: str) -> str:
    day = edition_date(stem)
    if not day:
        return stem
    return f"{day:%a} · {day:%b} {day.day} · {day.year}"


def transmission(stem: str) -> str:
    day = edition_date(stem)
    if not day:
        return "000"
    return f"{FIRST_NUMBER + (day - FIRST_DATE).days // 7:03d}"


def public_text(text: str) -> str:
    """Drop any note alienGPT adds for Sarah after "End of transmission."."""
    match = re.search(r"\*?End of transmission\.?\*?", text)
    if match:
        text = text[: match.start()]
    return text.strip()


def split_header(text: str) -> tuple[str, str]:
    """Take the dispatch's own title and subtitle off the top.

    The page header already shows the title. alienGPT's subtitle, when there
    is one, becomes the byline under it.
    """
    lines = text.splitlines()
    byline = ""
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].startswith("# "):
        lines.pop(0)
        while lines and not lines[0].strip():
            lines.pop(0)
        first = lines[0].strip() if lines else ""
        if re.fullmatch(r"[*_][^*_].*[*_]", first):
            byline = first.strip("*_ ")
            lines.pop(0)
    return byline, "\n".join(lines)


def style_body(body_html: str) -> str:
    """Give the opening and Observations from Orbit their own look."""
    first_h2 = body_html.find("<h2")
    if first_h2 > 0:
        opening = body_html[:first_h2]
        opening = opening.replace("<p>", '<p class="open">')
        body_html = opening + "<hr>\n" + body_html[first_h2:]
    elif first_h2 == -1:
        body_html = body_html.replace("<p>", '<p class="open">', 1)

    orbit = re.search(r"<h2>[^<]*Observations from Orbit[^<]*</h2>", body_html, re.I)
    if orbit:
        body_html = (
            body_html[: orbit.start()]
            + '<div class="close">\n'
            + body_html[orbit.start():]
            + "\n</div>"
        )
    return body_html


def render(stem: str, text: str, newer: str | None, older: str | None) -> str:
    byline, rest = split_header(public_text(text))
    body = style_body(markdown.markdown(rest, extensions=["extra", "sane_lists"]))
    number = transmission(stem)
    nav = []
    if older:
        nav.append(f'<a href="{older}.html">← Earlier transmission</a>')
    nav.append('<a href="archive.html">All transmissions</a>')
    if newer:
        nav.append(f'<a href="{newer}.html">Later transmission →</a>')
    return fill(
        page_title=html.escape(f"{TITLE} · Transmission {number}"),
        description=html.escape(byline or BYLINE),
        url=SITE_URL,
        title=html.escape(TITLE),
        byline=html.escape(byline or BYLINE),
        meta_row=(
            f"<span>Transmission <b>{number}</b></span>"
            f"<span>Received <b>{html.escape(short_date(stem))}</b></span>"
            "<span>Origin <b>Low orbit, Earth</b></span>"
        ),
        body=body,
        closing=(
            f'<p class="sig">End of transmission {number}</p>\n'
            "<p><em>An outsider's view of one rather extraordinary planet.</em></p>"
        ),
        nav=" · ".join(nav),
    )


def render_archive(stems: list[str]) -> str:
    items = "\n".join(
        f'<li><a href="{s}.html"><span class="num">Transmission {transmission(s)}</span>'
        f"{html.escape(nice_date(s))}</a></li>"
        for s in stems
    )
    return fill(
        page_title=html.escape(f"{TITLE} · All transmissions"),
        description=html.escape(BYLINE),
        url=SITE_URL,
        title="All transmissions",
        byline=html.escape(BYLINE),
        meta_row="<span>Origin <b>Low orbit, Earth</b></span>",
        body=f'<hr>\n<ul class="editions">\n{items}\n</ul>',
        closing="",
        nav='<a href="index.html">Latest transmission</a>',
    )


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").write_text("")
    stems = sorted((p.stem for p in (ROOT / "dispatches").glob("*.md")), reverse=True)
    if not stems:
        print("No dispatches yet.")
        return

    for i, stem in enumerate(stems):
        newer = stems[i - 1] if i > 0 else None
        older = stems[i + 1] if i + 1 < len(stems) else None
        text = (ROOT / "dispatches" / f"{stem}.md").read_text()
        page = render(stem, text, newer, older)
        (DOCS / f"{stem}.html").write_text(page)
        if i == 0:
            (DOCS / "index.html").write_text(page)

    (DOCS / "archive.html").write_text(render_archive(stems))
    print(f"Built {len(stems)} edition(s). Newest: {stems[0]}.")


if __name__ == "__main__":
    main()
