"""Render only aggregate PR totals. Run locally with Python and an authenticated gh CLI."""
import json
import os
from pathlib import Path
import re
import subprocess

CARD = Path(__file__).resolve().parents[2] / "assets" / "pull-requests.svg"
QUERY = """query {
  viewer {
    login
    pullRequests(first: 1) { totalCount }
    merged: pullRequests(first: 1, states: MERGED) { totalCount }
    open: pullRequests(first: 1, states: OPEN) { totalCount }
    closed: pullRequests(first: 1, states: CLOSED) { totalCount }
  }
}"""


def render(viewer):
    if viewer["login"].lower() != "alexisg24":
        raise ValueError("Sign in as the owner of this profile.")
    numbers = [viewer[k]["totalCount"] for k in ("pullRequests", "merged", "open", "closed")]
    total, merged, opened, closed = numbers
    if any(type(n) is not int or n < 0 for n in numbers) or total != sum(numbers[1:]) or not total:
        raise ValueError("Inconsistent counts. Keeping the previous card.")
    ratio = 100 * merged / total
    labels = [(22, "Merged", merged, "#B6F76C"), (161, "Open", opened, "#65DDF5"),
              (273, "Closed", closed, "#FFB580")]
    rows = "".join(
        f'<circle cx="{x+4}" cy="145" r="4" fill="{color}"/>'
        f'<text x="{x+15}" y="150" font-size="14" fill="#C4D6E1">{name}'
        f'<tspan dx="6" fill="#F6FDFF" font-weight="700">{value:,}</tspan></text>\n'
        for x, name, value, color in labels
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 185" width="420" height="185" data-count="{total}" role="img">
<title>{total:,} pull requests created, {merged:,} merged, {opened:,} open, {closed:,} closed without merging</title>
<rect x=".5" y=".5" width="419" height="184" rx="12" fill="#0C1D24" stroke="#224152"/>
<g font-family="Segoe UI, Ubuntu, Arial, sans-serif">
<g transform="translate(23 21)" fill="none" stroke="#70DCFF" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
<circle cx="3" cy="3" r="2.4"/><circle cx="3" cy="16" r="2.4"/><circle cx="16" cy="16" r="2.4"/>
<path d="M3 5.5v8M16 13.5V7q0-4-4-4H9m3-3L9 3l3 3"/></g>
<text x="52" y="37" fill="#70DCFF" font-size="18" font-weight="700">Pull requests</text>
<text x="21" y="83" fill="#FFFFFF" font-size="44" font-weight="700">{total:,}</text>
<text x="23" y="105" fill="#AFCAD8" font-size="13">All time · Public and private</text>
<circle cx="346" cy="65" r="42" fill="none" stroke="#2D4751" stroke-width="5"/>
<circle cx="346" cy="65" r="42" fill="none" stroke="#ABEF62" stroke-width="5" pathLength="100" stroke-dasharray="{ratio:.4f} 100" transform="rotate(-90 346 65)"/>
<g text-anchor="middle">
<text x="346" y="64" fill="#F6FDFF" font-size="20" font-weight="700">{ratio:.1f}%</text>
<text x="346" y="81" fill="#ABEF62" font-size="12">merged</text>
</g>
<path d="M22 121H398" stroke="#224152"/>
{rows}</g>
</svg>
"""


def save(viewer, path=CARD):
    svg = render(viewer)
    if path.exists():
        previous = path.read_text(encoding="utf-8")
        match = re.search(r'data-count="(\d+)"', previous)
        if match and viewer["pullRequests"]["totalCount"] < int(match[1]):
            raise ValueError("Fewer visible PRs. Check repository access before replacing the card.")
        if previous == svg:
            return
    path.write_text(svg, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") and not os.environ.get("GH_TOKEN"):
        print("No personal token configured. Keeping the last aggregate snapshot.")
    else:
        payload = subprocess.check_output([
            "gh", "api", "--hostname", "github.com", "graphql", "-f", "query=" + QUERY,
            "--jq", ".data.viewer"
        ], text=True)
        save(json.loads(payload))
