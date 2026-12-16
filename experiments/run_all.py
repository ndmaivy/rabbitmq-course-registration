"""Chạy lần lượt cả 5 thực nghiệm."""

import subprocess
import sys

from experiments.runner import ROOT

for number in range(1, 6):
    if subprocess.run([sys.executable, "-m", f"experiments.q{number}"], cwd=ROOT).returncode:
        sys.exit(f"Thực nghiệm câu {number} THẤT BẠI")
print("\nCẢ 5 THỰC NGHIỆM ĐỀU ĐẠT")
