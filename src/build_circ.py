"""Membangkitkan logisim/alu4.circ (format Logisim Evolution).

Isi file .circ:
  HA, FA, FA_PG, HS, FS       sel 1 bit
  ADD4, SUB4                  jalur aritmetika terpisah            (baseline)
  ADDSUB4, ADDSUB4_PG         satu adder dipakai bersama           (usulan)
  LOGIC4, LOGIC2              blok logika
  DEC_*, MUX6, MUX5           dekoder opcode dan pemilih hasil
  ALU_BASELINE, ALU_USULAN_V1, ALU_USULAN_V2
  DEMO                        ketiga ALU dengan input yang sama

Semua gerbang memakai ukuran 30 dan semua koordinat kelipatan 10 (grid Logisim).
PERHATIAN: menjalankan skrip ini menimpa logisim/alu4.circ.
"""
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "logisim" / "alu4.circ"
WIRING, GATES, IO, BASE = "0", "1", "2", "3"


class Circ:
    def __init__(self, name):
        self.name, self.items, self.pins = name, [], {}
        self.ports, self.size = {}, (60, 60)

    # --- komponen -------------------------------------------------------
    def comp(self, lib, name, x, y, **attrs):
        a = "".join(f'\n      <a name="{k}" val={quoteattr(str(v))}/>' for k, v in attrs.items())
        libattr = f' lib="{lib}"' if lib else ""
        self.items.append(f'    <comp{libattr} loc="({x},{y})" name="{name}">{a}\n    </comp>')

    def pin(self, label, x, y, w=1, out=False):
        self.pins[label] = (x, y, out)
        self.comp(WIRING, "Pin", x, y, appearance="NewPins", facing="west" if out else "east",
                  label=label, labelloc="east" if out else "west",
                  output=str(out).lower(), width=w)

    def gate(self, kind, x, y, n=2, w=1):
        self.comp(GATES, f"{kind} Gate", x, y, size=30, inputs=n, width=w)

    def inv(self, x, y, w=1, facing="east"):
        self.comp(GATES, "NOT Gate", x, y, facing=facing, size=30, width=w)

    def tunnel(self, label, x, y, w=1, facing="east"):
        self.comp(WIRING, "Tunnel", x, y, facing=facing, label=label, width=w)

    def splitter(self, x, y, n, facing="east"):
        """Splitter n bit, ujung berjarak 20. Mengembalikan koordinat ujung bit 0..n-1."""
        self.comp(WIRING, "Splitter", x, y, appear="center", facing=facing, fanout=n,
                  incoming=n, spacing=2, **{f"bit{i}": i for i in range(n)})
        dx = 20 if facing == "east" else -20
        return [(x + dx, y - 20 * (n // 2) + 20 * i) for i in range(n)]

    def extend(self, x, y, w=4):
        """Menggandakan 1 bit menjadi w bit (hanya kabel, tanpa gerbang)."""
        self.comp(WIRING, "Bit Extender", x, y, in_width=1, out_width=w, type="sign")

    def text(self, s, x, y):
        self.comp(BASE, "Text", x, y, text=s, font="SansSerif bold 14")

    def sub(self, circ, x, y):
        self.comp("", circ.name, x, y)
        return {k: (x + dx, y + dy) for k, (dx, dy) in circ.ports.items()}

    def wire(self, *pts):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if (x1, y1) == (x2, y2):
                continue
            assert x1 == x2 or y1 == y2, (self.name, pts)
            self.items.append(f'    <wire from="({x1},{y1})" to="({x2},{y2})"/>')

    def feed(self, label, port, w=1, d=20):
        """Tunnel di kiri port input."""
        self.tunnel(label, port[0] - d, port[1], w)
        self.wire((port[0] - d, port[1]), port)

    def emit(self, label, port, w=1, d=20):
        """Tunnel di kanan port output."""
        self.tunnel(label, port[0] + d, port[1], w, "west")
        self.wire(port, (port[0] + d, port[1]))

    # --- bentuk simbol saat dipakai sebagai subrangkaian ------------------
    def symbol(self, width, height, **ports):
        self.size, self.ports = (width, height), ports
        assert set(ports) == set(self.pins), (self.name, set(ports) ^ set(self.pins))
        return self

    def xml(self):
        o = [f'  <circuit name="{self.name}">', '    <a name="appearance" val="custom"/>'
             if self.ports else '    <a name="appearance" val="logisim_evolution"/>',
             f'    <a name="circuit" val="{self.name}"/>']
        if self.ports:
            ox, oy = 50, 50
            w, h = self.size
            txt = ('      <text fill="#000000" font-family="SansSerif" font-size="{s}" '
                   'text-anchor="{a}" x="{x}" y="{y}">{t}</text>')
            o.append("    <appear>")
            o.append(f'      <rect fill="#ffffff" height="{h}" stroke="#000000" stroke-width="2" '
                     f'width="{w}" x="{ox}" y="{oy}"/>')
            below = any(dy == h for _, dy in self.ports.values())   # ada port di sisi bawah
            o.append(txt.format(s=10, a="end" if below else "middle",
                                x=ox + w // 2 - (4 if below else 0), y=oy + h + 12, t=self.name))
            for label, (dx, dy) in self.ports.items():
                side = "start" if dx == 0 else "end" if dx == w else "middle"
                tx = ox + dx + {"start": 4, "end": -4, "middle": 0}[side]
                ty = oy + dy + (4 if side != "middle" else 12 if dy == 0 else -4)
                o.append(txt.format(s=9, a=side, x=tx, y=ty, t=label))
            for label, (dx, dy) in self.ports.items():
                px, py, out = self.pins[label]
                r = 5 if out else 4
                o.append(f'      <circ-port dir="{"out" if out else "in"}" height="{2*r}" '
                         f'pin="{px},{py}" width="{2*r}" x="{ox+dx-r}" y="{oy+dy-r}"/>')
            o.append(f'      <circ-anchor facing="east" height="6" width="6" x="{ox-3}" y="{oy-3}"/>')
            o.append("    </appear>")
        return "\n".join(o + self.items + ["  </circuit>"])


# ======================== sel 1 bit ======================================
def half(name, borrow):
    """HA: S=A^B, C=A.B     HS: D=A^B, Bo=A'.B"""
    c = Circ(name)
    s, co = ("D", "Bo") if borrow else ("S", "Co")
    c.pin("A", 60, 60); c.pin("B", 60, 80)
    c.gate("XOR", 240, 70); c.gate("AND", 240, 130)
    c.wire((60, 60), (100, 60), (200, 60)); c.wire((60, 80), (120, 80), (200, 80))
    if borrow:
        c.wire((100, 60), (100, 120), (150, 120)); c.inv(180, 120); c.wire((180, 120), (210, 120))
    else:
        c.wire((100, 60), (100, 120), (210, 120))
    c.wire((120, 80), (120, 140), (210, 140))
    c.pin(s, 300, 70, out=True); c.wire((240, 70), (300, 70))
    c.pin(co, 300, 130, out=True); c.wire((240, 130), (300, 130))
    return c.symbol(60, 60, A=(0, 20), B=(0, 40), **{s: (60, 30), co: (30, 60)})


def full(name, borrow=False, pg=False):
    """FA: S=P^Ci, Co=G+P.Ci  dengan P=A^B, G=A.B
       FS: D=P^Bi, Bo=A'.B+P'.Bi"""
    c = Circ(name)
    s, ci, co = ("D", "Bi", "Bo") if borrow else ("S", "Ci", "Co")
    c.pin("A", 60, 60); c.pin("B", 60, 80); c.pin(ci, 60, 110)
    c.gate("XOR", 200, 70); c.gate("XOR", 340, 80)
    c.gate("AND", 340, 140); c.gate("AND", 340, 200); c.gate("OR", 420, 170)
    c.wire((60, 60), (100, 60), (160, 60)); c.wire((60, 80), (120, 80), (160, 80))
    c.wire((200, 70), (220, 70), (300, 70))
    c.wire((60, 110), (240, 110), (240, 90), (300, 90))
    c.wire((240, 110), (240, 150), (310, 150))
    if borrow:
        c.wire((220, 70), (220, 130), (260, 130)); c.inv(290, 130); c.wire((290, 130), (310, 130))
        c.wire((100, 60), (100, 190), (260, 190)); c.inv(290, 190); c.wire((290, 190), (310, 190))
    else:
        c.wire((220, 70), (220, 130), (310, 130))
        c.wire((100, 60), (100, 190), (310, 190))
    c.wire((120, 80), (120, 210), (310, 210))
    c.wire((340, 140), (360, 140), (360, 160), (390, 160))
    c.wire((340, 200), (360, 200), (360, 180), (390, 180))
    c.pin(s, 480, 80, out=True); c.wire((340, 80), (480, 80))
    c.pin(co, 480, 170, out=True); c.wire((420, 170), (480, 170))
    ports = {"A": (0, 20), "B": (0, 40), ci: (30, 0), co: (30, 60), s: (60, 30)}
    if pg:
        c.pin("P", 480, 30, out=True); c.wire((220, 70), (220, 30), (480, 30))
        c.pin("G", 480, 230, out=True); c.wire((360, 200), (360, 230), (480, 230))
        ports.update(P=(60, 10), G=(60, 50))
    return c.symbol(60, 60, **ports)


# ======================== blok 4 bit =====================================
def collect(c, pts, label, x, yc, xpin):
    """Menggabungkan 4 sinyal 1 bit menjadi bus; pts urut dari atas ke bawah."""
    e = c.splitter(x, yc, 4, "west")
    ex = e[0][0]
    for (px, py), (_, ey), tx in zip(pts, e, (ex - 20, ex - 40, ex - 40, ex - 20)):
        c.wire((px, py), (tx, py), (tx, ey), (ex, ey))
    c.pin(label, xpin, yc, 4, True); c.wire((x, yc), (xpin, yc))


def chain(name, first, cell, sub=False, pg=False):
    """Rantai ripple 4 bit. sub=True menambah XOR pada B dan Ci0 = SUB."""
    c = Circ(name)
    res = "D" if "D" in cell.pins else "S"
    ci, co = ("Bi", "Bo") if res == "D" else ("Ci", "Co")
    c.pin("A", 60, 100, 4)
    for i, p in enumerate(c.splitter(100, 100, 4)):
        c.emit(f"A{i}", p)
    c.wire((60, 100), (100, 100))
    x = 340
    if sub:
        x = 480
        c.pin("B", 60, 240, 4); c.pin("SUB", 60, 280)
        c.wire((60, 240), (200, 240))
        c.wire((60, 280), (80, 280), (120, 280)); c.extend(160, 280)
        c.wire((160, 280), (180, 280), (180, 260), (200, 260))
        c.gate("XOR", 240, 250, w=4)
        c.wire((240, 250), (280, 250))
        for i, p in enumerate(c.splitter(280, 250, 4)):
            c.emit(f"X{i}", p)
        c.wire((80, 280), (80, 320)); c.tunnel("SUB", 80, 320, 1, "north")
    else:
        c.pin("B", 60, 240, 4); c.wire((60, 240), (100, 240))
        for i, p in enumerate(c.splitter(100, 240, 4)):
            c.emit(f"B{i}", p)
    cells = []
    for i in range(4):
        p = c.sub(first if i == 0 else cell, x, 60 + 100 * i)
        c.feed(f"A{i}", p["A"]); c.feed(f"{'X' if sub else 'B'}{i}", p["B"])
        if i:
            c.wire(cells[-1][co], p[ci])
        cells.append(p)
    if sub:
        cx, cy = cells[0][ci]
        c.tunnel("SUB", cx, cy - 20, 1, "south"); c.wire((cx, cy - 20), (cx, cy))
    cx, cy = cells[3][co]
    c.pin(co, x + 360 if pg else x + 220, cy + 30, out=True)
    c.wire((cx, cy), (cx, cy + 30), (x + 360 if pg else x + 220, cy + 30))
    if pg:
        for k, yc in (("P", 100), (res, 240), ("G", 380)):
            for i, p in enumerate(cells):
                c.emit(f"{k}{i}", p[k])
            for i, e in enumerate(c.splitter(x + 280, yc, 4, "west")):
                c.feed(f"{k}{i}", e)
            c.pin(k, x + 360, yc, 4, True); c.wire((x + 280, yc), (x + 360, yc))
    else:
        collect(c, [p[res] for p in cells], res, x + 180, 240, x + 220)
    ports = {"A": (0, 20), "B": (0, 40)}
    if sub:
        ports["SUB"] = (0, 60)
    if pg:
        ports.update(G=(120, 20), P=(120, 40), S=(120, 60), Co=(120, 80))
        return c.symbol(120, 100, **ports)
    ports.update({res: (120, 20), co: (120, 40)})
    return c.symbol(120, 80, **ports)


def logic4():
    c = Circ("LOGIC4")
    c.pin("A", 60, 60, 4); c.pin("B", 60, 80, 4)
    c.wire((60, 60), (100, 60), (170, 60)); c.wire((60, 80), (120, 80), (170, 80))
    for i, (k, g) in enumerate((("AND", "AND"), ("OR", "OR"), ("XOR", "XOR"))):
        y = 70 + 60 * i
        c.gate(g, 200, y, w=4)
        if i:
            xin = 160 if g == "XOR" else 170
            c.wire((100, y - 70), (100, y - 10)) if i > 1 else c.wire((100, 60), (100, y - 10))
            c.wire((100, y - 10), (xin, y - 10))
            c.wire((120, y - 50), (120, y + 10)); c.wire((120, y + 10), (xin, y + 10))
        c.pin(k, 260, y, 4, True); c.wire((200, y), (260, y))
    c.wire((100, 180), (100, 250), (170, 250)); c.inv(200, 250, 4)
    c.pin("NOTA", 260, 250, 4, True); c.wire((200, 250), (260, 250))
    return c.symbol(120, 100, A=(0, 20), B=(0, 40), AND=(120, 20), OR=(120, 40),
                    XOR=(120, 60), NOTA=(120, 80))


def logic2():
    """AND dan XOR tidak ada di sini karena diambil dari G dan P milik adder."""
    c = Circ("LOGIC2")
    c.pin("A", 60, 60, 4); c.pin("B", 60, 80, 4)
    c.wire((60, 60), (100, 60), (170, 60)); c.wire((60, 80), (170, 80))
    c.gate("OR", 200, 70, w=4); c.pin("OR", 260, 70, 4, True); c.wire((200, 70), (260, 70))
    c.wire((100, 60), (100, 130), (170, 130)); c.inv(200, 130, 4)
    c.pin("NOTA", 260, 130, 4, True); c.wire((200, 130), (260, 130))
    return c.symbol(120, 100, A=(0, 20), B=(0, 40), OR=(120, 40), NOTA=(120, 80))


def decoder(name, terms, sub_from_op0=False):
    """terms: {nama_output: pola} dengan pola OP2 OP1 OP0, '-' = tidak dipakai."""
    c = Circ(name)
    c.pin("OP", 60, 60, 3); c.wire((60, 60), (100, 60))
    ends = c.splitter(100, 60, 3)                  # bit0, bit1, bit2 pada y=40,60,80
    rail = {}
    for k, (ex, ey) in enumerate(ends):
        rail[k, "1"], rail[k, "0"] = 160 + 80 * k, 200 + 80 * k
    rows, uses = [], {}
    for i, (label, pat) in enumerate(terms.items()):
        y = 180 + 50 * i
        lits = [(2 - j, ch) for j, ch in enumerate(pat) if ch != "-"]
        off = {2: (-10, 10), 3: (-10, 0, 10)}[len(lits)]
        for lit, d in zip(lits, off):
            uses.setdefault(lit, []).append(y + d)
            c.wire((rail[lit], y + d), (450, y + d))
        c.gate("AND", 480, y, len(lits))
        c.pin(label, 540, y, out=True); c.wire((480, y), (540, y))
        rows.append(y)
    if sub_from_op0:                               # SUB = OP0, hanya kabel
        y = rows[-1] + 40
        uses.setdefault((0, "1"), []).append(y)
        c.pin("SUB", 540, y, out=True); c.wire((rail[0, "1"], y), (540, y))
    for k, (ex, ey) in enumerate(ends):
        xt, xn = rail[k, "1"], rail[k, "0"]
        if (k, "1") in uses:
            c.wire((ex, ey), (xt, ey)); start = xt
            ys = [ey] + uses[k, "1"]
            for a, b in zip(ys, ys[1:]):
                c.wire((xt, a), (xt, b))
        else:
            start = ex
        if (k, "0") in uses:
            c.wire((start, ey), (xn, ey), (xn, 110)); c.inv(xn, 140, facing="south")
            ys = [140] + uses[k, "0"]
            for a, b in zip(ys, ys[1:]):
                c.wire((xn, a), (xn, b))
    outs = [k for k in c.pins if k != "OP"]
    return c.symbol(100, 20 * len(outs) + 20, OP=(0, 20),
                    **{k: (100, 20 + 20 * i) for i, k in enumerate(outs)})


def mux(name, data):
    """Pemilih AND-OR one-hot. Masukan aritmetika diberi jalur OR terpendek."""
    c = Circ(name)
    for i, d in enumerate(data):
        y = 80 + 60 * i
        c.pin(f"D_{d}", 60, y - 10, 4); c.wire((60, y - 10), (270, y - 10))
        c.pin(f"S_{d}", 60, y + 10); c.wire((60, y + 10), (160, y + 10))
        c.extend(200, y + 10); c.wire((200, y + 10), (270, y + 10))
        c.gate("AND", 300, y, w=4)

    def join(a, b, x, y):
        (ax, ay), (bx, by) = a, b
        mx = x - 60
        c.gate("OR", x, y, w=4)
        c.wire((ax, ay), (mx, ay), (mx, y - 10), (x - 30, y - 10))
        c.wire((bx, by), (mx, by), (mx, y + 10), (x - 30, y + 10))
        return x, y

    r = [(300, 80 + 60 * i) for i in range(len(data))]
    logic = join(join(r[0], r[1], 380, 110), join(r[2], r[3], 380, 230), 460, 170)
    arith = r[4] if len(data) == 5 else join(r[4], r[5], 380, 350)
    x, y = join(logic, arith, 540, 260)
    c.pin("Y", 600, y, 4, True); c.wire((x, y), (600, y))
    n = len(data)
    return c.symbol(100, 40 * n + 20, Y=(100, 60),
                    **{f"D_{d}": (0, 20 + 20 * i) for i, d in enumerate(data)},
                    **{f"S_{d}": (0, 20 + 20 * (n + i)) for i, d in enumerate(data)})


# ======================== ALU ============================================
def alu_frame(name, dec, title):
    c = Circ(name)
    c.text(title, 400, 30)
    for k, (lab, w) in enumerate((("A", 4), ("B", 4), ("OP", 3))):
        c.pin(lab, 60, 80 + 40 * k, w); c.emit(lab, (60, 80 + 40 * k), w, 40)
    p = c.sub(dec, 100, 240); c.feed("OP", p["OP"], 3)
    for k in dec.ports:
        if k != "OP":
            c.emit(k, p[k])
    return c


def alu_end(c, mx, at=(680, 60)):
    m = c.sub(mx, *at)
    for k, pt in m.items():
        if k.startswith("S_"):
            c.feed(k, pt)
    c.pin("Y", 880, m["Y"][1], 4, True); c.wire(m["Y"], (880, m["Y"][1]))
    return m


SYM = dict(A=(0, 20), B=(0, 40), OP=(0, 60), Y=(140, 20), F=(140, 60))


def alu_baseline(dec, add4, sub4, log, mx):
    c = alu_frame("ALU_BASELINE", dec, "BASELINE: ADD dan SUB memakai rangkaian terpisah")
    L, P, Q = c.sub(log, 340, 60), c.sub(add4, 340, 200), c.sub(sub4, 340, 320)
    for blk in (L, P, Q):
        c.feed("A", blk["A"], 4); c.feed("B", blk["B"], 4)
    m = alu_end(c, mx)
    for k in ("AND", "OR", "XOR", "NOTA"):
        c.wire(L[k], m[f"D_{k}"])
    c.wire(P["S"], (500, P["S"][1]), (500, m["D_ADD"][1]), m["D_ADD"])
    c.wire(Q["D"], (560, Q["D"][1]), (560, m["D_SUB"][1]), m["D_SUB"])
    c.emit("CARRY", P["Co"]); c.emit("BORROW", Q["Bo"])
    c.gate("AND", 720, 400); c.feed("S_ADD", (690, 390)); c.feed("CARRY", (690, 410))
    c.gate("AND", 720, 460); c.feed("S_SUB", (690, 450)); c.feed("BORROW", (690, 470))
    c.gate("OR", 800, 430)
    c.wire((720, 400), (740, 400), (740, 420), (770, 420))
    c.wire((720, 460), (740, 460), (740, 440), (770, 440))
    c.pin("F", 880, 430, out=True); c.wire((800, 430), (880, 430))
    return c.symbol(140, 80, **SYM)


def alu_shared(name, title, dec, addsub, log, mx):
    c = alu_frame(name, dec, title)
    L, P = c.sub(log, 340, 60), c.sub(addsub, 340, 200)
    for blk in (L, P):
        c.feed("A", blk["A"], 4); c.feed("B", blk["B"], 4)
    c.feed("SUB", P["SUB"])
    m = alu_end(c, mx)
    for k in ("AND", "OR", "XOR", "NOTA"):
        if k in L:
            c.wire(L[k], m[f"D_{k}"])
    if "P" in P:                                    # V2: AND <- G, XOR <- P
        c.wire(P["G"], (500, P["G"][1]), (500, m["D_AND"][1]), m["D_AND"])
        c.wire(P["P"], (520, P["P"][1]), (520, m["D_XOR"][1]), m["D_XOR"])
    c.wire(P["S"], (540, P["S"][1]), (540, m["D_ARITH"][1]), m["D_ARITH"])
    c.emit("CARRY", P["Co"])
    c.gate("XOR", 720, 400); c.feed("CARRY", (680, 390)); c.feed("SUB", (680, 410))
    c.gate("AND", 800, 410)
    c.wire((720, 400), (770, 400)); c.wire((740, 420), (770, 420))
    c.tunnel("S_ARITH", 740, 440, 1, "north"); c.wire((740, 440), (740, 420))
    c.pin("F", 880, 410, out=True); c.wire((800, 410), (880, 410))
    return c.symbol(140, 80, **SYM)


def demo(alus):
    c = Circ("DEMO")
    c.text("DEMO: tiga ALU menerima input yang sama", 400, 30)
    c.text("OP: 000 ADD  001 SUB  010 AND  011 OR  100 XOR  101 NOT A", 400, 60)
    for k, (lab, w) in enumerate((("A", 4), ("B", 4), ("OP", 3))):
        c.pin(lab, 80, 120 + 40 * k, w); c.emit(lab, (80, 120 + 40 * k), w, 40)
    for i, (tag, alu) in enumerate(alus.items()):
        p = c.sub(alu, 300, 120 + 160 * i)
        c.feed("A", p["A"], 4); c.feed("B", p["B"], 4); c.feed("OP", p["OP"], 3)
        yx, yy = p["Y"]; fx, fy = p["F"]
        c.wire(p["Y"], (540, yy), (660, yy)); c.pin(f"Y_{tag}", 660, yy, 4, True)
        c.wire(p["F"], (600, fy), (660, fy)); c.pin(f"F_{tag}", 660, fy, out=True)
        c.comp(IO, "Hex Digit Display", 540, yy)
        c.wire((600, fy), (600, fy + 20)); c.comp(IO, "LED", 600, fy + 20)
    return c


def build():
    HA, HS = half("HA", False), half("HS", True)
    FA, FS = full("FA"), full("FS", borrow=True)
    FA_PG = full("FA_PG", pg=True)
    ADD4, SUB4 = chain("ADD4", HA, FA), chain("SUB4", HS, FS)
    AS, ASPG = chain("ADDSUB4", FA, FA, sub=True), chain("ADDSUB4_PG", FA_PG, FA_PG, sub=True, pg=True)
    L4, L2 = logic4(), logic2()
    logic = {"S_AND": "010", "S_OR": "011", "S_XOR": "100", "S_NOTA": "101"}
    DB = decoder("DEC_BASELINE", {**logic, "S_ADD": "000", "S_SUB": "001"})
    D1 = decoder("DEC_V1", {**logic, "S_ARITH": "00-", "SUB": "001"})
    D2 = decoder("DEC_V2", {**logic, "S_ARITH": "00-"}, sub_from_op0=True)
    M6 = mux("MUX6", ["AND", "OR", "XOR", "NOTA", "ADD", "SUB"])
    M5 = mux("MUX5", ["AND", "OR", "XOR", "NOTA", "ARITH"])
    B = alu_baseline(DB, ADD4, SUB4, L4, M6)
    V1 = alu_shared("ALU_USULAN_V1", "USULAN V1: satu adder bersama, SUB dari dekoder", D1, AS, L4, M5)
    V2 = alu_shared("ALU_USULAN_V2", "USULAN V2: SUB = OP0, AND/XOR diambil dari G/P adder", D2, ASPG, L2, M5)
    D = demo({"BASE": B, "V1": V1, "V2": V2})
    circs = [D, B, V1, V2, ADD4, SUB4, AS, ASPG, L4, L2, DB, D1, D2, M6, M5, HA, FA, FA_PG, HS, FS]
    head = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
            '<project source="3.8.0" version="1.0">',
            '  This file is intended to be loaded by Logisim-evolution '
            '(https://github.com/logisim-evolution/).',
            '  <lib desc="#Wiring" name="0"/>', '  <lib desc="#Gates" name="1"/>',
            '  <lib desc="#I/O" name="2"/>', '  <lib desc="#Base" name="3"/>',
            '  <main name="DEMO"/>']
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(head + [x.xml() for x in circs] + ["</project>", ""]), encoding="utf-8")


if __name__ == "__main__":
    build()
    print("Ditulis:", OUT)
