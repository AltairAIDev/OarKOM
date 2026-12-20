"""Uji sensitivitas workload: membangkitkan ulang W1-W3 dengan beberapa seed lain
dan membandingkan Baseline, Usulan V1, dan Usulan V2.

Jalankan dari akar repo: python src/uji_seed.py
Tidak menimpa berkas apa pun. Seed repo (config.json) tidak diubah.
"""
import random
import statistics as st

from circ_sim import CONFIG, OPCODES, designs
from run_experiment import run_workload

ARITH, LOGIC = ("ADD", "SUB"), ("AND", "OR", "XOR", "NOTA")
SEEDS = range(1, 21)


def generator(name, rng, w):
    any4 = lambda: rng.randrange(16)

    def boundary():
        return rng.choice(w["boundary_values"]) if rng.random() < w["boundary_ratio"] else any4()

    def dominant(main_ops, other):
        return lambda: (rng.choice(main_ops if rng.random() < w["dominant_ratio"] else other), any4(), any4())

    return {"W1": dominant(ARITH, LOGIC), "W2": dominant(LOGIC, ARITH),
            "W3": lambda: (rng.choice(ARITH + LOGIC), boundary(), boundary())}[name]


def main():
    w, ds = CONFIG["workload"], designs()
    res = {}
    for wl in ("W1", "W2", "W3"):
        for s in SEEDS:
            gen = generator(wl, random.Random(s), w)
            vec = [(OPCODES[op], a, b) for op, a, b in (gen() for _ in range(w["vectors"]))]
            for lab, nl in ds.items():
                ok, times, tg = run_workload(nl, vec)
                assert ok == len(vec), f"{lab} salah pada {wl} seed {s}"
                res[wl, s, lab] = (tg / len(vec), sum(times) / len(vec))
    n = len(SEEDS)
    print(f"Uji sensitivitas: {n} seed ({min(SEEDS)}-{max(SEEDS)}), {w['vectors']} vektor per workload, semua keluaran benar\n")
    for wl in ("W1", "W2", "W3"):
        for k, nama in enumerate(("transisi gerbang per operasi", "waktu stabil rata-rata")):
            mean = {lab: st.mean(res[wl, s, lab][k] for s in SEEDS) for lab in ds}
            v2 = sum(res[wl, s, "Usulan V2"][k] < res[wl, s, "Baseline"][k] for s in SEEDS)
            v1 = sum(res[wl, s, "Usulan V1"][k] > res[wl, s, "Baseline"][k] for s in SEEDS)
            print(f"{wl} {nama}: " + ", ".join(f"{lab} {m:.2f}" for lab, m in mean.items())
                  + f" | V2 < Baseline di {v2}/{n} seed; V1 > Baseline di {v1}/{n} seed")


if __name__ == "__main__":
    main()
