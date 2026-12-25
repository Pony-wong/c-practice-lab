"""python3 -m tests：几组测试同时跑，比一组组跑快。"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 核数少的电脑就一组组跑，不然互相抢，和时间有关的测试会不准
TOGETHER = 8 if (os.cpu_count() or 1) >= 8 else 1


def run(name):
    return subprocess.run([sys.executable, "-m", "unittest", "tests." + name], cwd=HERE.parent,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


names = sorted(path.stem for path in HERE.glob("test_*.py"))
failed = False
with ThreadPoolExecutor(TOGETHER) as pool:
    for name, done in zip(names, pool.map(run, names)):
        failed |= done.returncode != 0
        ran = next((row for row in done.stdout.splitlines() if row.startswith("Ran ")), "没有跑起来")
        print(f"{'失败' if done.returncode else '通过'}  {name}  {ran}", flush=True)
        if done.returncode:
            print(done.stdout, flush=True)
sys.exit(failed)
