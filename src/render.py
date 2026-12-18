"""Menggambar isi alu4.circ menjadi PNG di docs/ (butuh matplotlib).

Dipakai untuk diagram laporan; tampilannya mendekati Logisim, bukan tangkapan layarnya.
"""
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, Polygon, Rectangle

from circ_sim import KINDS, ROOT, load, ports_of

INK, WIRE, BUS = "#222222", "#1b7f3b", "#1f4e8c"


def draw_gate(ax, kind, x, y):
    if kind == "AND":
        ax.plot([x - 15, x - 30, x - 30, x - 15], [y - 15, y - 15, y + 15, y + 15], color=INK, lw=1.5)
        ax.add_patch(Arc((x - 15, y), 30, 30, theta1=-90, theta2=90, color=INK, lw=1.5))
    else:
        ts = [i / 20 for i in range(21)]
        def curve(p0, p1, p2):
            ax.plot([(1-t)**2*p0[0] + 2*t*(1-t)*p1[0] + t*t*p2[0] for t in ts],
                    [(1-t)**2*p0[1] + 2*t*(1-t)*p1[1] + t*t*p2[1] for t in ts], color=INK, lw=1.5)
        curve((x - 30, y - 15), (x - 10, y - 15), (x, y))
        curve((x - 30, y + 15), (x - 10, y + 15), (x, y))
        curve((x - 30, y - 15), (x - 22, y), (x - 30, y + 15))
        if kind == "XOR":
            curve((x - 35, y - 15), (x - 27, y), (x - 35, y + 15))
            for d in (-10, 10):
                ax.plot([x - 40, x - 33], [y + d, y + d], color=INK, lw=1)


def render(defs, name, out):
    d = defs[name]
    fig, ax = plt.subplots()
    ends = Counter()
    wide = {}
    comps = [(n, loc, at, ports_of(defs, n, loc, at)) for n, loc, at in d.comps]
    for *_, ps in comps:
        for _, p, w in ps:
            wide[p] = w
            ends[p] += 1
    # lebar kabel: sebarkan dari port ke kabel yang bersambungan
    ws = list(d.wires)
    for _ in range(len(ws)):
        before = len(wide)
        for a, b in ws:
            on = [p for p in wide if min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
                  and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])]
            if on:
                wide.setdefault(a, wide[on[0]]); wide.setdefault(b, wide[on[0]])
        if len(wide) == before:
            break
    for a, b in ws:
        bus = wide.get(a, 1) > 1
        ax.plot([a[0], b[0]], [a[1], b[1]], color=BUS if bus else WIRE, lw=2.6 if bus else 1.3, zorder=1)
        ends[a] += 1; ends[b] += 1
    for a, b in ws:                       # titik sambung di tengah kabel lain
        for p in (a, b):
            for c, e in ws:
                if p not in (c, e) and min(c[0], e[0]) <= p[0] <= max(c[0], e[0]) \
                        and min(c[1], e[1]) <= p[1] <= max(c[1], e[1]):
                    ends[p] = 3
    for p, k in ends.items():
        if k > 2:
            ax.add_patch(Circle(p, 3, color=BUS if wide.get(p, 1) > 1 else WIRE, zorder=3))
    for n, (x, y), at, ps in comps:
        f = at.get("facing", "east")
        if n in KINDS:
            draw_gate(ax, KINDS[n], x, y)
            if int(at.get("width", 1)) > 1:
                ax.text(x - 17, y, f"×{at['width']}", fontsize=7, ha="center", va="center")
        elif n == "NOT Gate":
            tri = [(-30, -9), (-30, 9), (-9, 0)] if f == "east" else [(-9, -30), (9, -30), (0, -9)]
            ax.add_patch(Polygon([(x + a, y + b) for a, b in tri], fill=False, ec=INK, lw=1.5))
            ax.add_patch(Circle((x - 5, y) if f == "east" else (x, y - 5), 4, fill=False, ec=INK, lw=1.3))
            if int(at.get("width", 1)) > 1:
                ax.text(x - 23, y, f"×{at['width']}", fontsize=6, ha="center", va="center")
        elif n == "Pin":
            isout = ps and d.pins[at["label"]][2]
            cx = x + 10 if isout else x - 10
            ax.add_patch(Rectangle((cx - 10, y - 8), 20, 16, fc="#e8eef6" if not isout else "#f6ece0", ec=INK, lw=1.4))
            w = int(at.get("width", 1))
            ax.text(cx, y, str(w), fontsize=7, ha="center", va="center", color="#555")
            ax.text(cx + (15 if isout else -15), y, at["label"], fontsize=10, weight="bold",
                    ha="left" if isout else "right", va="center")
        elif n == "Tunnel":
            ha, va, dx, dy = {"east": ("right", "center", -5, 0), "west": ("left", "center", 5, 0),
                              "north": ("center", "top", 0, 6), "south": ("center", "bottom", 0, -6)}[f]
            ax.text(x + dx, y + dy, at["label"], fontsize=7.5, ha=ha, va=va,
                    bbox=dict(boxstyle="round,pad=0.2", fc="#fff8d6", ec="#9a8a3a", lw=.7), zorder=4)
        elif n == "Splitter":
            sx = x + (10 if f == "east" else -10)
            ys = [p[1] for _, p, _ in ps[1:]]
            ax.plot([x, sx], [y, y], color=INK, lw=3)
            ax.plot([sx, sx], [min(ys + [y]), max(ys + [y])], color=INK, lw=3)
            for i, (_, p, _) in enumerate(ps[1:]):
                ax.plot([sx, p[0]], [p[1], p[1]], color=INK, lw=1.2)
                ax.text((sx + p[0]) / 2, p[1] - 2, str(i), fontsize=6, ha="center", va="bottom")
        elif n == "Bit Extender":
            ax.add_patch(Rectangle((x - 40, y - 9), 40, 18, fc="white", ec=INK, lw=1.2, zorder=2))
            ax.text(x - 20, y, "1→4", fontsize=7, ha="center", va="center", zorder=4)
        elif n in defs:
            s = defs[n]
            bw, bh = s.box
            ax.add_patch(Rectangle((x, y), bw, bh, fc="white", ec=INK, lw=1.8, zorder=2))
            below = any(dy == bh for _, dy in s.ports.values())
            ax.text(x + bw / 2 - (4 if below else 0), y + bh + 4, n, fontsize=8.5, weight="bold",
                    ha="right" if below else "center", va="top", zorder=4)
            for lab, (dx, dy) in s.ports.items():
                ha, va = ("left", "center") if dx == 0 else ("right", "center") if dx == bw else \
                    ("center", "top" if dy == 0 else "bottom")
                ox = 4 if dx == 0 else -4 if dx == bw else 0
                oy = 0 if va == "center" else 3 if dy == 0 else -3
                ax.text(x + dx + ox, y + dy + oy, lab, fontsize=7, ha=ha, va=va, zorder=4)
        elif n == "Hex Digit Display":
            ax.add_patch(Rectangle((x - 15, y - 60), 40, 60, fc="#eeeeee", ec=INK, zorder=2))
            ax.text(x + 5, y - 30, "8", fontsize=20, color="#b03030", ha="center", va="center", zorder=4)
        elif n == "LED":
            ax.add_patch(Circle((x + 10, y), 9, fc="#d05050", ec=INK, zorder=2))
        elif n == "Text":
            ax.text(x, y, at["text"], fontsize=11, weight="bold", ha="center")
    ax.set_aspect("equal"); ax.axis("off"); ax.autoscale(); ax.margins(0.03)
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    ax.set_xlim(x0 - 45, x1 + 45); ax.set_ylim(max(y0, y1) + 12, min(y0, y1) - 5)
    fig.set_size_inches((x1 - x0 + 90) / 72, (abs(y1 - y0) + 17) / 72)
    fig.savefig(out, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    defs = load()
    (ROOT / "docs").mkdir(exist_ok=True)
    for name in defs:
        render(defs, name, ROOT / "docs" / f"{name}.png")
    print(f"{len(defs)} gambar ditulis ke docs/")


if __name__ == "__main__":
    main()
