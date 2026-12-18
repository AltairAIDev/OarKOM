"""Pembaca dan simulator netlist Logisim Evolution (.circ) untuk project ALU 4 bit.

Skrip membaca kabel, tunnel, splitter, extender, dan subrangkaian dari file .circ, lalu
meratakannya menjadi daftar gerbang 2 input. Jumlah gerbang, kedalaman, dan hasil uji
berasal dari rangkaian itu sendiri, bukan dari angka yang diketik manual.

Asumsi model:
  - gerbang n input dihitung sebagai (n-1) gerbang 2 input (pohon seimbang);
  - komponen selebar w bit dihitung w kali;
  - tiap gerbang berdelay 1 satuan; kabel, splitter, dan extender 0.
  Satuan ini BUKAN waktu fisik.

Contoh: python src/circ_sim.py SUB 0101 0011
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
OPCODES = CONFIG["opcodes"]
KINDS = {"AND Gate": "AND", "OR Gate": "OR", "XOR Gate": "XOR"}
FUNC = {"AND": lambda a, b: a & b, "OR": lambda a, b: a | b,
        "XOR": lambda a, b: a ^ b, "NOT": lambda a, b: a ^ 1}
IGNORED = {"Text", "LED", "Hex Digit Display", "Probe"}


class CircError(Exception):
    pass


def golden(op, a, b):
    """Model acuan dari spesifikasi. F = carry (ADD) atau borrow (SUB), selain itu 0."""
    if op == 0:
        return (a + b) & 15, (a + b) >> 4
    if op == 1:
        return (a - b) & 15, int(a < b)
    return {2: a & b, 3: a | b, 4: a ^ b, 5: ~a & 15}.get(op, 0), 0


def _pt(s):
    return tuple(int(v) for v in re.findall(r"-?\d+", s))


def _rot(dx, dy, facing):
    return {"east": (dx, dy), "west": (-dx, dy),
            "south": (dy, dx), "north": (dy, -dx)}[facing]


class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


class CircuitDef:
    """Satu <circuit>: komponen, kabel, dan letak port simbolnya."""

    def __init__(self, el):
        self.name = el.get("name")
        self.wires = [(_pt(w.get("from")), _pt(w.get("to"))) for w in el.findall("wire")]
        self.comps = []
        for c in el.findall("comp"):
            at = {a.get("name"): a.get("val", a.text) for a in c.findall("a")}
            self.comps.append((c.get("name"), _pt(c.get("loc")), at))
        self.pins = {}                    # label -> (lokasi, lebar, output?)
        for n, loc, at in self.comps:
            if n == "Pin":
                out = at.get("type") == "output" or at.get("output") == "true"
                self.pins[at.get("label")] = (loc, int(at.get("width", 1)), out)
        self.ports = {}                   # label -> offset terhadap anchor
        self.box = (0, 0)                 # ukuran kotak simbol (untuk render.py)
        ap = el.find("appear")
        if ap is not None:
            r = ap.find("rect")
            if r is not None:
                self.box = (float(r.get("width")), float(r.get("height")))
            def centre(e):
                return tuple(round(float(e.get(k)) + float(e.get(s, 0)) / 2)
                             for k, s in (("x", "width"), ("y", "height")))
            ax, ay = centre(ap.find("circ-anchor"))
            by_loc = {p[0]: lab for lab, p in self.pins.items()}
            for e in ap.findall("circ-port"):
                x, y = centre(e)
                self.ports[by_loc[_pt(e.get("pin"))]] = (x - ax, y - ay)


def load(path=None):
    root = ET.parse(path or ROOT / CONFIG["circ_file"]).getroot()
    return {c.get("name"): CircuitDef(c) for c in root.findall("circuit")}


def ports_of(defs, name, loc, at):
    """Daftar (nama_port, titik, lebar) sesuai geometri Logisim Evolution."""
    x, y = loc
    face = at.get("facing")
    w = int(at.get("width", 1))
    if name in ("Pin", "Tunnel"):
        return [("io", loc, w)]
    if name in KINDS:
        n, size = int(at.get("inputs", 2)), int(at.get("size", 50))
        if any(k.startswith("negate") and v == "true" for k, v in at.items()):
            raise CircError("input gerbang dengan negasi tidak didukung")
        if n > 3:
            raise CircError("gerbang lebih dari 3 input tidak didukung")
        step = 10 if size < 40 else 20 if size < 60 or n == 2 else 30
        if n == 2 and size >= 60:
            step = 20
        ys = (-step, step) if n == 2 else (-step, 0, step)
        dx = -(size + (10 if name == "XOR Gate" else 0))
        pts = [_rot(dx, dy, face or "east") for dy in ys]
        return [("out", loc, w)] + [(f"in{i}", (x + a, y + b), w) for i, (a, b) in enumerate(pts)]
    if name == "NOT Gate":
        a, b = _rot(-int(at.get("size", 30)), 0, face or "east")
        return [("out", loc, w), ("in0", (x + a, y + b), w)]
    if name == "Bit Extender":
        if face not in (None, "east") or at.get("type", "sign") != "sign" or int(at["in_width"]) != 1:
            raise CircError("Bit Extender harus 1 bit, tipe sign, menghadap timur")
        return [("out", loc, int(at["out_width"])), ("in0", (x - 40, y), 1)]
    if name == "Splitter":
        n, wi = int(at.get("fanout", 2)), int(at.get("incoming", 2))
        gap, ap = 10 * int(at.get("spacing", 1)), at.get("appear", "left")
        m = {"east": 1, "west": -1}[face or "east"]
        j = {"center": 0, "legacy": 0, "right": 1, "left": -1}[ap]
        y0 = -gap * (n // 2) if j == 0 else 10 if m * j > 0 else -(10 + gap * (n - 1))
        bits = [at.get(f"bit{i}", str(i)) for i in range(wi)]
        return [("bus", loc, wi)] + [(f"e{i}", (x + 20 * m, y + y0 + gap * i), bits.count(str(i)))
                                     for i in range(n)]
    if name in defs:
        if face not in (None, "east"):
            raise CircError("subrangkaian harus menghadap timur")
        d = defs[name]
        return [(lab, (x + dx, y + dy), d.pins[lab][1]) for lab, (dx, dy) in d.ports.items()]
    if name in IGNORED:
        return []
    raise CircError(f"komponen tidak didukung: {name}")


class Netlist:
    """Rangkaian rata: daftar gerbang 2 input, terurut secara topologis."""

    def __init__(self, defs, top):
        self.top, self.uf, raw = top, UF(), []
        self.defs = defs
        self._flatten(top, "", raw)
        f = self.uf.find
        ids = {}
        nid = lambda node: ids.setdefault(f(node), len(ids))
        self.inputs, self.outputs = {}, {}
        for lab, (_, w, out) in defs[top].pins.items():
            (self.outputs if out else self.inputs)[lab] = [nid((top + ":" + lab, b)) for b in range(w)]
        gates, self.path = [], []
        tmp = 0
        for kind, outn, ins, path in raw:
            layer = [nid(i) for i in ins]
            while len(layer) > 2:         # uraikan gerbang n input menjadi 2 input
                ids["tmp", tmp] = len(ids)
                gates.append((kind, ids["tmp", tmp], layer[0], layer[1], path))
                layer = layer[2:] + [ids["tmp", tmp]]
                tmp += 1
            gates.append((kind, nid(outn), layer[0], layer[-1], path))
        self.n = len(ids)
        self._order(gates)

    # --- ekstraksi ------------------------------------------------------
    def _flatten(self, name, path, raw):
        d, defs, uf = self.defs[name], self.defs, UF()
        comps = [(n, at, ports_of(defs, n, loc, at)) for n, loc, at in d.comps]
        points = {p for _, _, ps in comps for _, p, _ in ps} | {p for w in d.wires for p in w}
        for (a, b) in d.wires:            # titik yang menempel di kabel = tersambung
            (x1, x2), (y1, y2) = sorted((a[0], b[0])), sorted((a[1], b[1]))
            for p in points:
                if x1 <= p[0] <= x2 and y1 <= p[1] <= y2:
                    uf.union(p, a)
        for n, at, ps in comps:
            if n == "Tunnel":
                uf.union(ps[0][1], ("tunnel", at.get("label")))
        width, count = {}, Counter()
        for n, at, ps in comps:
            for lab, p, w in ps:
                r = uf.find(p)
                if width.setdefault(r, w) != w:
                    raise CircError(f"{name}: lebar bit tidak cocok di {p} ({width[r]} vs {w})")
                count[r] += 1
        for n, at, ps in comps:
            for lab, p, w in ps:
                if count[uf.find(p)] < 2 and n != "Splitter":
                    raise CircError(f"{name}: port {n}.{lab} di {p} tidak tersambung")
        node = lambda p, b: ((path, name, uf.find(p)), b)
        join = self.uf.union
        for i, (n, at, ps) in enumerate(comps):
            if n == "Pin":
                for b in range(ps[0][2]):
                    pre = path + ":" if path else name + ":"
                    join((pre + at["label"], b), node(ps[0][1], b))
            elif n in KINDS or n == "NOT Gate":
                for b in range(ps[0][2]):
                    raw.append((KINDS.get(n, "NOT"), node(ps[0][1], b),
                                [node(p, b) for _, p, _ in ps[1:]], path or name))
            elif n == "Bit Extender":
                for b in range(ps[0][2]):
                    join(node(ps[0][1], b), node(ps[1][1], 0))
            elif n == "Splitter":
                used = Counter()
                for b in range(ps[0][2]):
                    e = at.get(f"bit{b}", str(b))
                    if e != "none":
                        join(node(ps[0][1], b), node(ps[1 + int(e)][1], used[e]))
                        used[e] += 1
            elif n in defs:
                sub = f"{path or name}/{n}#{i}"
                for lab, p, w in ps:
                    for b in range(w):
                        join((sub + ":" + lab, b), node(p, b))
                self._flatten(n, sub, raw)

    def _order(self, gates):
        driver = {}
        for g in gates:
            if g[1] in driver:
                raise CircError(f"dua gerbang menggerakkan net yang sama di {g[4]}")
            driver[g[1]] = g
        src = {i for v in self.inputs.values() for i in v}
        if src & set(driver):
            raise CircError("pin input ikut digerakkan oleh gerbang")
        done, order, state = set(src), [], {}

        def visit(net):
            stack = [net]
            while stack:
                k = stack[-1]
                if k in done:
                    stack.pop()
                    continue
                if k not in driver:
                    raise CircError("ada input gerbang atau output yang tidak digerakkan (floating)")
                todo = [i for i in driver[k][2:4] if i not in done]
                if not todo:
                    done.add(k); order.append(driver[k]); stack.pop()
                elif state.get(k):
                    raise CircError("terdapat loop kombinasional")
                else:
                    state[k] = True
                    stack += todo
        for v in self.outputs.values():
            for net in v:
                visit(net)
        self.gates = order
        self.dead = len(gates) - len(order)   # gerbang yang tidak memengaruhi output
        self.fan = defaultdict(list)
        for i, g in enumerate(order):
            for s in set(g[2:4]):
                self.fan[s].append(i)

    # --- metrik statis ----------------------------------------------------
    def counts(self):
        return Counter(g[0] for g in self.gates)

    def cost(self):
        return sum(CONFIG["nand2_equivalent"][g[0]] for g in self.gates)

    def depth(self, weights=None):
        """Kedalaman topologis tiap output; bobot bawaan 1 per gerbang."""
        lv = defaultdict(int)
        for k, o, a, b, _ in self.gates:
            lv[o] = max(lv[a], lv[b]) + (weights[k] if weights else 1)
        return {lab: max(lv[n] for n in v) for lab, v in self.outputs.items()}

    def critical_path(self):
        lv, drv = defaultdict(int), {g[1]: g for g in self.gates}
        for _, o, a, b, _ in self.gates:
            lv[o] = max(lv[a], lv[b]) + 1
        net = max((n for v in self.outputs.values() for n in v), key=lambda n: lv[n])
        path = []
        while net in drv:
            k, _, a, b, where = drv[net]
            path.append(f"{k}@{re.sub('#[0-9]+', '', where.split('/', 1)[-1])}")
            net = a if lv[a] >= lv[b] else b
        start = [f"{lab}{i}" for lab, v in self.inputs.items() for i, n in enumerate(v) if n == net]
        return (start or ["?"]) + path[::-1]

    # --- simulasi ---------------------------------------------------------
    def _drive(self, val, **inp):
        for lab, v in inp.items():
            for i, n in enumerate(self.inputs[lab]):
                val[n] = v >> i & 1

    def read(self, val, lab):
        return sum(val[n] << i for i, n in enumerate(self.outputs[lab]))

    def settle(self, **inp):
        """Nilai tunak seluruh net."""
        val = [0] * self.n
        self._drive(val, **inp)
        for k, o, a, b, _ in self.gates:
            val[o] = FUNC[k](val[a], val[b])
        return val

    def run(self, op, a, b):
        val = self.settle(A=a, B=b, OP=op)
        return self.read(val, "Y"), self.read(val, "F")

    def step(self, val, **inp):
        """Ganti input dan simulasikan dengan delay 1 satuan per gerbang.

        Mengembalikan (nilai_baru, waktu_stabil_output, jumlah_transisi_gerbang)."""
        old, val = val, list(val)
        self._drive(val, **inp)
        changed = [n for v in self.inputs.values() for n in v if val[n] != old[n]]
        outs = {n for v in self.outputs.values() for n in v}
        t = last = toggles = 0
        while changed:
            t += 1
            upd = []
            for i in {i for n in changed for i in self.fan[n]}:
                k, o, a, b, _ = self.gates[i]
                new = FUNC[k](val[a], val[b])
                if new != val[o]:
                    upd.append((o, new))
            for o, new in upd:
                val[o] = new
            toggles += len(upd)
            changed = [o for o, _ in upd]
            if any(o in outs for o in changed):
                last = t
        return val, last, toggles


def designs():
    defs = load()
    return {lab: Netlist(defs, top) for lab, top in CONFIG["designs"].items()}


def main(argv):
    usage = f"Pakai: python src/circ_sim.py <{'|'.join(OPCODES)}> <A 4 bit biner> <B 4 bit biner>"
    if len(argv) != 3 or argv[0].upper() not in OPCODES or \
            not all(re.fullmatch("[01]{4}", v) for v in argv[1:]):
        sys.exit(usage)
    op, a, b = OPCODES[argv[0].upper()], int(argv[1], 2), int(argv[2], 2)
    print(f"OP={op:03b} ({argv[0].upper()})  A={a:04b} ({a})  B={b:04b} ({b})")
    gy, gf = golden(op, a, b)
    print(f"  {'Acuan':<10} Y={gy:04b} ({gy})  F={gf}")
    for lab, nl in designs().items():
        y, f = nl.run(op, a, b)
        print(f"  {lab:<10} Y={y:04b} ({y})  F={f}  {'OK' if (y, f) == (gy, gf) else 'SALAH'}")


if __name__ == "__main__":
    main(sys.argv[1:])
