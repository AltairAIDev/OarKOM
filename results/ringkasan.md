# Ringkasan hasil eksperimen

Dibuat otomatis oleh `src/run_experiment.py` dari netlist `logisim/alu4.circ`. Jangan diedit manual.

## Biaya dan kedalaman

| desain | AND | OR | XOR | NOT | total gerbang | selisih thd baseline | ekuivalen NAND2 | kedalaman Y | kedalaman F | kedalaman maks | kedalaman maks (level NAND2) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Baseline | 56 | 31 | 18 | 14 | 119 | +0.0% | 291 | 10 | 10 | 10 | 21 |
| Usulan V1 | 44 | 24 | 17 | 7 | 92 | -22.7% | 235 | 14 | 15 | 15 | 32 |
| Usulan V2 | 38 | 24 | 13 | 7 | 82 | -31.1% | 207 | 11 | 12 | 12 | 27 |

## Workload (input dan kondisi awal sama untuk semua desain)

| workload | desain | benar | waktu stabil rata-rata | waktu stabil maks | transisi gerbang per operasi |
|---|---|---|---|---|---|
| W1 | Baseline | 256/256 | 6.56 | 10 | 52.9 |
| W1 | Usulan V1 | 256/256 | 8.05 | 15 | 65.0 |
| W1 | Usulan V2 | 256/256 | 7.39 | 12 | 48.0 |
| W2 | Baseline | 256/256 | 6.13 | 10 | 58.1 |
| W2 | Usulan V1 | 256/256 | 6.50 | 15 | 59.4 |
| W2 | Usulan V2 | 256/256 | 6.34 | 12 | 51.9 |
| W3 | Baseline | 256/256 | 5.08 | 10 | 56.3 |
| W3 | Usulan V1 | 256/256 | 6.13 | 15 | 69.0 |
| W3 | Usulan V2 | 256/256 | 5.84 | 12 | 59.3 |

Waktu stabil = jumlah satuan delay gerbang sejak input berubah sampai Y dan F tidak berubah lagi.
Satuannya level gerbang, bukan waktu fisik. Transisi gerbang adalah perkiraan relatif aktivitas
rangkaian, termasuk glitch.

## Jalur terpanjang (topologis)

- **Baseline**: A1 → XOR@SUB4/FS → NOT@SUB4/FS → AND@SUB4/FS → OR@SUB4/FS → AND@SUB4/FS → OR@SUB4/FS → XOR@SUB4/FS → AND@MUX6 → OR@MUX6 → OR@MUX6
- **Usulan V1**: OP2 → NOT@DEC_V1 → AND@DEC_V1 → AND@DEC_V1 → XOR@ADDSUB4 → XOR@ADDSUB4/FA → AND@ADDSUB4/FA → OR@ADDSUB4/FA → AND@ADDSUB4/FA → OR@ADDSUB4/FA → AND@ADDSUB4/FA → OR@ADDSUB4/FA → AND@ADDSUB4/FA → OR@ADDSUB4/FA → XOR@ALU_USULAN_V1 → AND@ALU_USULAN_V1
- **Usulan V2**: B0 → XOR@ADDSUB4_PG → XOR@ADDSUB4_PG/FA_PG → AND@ADDSUB4_PG/FA_PG → OR@ADDSUB4_PG/FA_PG → AND@ADDSUB4_PG/FA_PG → OR@ADDSUB4_PG/FA_PG → AND@ADDSUB4_PG/FA_PG → OR@ADDSUB4_PG/FA_PG → AND@ADDSUB4_PG/FA_PG → OR@ADDSUB4_PG/FA_PG → XOR@ALU_USULAN_V2 → AND@ALU_USULAN_V2
