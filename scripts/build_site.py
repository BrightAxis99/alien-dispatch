"""Build the public web pages in docs/ from the dispatches in dispatches/.

docs/index.html shows the newest dispatch.
docs/YYYY-MM-DD.html keeps every edition.
docs/archive.html lists them all.
"""

import datetime
import html
import pathlib

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta property="og:title" content="{title}">
<meta property="og:description" content="An ongoing inquiry into human affairs.">
<style>
  :root {{ --ink: #1d1b26; --muted: #5d5a6b; --accent: #4b3f8f; --paper: #fbfaf7; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--paper); color: var(--ink);
         font: 18px/1.65 Georgia, "Iowan Old Style", "Times New Roman", serif; }}
  header, main, footer {{ max-width: 42rem; margin: 0 auto; padding: 0 1.25rem; }}
  header {{ padding-top: 2.5rem; border-bottom: 1px solid #e3e0d8; padding-bottom: 1rem; }}
  .masthead {{ font: 700 0.85rem/1 system-ui, sans-serif; letter-spacing: 0.25em;
              text-transform: uppercase; color: var(--accent); margin: 0; }}
  .dateline {{ font: 0.9rem/1.4 system-ui, sans-serif; color: var(--muted); margin: 0.5rem 0 0; }}
  main {{ padding-top: 1.5rem; padding-bottom: 2rem; }}
  h1 {{ font-size: 2rem; line-height: 1.2; margin: 0.5rem 0 0.25rem; }}
  h2 {{ font-size: 1.3rem; line-height: 1.3; margin: 2.25rem 0 0.5rem; color: var(--accent); }}
  a {{ color: var(--accent); }}
  footer {{ border-top: 1px solid #e3e0d8; padding-top: 1rem; padding-bottom: 3rem;
           font: 0.9rem/1.5 system-ui, sans-serif; color: var(--muted); }}
  ul.editions {{ list-style: none; padding: 0; }}
  ul.editions li {{ margin: 0.5rem 0; }}
</style>
</head>
<body>
<header>
  <p class="masthead">Alien Dispatch</p>
  <p class="dateline">{dateline}</p>
</header>
<main>
{body}
</main>
<footer>
  <p>An outsider's view of one rather extraordinary planet.</p>
  <p><a href="archive.html">All transmissions</a></p>
</footer>
</body>
</html>
"""


def nice_date(stem: str) -> str:
    try:
        day = datetime.date.fromisoformat(stem)
    except ValueError:
        return stem
    return f"{day:%A}, {day:%B} {day.day}, {day.year}"


def public_text(text: str) -> str:
    """Drop any note alienGPT adds for Sarah after "End of transmission."."""
    marker = "End of transmission."
    if marker in text:
        cut = text.index(marker) + len(marker)
        # Keep the closing asterisk when the line is in italics.
        if text[cut:cut + 1] == "*":
            cut += 1
        text = text[:cut]
    return text


def render(stem: str, text: str) -> str:
    body = markdown.markdown(public_text(text), extensions=["extra", "sane_lists"])
    title = "What the Humans Were Doing This Week"
    return PAGE.format(
        title=html.escape(f"{title} · {nice_date(stem)}"),
        dateline=html.escape(f"Earth observations | {nice_date(stem)}"),
        body=body,
    )


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").write_text("")
    editions = sorted((ROOT / "dispatches").glob("*.md"), reverse=True)
    if not editions:
        print("No dispatches yet.")
        return

    for path in editions:
        (DOCS / f"{path.stem}.html").write_text(render(path.stem, path.read_text()))

    newest = editions[0]
    (DOCS / "index.html").write_text(render(newest.stem, newest.read_text()))

    items = "\n".join(
        f'<li><a href="{p.stem}.html">{html.escape(nice_date(p.stem))}</a></li>'
        for p in editions
    )
    archive = PAGE.format(
        title="Alien Dispatch · All transmissions",
        dateline="All transmissions",
        body=f"<h1>All transmissions</h1>\n<ul class=\"editions\">\n{items}\n</ul>",
    )
    (DOCS / "archive.html").write_text(archive)
    print(f"Built {len(editions)} edition(s). Newest: {newest.stem}.")


if __name__ == "__main__":
    main()
