"""Mengukur biaya dan kedalaman tiap desain, lalu menjalankan W1-W3 dengan kondisi awal sama.

Keluaran: results/metrik_desain.csv, results/metrik_workload.csv, results/ringkasan.md
"""
import csv

from circ_sim import CONFIG, OPCODES, ROOT, designs, golden

RES = ROOT / "results"


def save(name, rows):
    with open(RES / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def table(rows):
    k = list(rows[0])
    out = ["| " + " | ".join(k) + " |", "|" + "---|" * len(k)]
    return "\n".join(out + ["| " + " | ".join(str(r[c]) for c in k) + " |" for r in rows])


def static_metrics(ds):
    base, rows = None, []
    for lab, nl in ds.items():
        c, d = nl.counts(), nl.depth()
        n = len(nl.gates)
        base = base or n
        rows.append({"desain": lab, "AND": c["AND"], "OR": c["OR"], "XOR": c["XOR"], "NOT": c["NOT"],
                     "total gerbang": n, "selisih thd baseline": f"{(n - base) / base:+.1%}",
                     "ekuivalen NAND2": nl.cost(), "kedalaman Y": d["Y"], "kedalaman F": d["F"],
                     "kedalaman maks": max(d.values()),
                     "kedalaman maks (level NAND2)": max(nl.depth(CONFIG["nand2_depth"]).values())})
    return rows


def run_workload(nl, vectors):
    s0 = CONFIG["initial_state"]
    val = nl.settle(**s0)
    ok, times, toggles = 0, [], 0
    for op, a, b in vectors:
        val, t, tg = nl.step(val, A=a, B=b, OP=op)
        ok += (nl.read(val, "Y"), nl.read(val, "F")) == golden(op, a, b)
        times.append(t)
        toggles += tg
    return ok, times, toggles


def main():
    RES.mkdir(exist_ok=True)
    ds = designs()
    stat = static_metrics(ds)
    work = []
    for wl in ("W1", "W2", "W3"):
        with open(ROOT / "data" / f"workload_{wl}.csv", encoding="utf-8") as f:
            vec = [(OPCODES[r["op"]], int(r["A"], 2), int(r["B"], 2)) for r in csv.DictReader(f)]
        for lab, nl in ds.items():
            ok, times, tg = run_workload(nl, vec)
            work.append({"workload": wl, "desain": lab, "benar": f"{ok}/{len(vec)}",
                         "waktu stabil rata-rata": f"{sum(times) / len(vec):.2f}",
                         "waktu stabil maks": max(times),
                         "transisi gerbang per operasi": f"{tg / len(vec):.1f}"})
    save("metrik_desain.csv", stat)
    save("metrik_workload.csv", work)
    paths = "\n".join(f"- **{lab}**: {' → '.join(nl.critical_path())}" for lab, nl in ds.items())
    md = f"""# Ringkasan hasil eksperimen

Dibuat otomatis oleh `src/run_experiment.py` dari netlist `{CONFIG['circ_file']}`. Jangan diedit manual.

## Biaya dan kedalaman

{table(stat)}

## Workload (input dan kondisi awal sama untuk semua desain)

{table(work)}

Waktu stabil = jumlah satuan delay gerbang sejak input berubah sampai Y dan F tidak berubah lagi.
Satuannya level gerbang, bukan waktu fisik. Transisi gerbang adalah perkiraan relatif aktivitas
rangkaian, termasuk glitch.

## Jalur terpanjang (topologis)

{paths}
"""
    (RES / "ringkasan.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
