"""Uji fungsional: skenario di data/uji_fungsional.csv, lalu seluruh 2048 kombinasi input.

Nilai harapan pada CSV dihitung manual dari spesifikasi, terpisah dari model acuan.
Kode keluar 1 jika ada yang gagal.
"""
import csv
import sys

from circ_sim import OPCODES, ROOT, designs, golden


def main():
    ds, failed = designs(), 0
    with open(ROOT / "data" / "uji_fungsional.csv", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    rows = []
    print(f"{'ID':<4} {'OP':<5}{'A':<5} {'B':<5} {'harap':<7}" + "".join(f"{d:<12}" for d in ds) + "skenario")
    for c in cases:
        op, a, b = OPCODES[c["op"]], int(c["A"], 2), int(c["B"], 2)
        want = (int(c["Y"], 2), int(c["F"]))
        if golden(op, a, b) != want:
            sys.exit(f"{c['id']}: nilai harapan di CSV bertentangan dengan model acuan")
        line = f"{c['id']:<4} {c['op']:<5}{c['A']:<5} {c['B']:<5} {c['Y']}/{c['F']} "
        row = dict(c)
        for lab, nl in ds.items():
            y, flag = nl.run(op, a, b)
            ok = (y, flag) == want
            failed += not ok
            row[lab] = f"{y:04b}/{flag} {'LULUS' if ok else 'GAGAL'}"
            line += f"{y:04b}/{flag} {'ok' if ok else 'GAGAL':<4} "
        rows.append(row)
        print(line + c["skenario"])
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "uji_fungsional.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print("\nUji menyeluruh (8 opcode x 16 A x 16 B, opcode 110/111 harus menghasilkan 0):")
    full = []
    for lab, nl in ds.items():
        bad = [(op, a, b) for op in range(8) for a in range(16) for b in range(16)
               if nl.run(op, a, b) != golden(op, a, b)]
        failed += len(bad)
        full.append([lab, 2048, 2048 - len(bad), len(bad)])
        print(f"  {lab:<10} {2048 - len(bad)}/2048 benar" + (f", contoh gagal (OP,A,B)={bad[0]}" if bad else ""))
    with open(ROOT / "results" / "uji_menyeluruh.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["desain", "kombinasi", "benar", "salah"])
        w.writerows(full)
    print("\nHASIL:", "SEMUA LULUS" if not failed else f"{failed} KEGAGALAN")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
