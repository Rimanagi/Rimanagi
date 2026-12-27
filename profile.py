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
        steps = max(10, (x-a)//2)
        waves = round((x-a)/145)
        for k in range(1, steps+1):
            t = k/steps
            px = a + (x-a)*t
            py = b + (y-b)*t*t*(3-2*t)
            if waves:
                u = min(1, t*(x-a)/57, (1-t)*(x-a)/57)
                weight = u*u*(3-2*u)
                py += weight*(160-py + 31*math.sin(t*waves*math.tau + .5))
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
    # Build soft layers of light across the same tapering silhouette.
    layers = [
        (1.0, 2, "#101014"), (1.0, 0, "#626267"), (.96, -.45, "#89898e"),
        (.88, -1, "#adadb1"), (.76, -1.7, "#cbcbcd"),
        (.63, -2.25, "#e2e2e3"), (.46, -2.9, "#f2f2f2"), (.24, -3.4, "#ffffff"),
    ]
    svg.append('<defs><linearGradient id="marble" x1="0" y1="0" x2=".12" y2="1"><stop stop-color="#eee"/><stop offset=".2" stop-color="white"/><stop offset=".52" stop-color="#dededf"/><stop offset=".79" stop-color="#a5a5aa"/><stop offset="1" stop-color="#53535b"/></linearGradient></defs>')
    for scale, shift, color in layers:
        svg.append(f'<g fill="none" stroke="{color}" stroke-linecap="round">')
        for i in range(25):
            size = 201 - 8*i
            taper = math.sin(i/24*math.pi/2)
            thick = (1 + 14*taper)*scale
            svg.append(f'<use xlink:href="#trail" transform="translate(0 {shift*taper:.2f})" stroke-width="{thick:.2f}" stroke-dasharray="{size} {length+250:.1f}"><animate attributeName="stroke-dashoffset" values="{size};{size};{size-length:.2f};{size-length:.2f}" {timing}/></use>')
        svg.append('</g>')
    svg.append(f'<g><animateMotion rotate="auto" calcMode="linear" keyPoints="0;0;1;1" {timing}><mpath xlink:href="#trail"/></animateMotion>')
    svg.append("""
    <path d="M15 2H26L32 -1M26 2L32 5" stroke="#cb2931" stroke-width="1.35" fill="none" stroke-linecap="round">
      <animateTransform attributeName="transform" type="scale" values=".4 1;.4 1;1 1;.75 1;1 1;.4 1" keyTimes="0;.7;.78;.85;.91;1" dur="2.7s" repeatCount="indefinite"/>
    </path>
    <path d="M-12 -6C-5 -7 -6 -12 4 -11C12 -10 21 -5 21 0C21 5 14 7 6 9C-2 12 -5 7 -12 6Q-6 0 -12 -6" fill="url(#marble)"/>
    <path d="M-4 -6Q4 -13 15 -5Q6 -8 -4 -6" fill="white" opacity=".74"/>
    <path d="M-1 3Q5 7 13 3Q16 2 20 2" fill="none" stroke="#525257" stroke-width="1.1"/>
    <path d="M0 4Q7 8 16 3" fill="none" stroke="#eee" stroke-width=".8"/>
    <ellipse cx="17" cy="-2" rx="1.2" ry=".7" fill="#505055"/>
    <path d="M0 -1Q3 -7 9 -3Q5 1 0 -1" fill="#8d8d92"/>
    <circle cx="5" cy="-2.5" r="2.15" fill="#16161a"/>
    <circle cx="5.6" cy="-3.3" r=".65" fill="#fff"/>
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
