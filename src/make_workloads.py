"""Membuat data/workload_W1..W3.csv dan data/vektor_logisim.txt dari config.json (seed tetap)."""
import csv
import random

from circ_sim import CONFIG, OPCODES, ROOT, golden

ARITH, LOGIC = ("ADD", "SUB"), ("AND", "OR", "XOR", "NOTA")


def main():
    w = CONFIG["workload"]
    rng = random.Random(w["seed"])
    any4 = lambda: rng.randrange(16)

    def boundary():
        return rng.choice(w["boundary_values"]) if rng.random() < w["boundary_ratio"] else any4()

    def dominant(main_ops, other):
        return lambda: (rng.choice(main_ops if rng.random() < w["dominant_ratio"] else other), any4(), any4())

    gens = {"W1": dominant(ARITH, LOGIC), "W2": dominant(LOGIC, ARITH),
            "W3": lambda: (rng.choice(ARITH + LOGIC), boundary(), boundary())}
    for name, gen in gens.items():
        with open(ROOT / "data" / f"workload_{name}.csv", "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f)
            out.writerow(["op", "A", "B"])
            for _ in range(w["vectors"]):
                op, a, b = gen()
                out.writerow([op, f"{a:04b}", f"{b:04b}"])

    # semua kombinasi input, untuk menu Simulate > Test Vector di Logisim Evolution
    with open(ROOT / "data" / "vektor_logisim.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write("A[4] B[4] OP[3] Y[4] F\n")
        for op in range(8):
            for a in range(16):
                for b in range(16):
                    y, flag = golden(op, a, b)
                    f.write(f"{a:04b} {b:04b} {op:03b} {y:04b} {flag}\n")
    print("Workload W1-W3 dan vektor Logisim ditulis ke data/")


if __name__ == "__main__":
    main()
