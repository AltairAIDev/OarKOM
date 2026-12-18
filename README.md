# ALU 4-bit: Aritmetika Terpisah vs Shared Adder-Subtractor

Project Akhir Organisasi dan Arsitektur Komputer, Informatika, Universitas Bengkulu.

Anggota: Muhammad Yusuf Alfarabi (G1A025059), Abdul Vaiz Vahry Iskandar (G1A025063),
Kevin Stevino Arnovan (G1A025121)

**Pertanyaan:** bagaimana mengurangi perangkat aritmetika ALU tanpa menghilangkan ADD dan SUB?

**Hasil singkat:** satu adder bersama memangkas gerbang dari 119 menjadi 82 (-31,1%), tetapi
kedalaman logika naik dari 10 menjadi 12 level.

## Spesifikasi

Input `A` 4 bit, `B` 4 bit, `OP` 3 bit. Output `Y` 4 bit dan `F` 1 bit.

| OP | Operasi | Y | F |
|---|---|---|---|
| 000 | ADD | A + B (4 bit) | carry-out |
| 001 | SUB | A - B (4 bit) | borrow (1 jika A < B) |
| 010 | AND | A AND B | 0 |
| 011 | OR | A OR B | 0 |
| 100 | XOR | A XOR B | 0 |
| 101 | NOT A | NOT A | 0 |
| 110, 111 | tidak dipakai | 0000 | 0 |

## Tiga desain

| Subrangkaian | Isi |
|---|---|
| `ALU_BASELINE` | Adder (HA + 3 FA) dan subtractor (HS + 3 FS) terpisah. Pemilih hasil 6 masukan. |
| `ALU_USULAN_V1` | Sesuai proposal: satu adder, `B XOR SUB`, dan `Ci0 = SUB`. `SUB` dari dekoder. |
| `ALU_USULAN_V2` | Revisi V1 berdasarkan hasil ukur (lihat di bawah). |

![Baseline](docs/ALU_BASELINE.png)
![Usulan V1](docs/ALU_USULAN_V1.png)
![Usulan V2](docs/ALU_USULAN_V2.png)

Gambar semua subrangkaian ada di `docs/`.

### Aliran data SUB pada desain usulan

1. `SUB = 1`, sehingga setiap bit B dibalik oleh XOR dan carry awal menjadi 1.
2. Adder menghitung `A + NOT B + 1`, yaitu `A - B` dalam komplemen dua.
3. `Co = 1` berarti tidak ada borrow, maka `F = Co XOR SUB`.
4. `S_ARITH` meloloskan hasil ke `Y` dan menjaga `F = 0` untuk operasi logika.

### Alasan revisi V1 menjadi V2

Pengukuran V1 menunjukkan gerbang berkurang tetapi kedalaman naik dari 10 ke 15. Jalur
terpanjangnya dimulai dari `OP2` lewat dekoder, karena adder harus menunggu `SUB` didekode. Revisinya:

1. **`SUB = OP0` langsung.** ADD (000) dan SUB (001) hanya berbeda di `OP0`. Pada opcode lain
   hasil adder tidak dipilih, jadi nilai `SUB` tidak berpengaruh. Adder tidak lagi menunggu dekoder.
2. **AND dan XOR diambil dari adder.** Full adder sudah menghitung `P = A XOR B'` dan `G = A AND B'`.
   Opcode AND (010) dan XOR (100) punya `OP0 = 0`, sehingga `B' = B`. Delapan gerbang logika dihapus.
   OR (011) tidak bisa ikut karena `OP0 = 1`, dan NOT A tetap memakai inverter sendiri.

## Hasil

| Desain | Gerbang | Ekuivalen NAND2 | Kedalaman maks |
|---|---|---|---|
| Baseline | 119 | 291 | 10 |
| Usulan V1 | 92 (-22,7%) | 235 | 15 |
| Usulan V2 | 82 (-31,1%) | 207 | 12 |

Transisi gerbang per operasi (perkiraan relatif aktivitas rangkaian):

| Workload | Baseline | V1 | V2 |
|---|---|---|---|
| W1 aritmetika | 52,9 | 65,0 | 48,0 |
| W2 logika | 58,1 | 59,4 | 51,9 |
| W3 campuran, nilai batas | 56,3 | 69,0 | 59,3 |

**Trade-off:** V2 paling hemat gerbang, tetapi baseline tetap paling dangkal. V2 juga tidak unggul di
semua kondisi: pada W3 aktivitasnya sedikit di atas baseline. V2 cocok jika yang dibatasi adalah jumlah
gerbang, baseline cocok jika yang dibatasi adalah panjang jalur.

Tabel lengkap: [results/ringkasan.md](results/ringkasan.md).

## Cara menjalankan

### Logisim Evolution

1. Unduh dari <https://github.com/logisim-evolution/logisim-evolution/releases>.
2. Buka `logisim/alu4.circ`. Rangkaian `DEMO` menampilkan ketiga ALU dengan input yang sama.
3. Pilih alat tangan (Poke), klik bit pada `A`, `B`, `OP`, lalu amati `Y` dan `F`.
4. Uji semua kombinasi: buka salah satu `ALU_*`, menu **Simulate > Test Vector**, muat
   `data/vektor_logisim.txt`. Alternatif lewat terminal:

```
java -jar logisim-evolution.jar --test-vector ALU_USULAN_V2 data/vektor_logisim.txt logisim/alu4.circ
```

### Python 3.8+ (tanpa pustaka tambahan)

```
python run_all.py                        # uji fungsional + eksperimen W1-W3
python src/circ_sim.py SUB 0101 0111     # coba satu operasi
```

Skrip membaca netlist langsung dari `alu4.circ`. Jika rangkaian diubah di Logisim lalu disimpan,
jalankan ulang `run_all.py` untuk mendapat angka baru.

| File | Fungsi |
|---|---|
| `config.json` | Opcode, bobot gerbang, kondisi awal, parameter workload |
| `data/uji_fungsional.csv` | 17 skenario, 12 di antaranya kasus batas |
| `data/workload_W1..W3.csv` | 256 vektor per workload |
| `src/circ_sim.py` | Pembaca dan simulator netlist `.circ` |
| `src/run_tests.py` | 17 skenario + seluruh 2048 kombinasi input |
| `src/run_experiment.py` | Metrik biaya, kedalaman, dan workload |
| `src/render.py` | Membuat gambar di `docs/` (butuh matplotlib) |
| `src/make_workloads.py` | Membuat ulang workload (seed 2025) |
| `src/build_circ.py` | Membuat ulang `alu4.circ`, **menimpa** perubahan manual |

## Asumsi dan batas model

- Gerbang n input dihitung sebagai n-1 gerbang 2 input. Komponen 4 bit dihitung 4 kali.
- Ekuivalen NAND2: NOT 1, AND 2, OR 3, XOR 4.
- Setiap gerbang berdelay 1 satuan; kabel, splitter, dan extender 0. Fan-out diabaikan.
- Waktu stabil dan kedalaman adalah level gerbang, **bukan waktu fisik**.
- Bit 0 baseline memakai half adder/subtractor agar baseline tidak sengaja dibuat boros.
- Kedalaman adalah jalur topologis terpanjang.
- Kondisi awal setiap workload sama: A = 0000, B = 0000, OP = 000.

## Penggunaan AI

Claude (Anthropic) dipakai untuk membantu membuat rangkaian, skrip Python, dan README ini. Rangkaian
diverifikasi dengan 17 skenario dan 2048 kombinasi input pada simulator Python.
