"""Draw the public GitHub contribution calendar and a snake that visits active days."""
import json
import math
from datetime import date
import os
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query {
  user(login:"Rimanagi") {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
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
    svg = [f'<svg xmlns:xlink="http://www.w3.org/1999/xlink" xmlns="http://www.w3.org/2000/svg" width="{width}" height="250" viewBox="0 0 {width} 250">',
           '<style>text{font-family:monospace;fill:#efebe8} .snake{display:none}@media(prefers-reduced-motion:no-preference){.snake{display:inline}}</style>',
           '<rect width="100%" height="100%" rx="14" fill="#09090b"/>']
    stats = [(calendar["totalContributions"], "contributions"), (len(active), "active days"),
             (busiest, "best day")]
    for i, (number, label) in enumerate(stats):
        x = 32 + i * 219
        svg.append(f'<text x="{x}" y="46" font-size="23" font-weight="bold">{number}<tspan font-size="15" fill="#bbb7b6" font-weight="normal"> {label}</tspan></text>')
    svg.append(f'<text x="{width-32}" y="45" text-anchor="end" font-size="14" letter-spacing="2" style="fill:#e54848">PAST YEAR</text>')
    last = -3
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            stamp = date.fromisoformat(day["date"])
            if stamp.day == 1 and col - last >= 3:
                svg.append(f'<text x="{32+col*16}" y="86" font-size="16" style="fill:#cec9ca">{stamp:%b}</text>')
                last = col

    # Interpolate between active days, adding gentle curves through quiet weeks.
    anchors = [(10, 160)]
    for col in range(len(weeks)):
        ys = [112 + 16*y for x, y in active if col == x]
        if ys:
            if abs(max(ys)-anchors[-1][1]) < abs(min(ys)-anchors[-1][1]):
                ys.reverse()
            anchors.extend((38 + 16*col, y) for y in ys)
    anchors.append((width-12, 160))
    points = [anchors[0]]
    distances = {anchors[0]: 0}
    length = 0
    for (a, b), (x, y) in zip(anchors, anchors[1:]):
        steps = max(6, (x-a)//4)
        waves = round((x-a)/145)
        for k in range(1, steps+1):
            t = k/steps
            px = a + (x-a)*t
            py = b + (y-b)*t*t*(3-2*t)
            if waves:
                weight = min(1, t*(x-a)/45, (1-t)*(x-a)/45)
                py += weight*(160-py + 29*math.sin(t*waves*math.tau))
            length += math.dist(points[-1], (px, py))
            points.append((px, py))
        distances[x, y] = length
    path = "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    for (x, y), count in cells.items():
        color = "#232326" if not count else ["#733037", "#ac393d", "#e44846", "#ffaaa0"][min(3,int(4*count/busiest))]
        svg.append(f'<rect x="{32+x*16}" y="{106+y*16}" width="12" height="12" rx="3" fill="{color}"/>')
    svg.append('<g class="snake">')
    for x, y in active:
        t = .01 + .92 * distances[38+x*16, 112+y*16] / length
        svg.append(f'<rect x="{32+x*16}" y="{106+y*16}" width="12" height="12" rx="3" fill="#232326"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{t:.5f};{t+.005:.5f};.975;1" dur="20s" repeatCount="indefinite"/></rect>')
    timing = 'dur="20s" repeatCount="indefinite" keyTimes="0;.01;.93;1"'
    svg.append(f'<defs><path id="trail" d="{path}"/></defs>')
    svg.append('<g><animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.03;.91;.96;1" dur="20s" repeatCount="indefinite"/>')
    # Overlapping strokes share one path, so the tail stays continuous even on bends.
    for i in range(18):
        size = 157 - 8*i
        thick = 1.4 + 10.5*math.sin(i/17*math.pi/2)
        color = f"#{130+7*i:02x}2026"
        svg.append(f'<use xlink:href="#trail" fill="none" stroke="{color}" stroke-width="{thick:.2f}" stroke-linecap="round" stroke-dasharray="{size} {length+200:.1f}"><animate attributeName="stroke-dashoffset" values="{size};{size};{size-length:.2f};{size-length:.2f}" {timing}/></use>')
    svg.append(f'<g><animateMotion rotate="auto" calcMode="linear" keyPoints="0;0;1;1" {timing}><mpath xlink:href="#trail"/></animateMotion>')
    svg.append("""
    <path d="M9 0H21L27 -4M21 0L27 4" stroke="#ff5360" stroke-width="2" fill="none" stroke-linecap="round">
      <animateTransform attributeName="transform" type="scale" values=".52 1;1 1;.62 1;1 1;.52 1" dur="1.35s" repeatCount="indefinite"/>
    </path>
    <path d="M-13 -5Q-6 -14 7 -8Q19 0 7 8Q-6 14 -13 5Q-8 0 -13 -5" fill="#ff3038" stroke="#a71920"/>
    <path d="M-10 0L-4 -3L1 0L-4 3Z" fill="#bd111b"/>
    <g fill="#fff5da"><circle cx="4" cy="-5" r="3.2"/><circle cx="4" cy="5" r="3.2"/></g>
    <path d="M5 -7V-3M5 3V7" stroke="#111" stroke-width="2.3" stroke-linecap="round"/>
    </g></g>""")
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
