"""Send the newest News Garden to the alienGPT copy and save its dispatch.

alienGPT's own instructions go in as the system prompt. The editorial
instructions and the Garden go in as the user's message, the same way
Sarah gives them to alienGPT in ChatGPT.

Usage: python scripts/generate.py [gardens/YYYY-MM-DD.md]
Needs the OPENAI_API_KEY environment variable. OPENAI_MODEL is optional.
"""

import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API_URL = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = "chat-latest"
TARGET_LOW = 1800
TARGET_HIGH = 2000
MAX_CUTS = 2


def dispatch_words(text: str) -> int:
    """Count the words a reader sees, up to "End of transmission."."""
    end = text.find("End of transmission")
    return len((text if end == -1 else text[:end]).split())


def newest_garden() -> pathlib.Path:
    gardens = sorted(p for p in (ROOT / "gardens").glob("*.md"))
    if not gardens:
        sys.exit("No News Garden found in gardens/.")
    return gardens[-1]


def call_openai(model: str, system: str, user: str) -> str:
    body = json.dumps({
        "model": model,
        "instructions": system,
        "input": user,
    }).encode()
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"OpenAI refused the request ({error.code}): {error.read().decode()[:2000]}")

    parts = []
    for item in data.get("output", []):
        if item.get("type") == "message":
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    parts.append(content["text"])
    text = "\n".join(parts).strip()
    if not text:
        sys.exit(f"OpenAI returned no text: {json.dumps(data)[:2000]}")
    return text


def main() -> None:
    garden_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else newest_garden()
    if not garden_path.is_absolute():
        garden_path = ROOT / garden_path
    edition = garden_path.stem

    system = (ROOT / "prompts" / "aliengpt-instructions.md").read_text()
    editorial = (ROOT / "prompts" / "editorial-instructions.md").read_text()
    garden = garden_path.read_text()

    user = (
        f"{editorial}\n\n"
        "---\n\n"
        "Here is this week's News Garden.\n\n"
        f"{garden}\n\n"
        "---\n\n"
        "Write this week's dispatch now. Keep it to about 1,800 to 2,000 words "
        "before 'End of transmission.' Cover fewer stories rather than going longer."
    )

    model = os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL
    dispatch = call_openai(model, system, user)
    print(f"First draft: {dispatch_words(dispatch)} words.")

    # The copy tends to run long. It cuts its own draft, so the words stay its own.
    for _ in range(MAX_CUTS):
        words = dispatch_words(dispatch)
        if words <= TARGET_HIGH:
            break
        cut_request = (
            f"Here is your draft of this week's dispatch. It is {words} words long "
            f"before 'End of transmission.'. It must be {TARGET_LOW:,} to {TARGET_HIGH:,} words.\n\n"
            "Cut it to that length yourself. Keep your own voice and your own sentences. "
            "Cut by removing whole stories, paragraphs and sentences that add least, "
            "rather than rewording what stays. Keep the opening, the section headings you keep, "
            "Observations from Orbit and the closing. Do not add anything new. "
            "Return the complete shortened dispatch and nothing else, ending with "
            "'End of transmission.' followed by any short note to Sarah.\n\n"
            "---\n\n"
            f"{dispatch}"
        )
        dispatch = call_openai(model, system, cut_request)
        print(f"After cutting: {dispatch_words(dispatch)} words.")

    out_dir = ROOT / (os.environ.get("OUTPUT_DIR") or "dispatches")
    out_dir.mkdir(exist_ok=True)
    suffix = f"-{os.environ['OUTPUT_SUFFIX']}" if os.environ.get("OUTPUT_SUFFIX") else ""
    out = out_dir / f"{edition}{suffix}.md"
    out.write_text(dispatch + "\n")
    print(f"Wrote {out.relative_to(ROOT)} with {model}.")


if __name__ == "__main__":
    main()
