"""python3 -m tests：几组测试同时跑，比一组组跑快。"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

groups = {path.stem: subprocess.Popen(
    [sys.executable, "-m", "unittest", f"tests.{path.stem}"], cwd=HERE.parent,
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for path in sorted(HERE.glob("test_*.py"))}
failed = False
for name, process in groups.items():
    text = process.communicate()[0]
    failed |= process.returncode != 0
    ran = next((row for row in text.splitlines() if row.startswith("Ran ")), "没有跑起来")
    print(f"{'通过' if process.returncode == 0 else '失败'}  {name}  {ran}")
    if process.returncode != 0:
        print(text)
sys.exit(failed)
