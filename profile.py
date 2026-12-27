"""Draw the public GitHub contribution calendar and a snake that visits active days."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query {
  user(login:"Rimanagi") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { weekday contributionCount } }
      }
    }
  }
}
"""


def draw(calendar):
    weeks = calendar["weeks"]
    cells = {(x, d["weekday"]): d["contributionCount"]
             for x, week in enumerate(weeks) for d in week["contributionDays"]}
    active = [p for p in cells if cells[p]]
    busiest = max(cells.values())
    width = 16 * len(weeks) + 60
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="218" viewBox="0 0 {width} 218">',
           '<style>text{font-family:monospace;fill:#efebe8} .snake{display:none}@media(prefers-reduced-motion:no-preference){.snake{display:inline}}</style>',
           '<rect width="100%" height="100%" rx="14" fill="#09090b"/>']
    stats = [(calendar["totalContributions"], "contributions"), (len(active), "active days"),
             (busiest, "best day")]
    for i, (number, label) in enumerate(stats):
        x = 32 + i * 219
        svg.append(f'<text x="{x}" y="46" font-size="23" font-weight="bold">{number}<tspan font-size="15" fill="#bbb7b6" font-weight="normal"> {label}</tspan></text>')
    svg.append(f'<text x="{width-32}" y="45" text-anchor="end" font-size="14" letter-spacing="2" style="fill:#e54848">PAST YEAR</text>')
    route = [(0, 3)]
    for x in range(len(weeks)):
        ys = sorted(y for col, y in active if col == x)
        if ys and abs(ys[-1]-route[-1][1]) < abs(ys[0]-route[-1][1]):
            ys.reverse()
        for y in ys or [route[-1][1]]:
            a, b = route[-1]
            if a != x:
                route.append((x, b))
            while b != y:
                b += 1 if y > b else -1
                route.append((x, b))
    path = "M" + " ".join(f"{38+x*16},{80+y*16}" for x, y in route)
    for (x, y), count in cells.items():
        color = "#232326" if not count else ["#733037", "#ac393d", "#e44846", "#ffaaa0"][min(3,int(4*count/busiest))]
        svg.append(f'<rect x="{32+x*16}" y="{74+y*16}" width="12" height="12" rx="3" fill="{color}"/>')
    svg.append('<g class="snake">')
    for x, y in active:
        t = .01 + .87 * route.index((x, y)) / (len(route) - 1)
        svg.append(f'<rect x="{32+x*16}" y="{74+y*16}" width="12" height="12" rx="3" fill="#232326"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{t:.5f};{t+.005:.5f};.975;1" dur="20s" repeatCount="indefinite"/></rect>')
    for i in reversed(range(8)):
        color = "#fff3e7" if not i else "#ff2424"
        svg.append(f'<circle r="{6.6-i*.58:.2f}" fill="{color}" opacity="{1-i*.08:.2f}"><animateMotion path="{path}" keyPoints="0;0;1;1" keyTimes="0;{.01+i*.011:.3f};{.88+i*.011:.3f};1" calcMode="linear" dur="20s" repeatCount="indefinite"/></circle>')
    svg.append("</g></svg>")
    return "\n".join(svg)


if __name__ == "__main__":
    request = Request("https://api.github.com/graphql", json.dumps({"query": QUERY}).encode(),
                      {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    Path("activity.svg").write_text(draw(calendar), encoding="utf-8")
