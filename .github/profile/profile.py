"""Validate the profile assets and optionally rotate the featured quote."""

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
START = "<!-- quote:start -->"
END = "<!-- quote:end -->"
QUOTE = "> 💬 "


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = set()

    def handle_starttag(self, tag, attrs):
        if tag not in ("img", "source"):
            return
        attrs = dict(attrs)
        src = attrs.get("srcset" if tag == "source" else "src") or ""
        require(re.fullmatch(r"(?:\./)?assets/(?:badges/)?[a-z0-9-]+\.(?:svg|png)", src),
                f"Invalid image path: {src}")
        path = ROOT / src
        if tag == "img":
            require((attrs.get("alt") or "").strip(), f"Missing alternative text for {src}")
        require(path.is_file() and path.resolve().is_relative_to(ROOT / "assets"),
                f"Missing or out-of-bounds image: {src}")
        if path.suffix == ".svg":
            require(ElementTree.parse(path).getroot().tag == "{http://www.w3.org/2000/svg}svg",
                    f"Invalid SVG: {src}")
        else:
            with path.open("rb") as handle:
                require(handle.read(8) == b"\x89PNG\r\n\x1a\n", f"Invalid PNG: {src}")
        self.paths.add(path)


def update(text, quotes, advance):
    require(isinstance(quotes, list) and len(quotes) >= 2, "Add at least two quotes.")
    for line in quotes:
        require(isinstance(line, str) and 1 <= len(line) <= 200 and line == line.strip()
                and not any(c in line for c in "\n\r<>[]"), "Use short, single-line quotes in plain text.")
    require(len(set(quotes)) == len(quotes), "Remove duplicate quotes.")
    require(text.count(START) == text.count(END) == 1, "Check the quote markers.")
    before, _, rest = text.partition(START)
    block, sep, after = rest.partition(END)
    require(sep and re.fullmatch(r"\n> 💬 [^\n]+\n", block), "Unexpected quote block format.")
    active = block.strip()[len(QUOTE):]
    if not advance:
        return text
    index = (quotes.index(active) + 1) % len(quotes) if active in quotes else 0
    return f"{before}{START}\n{QUOTE}{quotes[index]}\n{END}{after}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rotate", action="store_true", help="Use the next quote in README.md.")
    args = parser.parse_args()
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    quotes = json.loads((HERE / "quotes.json").read_text(encoding="utf-8"))
    images = Images()
    images.feed(text)
    images.close()
    require(images.paths, "No profile images found.")
    result = update(text, quotes, args.rotate)
    if result != text:
        readme.write_text(result, encoding="utf-8", newline="\n")
    print(f"OK: {len(images.paths)} images and {len(quotes)} quotes.")


if __name__ == "__main__":
    main()
