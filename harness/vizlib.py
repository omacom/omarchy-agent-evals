# Chart helpers shared by the report: inline SVG, one axis each, text in text inks,
# identity by label (cloud/local by color only), hover titles on every mark.
import base64, html, math, re, subprocess
esc = html.escape
CSS_VARS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--surface-2:#f6f6f4;--text-primary:#191919;--text-secondary:#666666;--grid:#e4e4e1;--series-1:#257de0;--series-2:#f47230;--good:#0a7d32;--bad:#c62828}
@media (prefers-color-scheme: dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;--surface-2:#222221;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#333333;--series-1:#338ced;--series-2:#e76624;--good:#3fb950;--bad:#ef5350}}
"""
def hbar(items, maxv, unit="", width=640, fmtv=lambda v: f"{v:.2f}"):
    # items: (label, value, color, tooltip)
    rowh, left, right = 26, 190, 60
    h = rowh * len(items) + 24
    w = width - left - right
    out = [f'<svg class="chart" viewBox="0 0 {width} {h}" role="img">']
    step = 2 if maxv == 10 else next(m * 10 ** e for e in range(-1, 6) for m in (1, 2, 5) if maxv / (m * 10 ** e) <= 6)
    if maxv != 10:
        maxv = math.ceil(maxv / step) * step
    t = 0
    while t <= maxv + 1e-9:
        x = left + w * (t / maxv)
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h - 20}" stroke="var(--grid)" stroke-width="1"/>'
                   f'<text x="{x:.1f}" y="{h - 6}" class="tick" text-anchor="middle">{t:g}</text>')
        t += step
    for i, (label, v, c, tip) in enumerate(items):
        y = i * rowh + 4
        bw = 0 if v is None else max(w * v / maxv, 1)
        out.append(f'<g><title>{esc(tip)}</title><rect x="{left - 186}" y="{y}" width="{width}" height="{rowh}" fill="transparent"/>'
                   f'<text x="{left - 8}" y="{y + 16}" class="lab" text-anchor="end">{esc(label)}</text>'
                   f'<rect x="{left}" y="{y + 4}" width="{bw:.1f}" height="{rowh - 10}" rx="4" fill="{c}"/>'
                   f'<text x="{left + bw + 6:.1f}" y="{y + 16}" class="val">{"–" if v is None else fmtv(v)}{unit}</text></g>')
    out.append("</svg>")
    return "".join(out)


def scatter(points, xlabel, ylabel, logx=True, width=680, height=420):
    # points: (label, x, y, color, tooltip)
    pts = [p for p in points if p[1] and p[2] is not None]
    if not pts:
        return "<p class=muted>No data yet.</p>"
    L, Rr, T, B = 56, 150, 16, 44
    xs = [p[1] for p in pts]
    lo, hi = (math.log10(min(xs) * 0.7), math.log10(max(xs) * 1.4)) if logx else (0, max(xs) * 1.1)
    ylo = max(0, math.floor(min(p[2] for p in pts)) - 1)
    X = lambda v: L + (width - L - Rr) * (((math.log10(v) if logx else v) - lo) / (hi - lo))
    Y = lambda v: T + (height - T - B) * (1 - (v - ylo) / (10 - ylo))
    out = [f'<svg class="chart" viewBox="0 0 {width} {height}" role="img">']
    for t in range(int(ylo), 11):
        out.append(f'<line x1="{L}" x2="{width - Rr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="var(--grid)"/><text x="{L - 8}" y="{Y(t) + 4:.1f}" class="tick" text-anchor="end">{t}</text>')
    if logx:
        for v in [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500]:
            if lo <= math.log10(v) <= hi:
                out.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{height - B}" stroke="var(--grid)"/><text x="{X(v):.1f}" y="{height - B + 16}" class="tick" text-anchor="middle">{v:g}</text>')
    out.append(f'<text x="{(L + width - Rr) / 2}" y="{height - 6}" class="axis" text-anchor="middle">{esc(xlabel)}</text>'
               f'<text x="14" y="{(T + height - B) / 2}" class="axis" text-anchor="middle" transform="rotate(-90 14 {(T + height - B) / 2})">{esc(ylabel)}</text>')
    placed = []
    for label, x, y, c, tip in sorted(pts, key=lambda p: -p[2]):
        cx, cy = X(x), Y(y)
        ly = cy + 4
        while any(abs(ly - p) < 13 and abs(cx - q) < 150 for p, q in placed):
            ly += 13
        placed.append((ly, cx))
        out.append(f'<g><title>{esc(tip)}</title><circle cx="{cx:.1f}" cy="{cy:.1f}" r="12" fill="transparent"/>'
                   f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="{c}" stroke="var(--surface-1)" stroke-width="2"/>'
                   f'<text x="{cx + 10:.1f}" y="{ly:.1f}" class="lab">{esc(label)}</text></g>')
    out.append("</svg>")
    return "".join(out)


def heat(v, lo=0, hi=10):
    if v is None:
        return 'class="na"'
    t = max(0, min(1, (v - lo) / (hi - lo)))
    # one hue (blue), light to dark; text flips to white past the middle
    steps = ["#eef5fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
    bg = steps[min(int(t * (len(steps) - 1) + 0.5), len(steps) - 1)]
    return f'style="background:{bg};color:{"#fff" if t > 0.55 else "#191919"}"'


def md(text):
    out, lst = [], False
    for line in text.splitlines():
        line = esc(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        line = re.sub(r"`(.+?)`", r"<code>\1</code>", line)
        if line.startswith("## "):
            out.append(("</ul>" if lst else "") + f"<h3>{line[3:]}</h3>"); lst = False
        elif line.startswith("- "):
            out.append(("" if lst else "<ul>") + f"<li>{line[2:]}</li>"); lst = True
        elif line.strip():
            out.append(("</ul>" if lst else "") + f"<p>{line}</p>"); lst = False
    return "\n".join(out) + ("</ul>" if lst else "")


