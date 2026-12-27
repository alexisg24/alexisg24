"""Accept valid public SVG output. Keep the last good card on provider errors."""
from base64 import b64decode
import os
from pathlib import Path
import re
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
MARKER = "<!-- stats:languages -->"


def card_text(data, kind):
    raw = b64decode(data, validate=True).decode("utf-8")
    if len(raw) > 90000 or re.search(r"<!DOCTYPE|<!ENTITY|javascript:|@import|url\(\s*[^#\s]", raw, re.I):
        raise ValueError("Unexpected content")
    svg = ET.fromstring(raw)
    if svg.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Missing SVG root")
    for e in svg.iter():
        if e.tag.split("}")[-1].lower() in {"script", "image", "foreignobject", "iframe", "a", "use"}:
            raise ValueError("Unexpected element")
        for k in e.attrib:
            key = k.split("}")[-1].lower()
            if key.startswith("on") or key in {"href", "src"}:
                raise ValueError("Unexpected attribute")
    text = " ".join(" ".join(svg.itertext()).split()).lower()
    expected = "current streak" if kind == "streak" else "public languages"
    if expected not in text or re.search(r"rate limit|something went wrong|could not fetch|no languages data", text):
        raise ValueError("Provider returned an error or a different card")
    return "\n".join(line.rstrip() for line in raw.strip().splitlines()) + "\n"


def main():
    for kind in ("streak", "languages"):
        data = os.environ.get(kind.upper() + "_CARD")
        if not data:
            print(f"::warning::No new {kind} card. Previous version retained.")
            continue
        try:
            content = card_text(data, kind)
        except (ValueError, ET.ParseError):
            print(f"::warning::Invalid {kind} SVG. Previous version retained.")
            continue
        (ROOT / "assets" / (kind + ".svg")).write_text(content, encoding="utf-8", newline="\n")

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if (ROOT / "assets/languages.svg").exists() and MARKER in text:
        block = """<details>
<summary>Languages in my public repositories</summary>

<p align="center">
  <img src="./assets/languages.svg" width="420" alt="Language breakdown by code size across public repositories">
</p>

</details>"""
        readme.write_text(text.replace(MARKER, block), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
