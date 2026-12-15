"""Draws results/robustness.html from results/montecarlo.json: how each strut's result compares with the stock
shock across the random draws (middle value and the span that holds 90 % of the draws).

    python oleo_suspension/sim/make_chart.py
    node <dataviz skill>/scripts/render.js results/robustness.html results/robustness.png
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
MC = json.loads((HERE / "results" / "montecarlo.json").read_text())
T = MC["table"]
ROWS = [  # (case, the figure compared, label)
    ("washboard-50-35", "ratio", "Washboard, 50 km/h"),
    ("washboard-30-26", "ratio", "Washboard, 30 km/h at 26 psi"),
    ("chatter-50-35", "ratio", "Fine chatter, 50 km/h"),
    ("road-hump", "jolt_ratio", "Road hump"),
    ("pothole", "jolt_ratio", "Pothole, 50 km/h"),
    ("drop-off", "jolt_ratio", "250 mm drop"),
]
SERIES = [("diy-oleo-tuned", "Basic", "#257de0"), ("diy-oleo-pro", "Pro", "#f47230")]
W, LEFT, RIGHT = 400, 12, 30
X0, X1 = 0.4, 2.05                     # the scale: result divided by the stock shock's
PW = W - LEFT - RIGHT


def x(v):
    return LEFT + (min(max(v, X0), X1) - X0) / (X1 - X0) * PW


top = 62
band = 34
h = top + band * len(ROWS) + 30
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" font-family="system-ui, sans-serif">',
       f'<rect width="{W}" height="{h}" fill="#ffffff"/>',
       f'<text x="{LEFT}" y="16" font-size="12" font-weight="600" fill="#191919">Strut against the stock shock, {MC["n"]} random draws</text>',
       f'<text x="{LEFT}" y="30" font-size="9.5" fill="#666666">Result divided by stock\'s on the same draw. Left of the line is better.</text>',
       f'<text x="{LEFT}" y="42" font-size="9.5" fill="#666666">Dot: middle draw. Bar: the span of 90 % of draws. Model only; nothing is built.</text>']
# legend
lx = LEFT
for sid, name, col in SERIES:
    out.append(f'<circle cx="{lx + 4}" cy="53" r="4" fill="{col}"/><text x="{lx + 12}" y="56" font-size="9.5" fill="#191919">{name}</text>')
    lx += 52
out.append(f'<text x="{lx + 6}" y="56" font-size="9.5" fill="#666666">Washboard and chatter: shake. The rest: jolt.</text>')
# grid
for v in (0.5, 1.0, 1.5):
    out.append(f'<line x1="{x(v):.1f}" y1="{top}" x2="{x(v):.1f}" y2="{top + band * len(ROWS)}" stroke="{"#191919" if v == 1.0 else "#e3e3e3"}" stroke-width="{1 if v == 1.0 else 0.75}"/>')
    lab = "same as stock" if v == 1.0 else ("half" if v == 0.5 else "1.5 x")
    out.append(f'<text x="{x(v):.1f}" y="{top + band * len(ROWS) + 13}" font-size="9" fill="#666666" text-anchor="middle">{lab}</text>')
for i, (case, key, label) in enumerate(ROWS):
    y = top + i * band
    out.append(f'<text x="{LEFT}" y="{y + 10}" font-size="9.5" fill="#191919" stroke="#ffffff" stroke-width="3" paint-order="stroke">{label}</text>')
    for j, (sid, name, col) in enumerate(SERIES):
        t = T[case][sid]
        lo, mid, hi = t[key + "_p5"], t[key + "_p50"], t[key + "_p95"]
        yy = y + 17 + j * 9
        out.append(f'<line x1="{x(lo):.1f}" y1="{yy}" x2="{x(hi):.1f}" y2="{yy}" stroke="{col}" stroke-width="3" stroke-linecap="round" opacity="0.45"/>')
        out.append(f'<circle cx="{x(mid):.1f}" cy="{yy}" r="4" fill="{col}" stroke="#ffffff" stroke-width="1.5"><title>{name}, {label}: {lo:.2f} to {hi:.2f}, middle {mid:.2f}</title></circle>')
        side = x(hi) + 6
        out.append(f'<text x="{side:.1f}" y="{yy + 3}" font-size="8.5" fill="#666666">{mid:.2f}</text>')
out.append("</svg>")
(HERE / "results" / "robustness.html").write_text("\n".join(out), encoding="utf-8")
print("wrote results/robustness.html")
