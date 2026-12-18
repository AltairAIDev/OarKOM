"""Menjalankan ulang uji dan eksperimen: python run_all.py

Tidak menimpa alu4.circ maupun data uji; keduanya dibaca apa adanya.
"""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
for script in ("run_tests.py", "run_experiment.py"):
    print(f"\n===== {script} =====", flush=True)
    code = subprocess.call([sys.executable, "-X", "utf8", str(SRC / script)])
    if code:
        sys.exit(code)
