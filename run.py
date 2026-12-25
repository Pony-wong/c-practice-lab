#!/usr/bin/env python3
"""启动 C 语言刷题工具：python3 run.py"""
import argparse
import json
import os
import signal
import sys
import threading
import urllib.request
import webbrowser
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("需要 Python 3.9 或更新的版本。")

from lab import judge, problems, server, store  # noqa: E402

HERE = Path(__file__).resolve().parent
PORT = 8790


def already_running(port):
    try:
        no_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with no_proxy.open(f"http://127.0.0.1:{port}/api/ping", timeout=2) as reply:
            return json.load(reply).get("app") == "c-practice-lab"
    except (OSError, ValueError, AttributeError):
        return False


def stop(*_):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description="C 语言复习刷题工具")
    parser.add_argument("--port", type=int, default=PORT, help=f"端口，默认 {PORT}")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开网页")
    parser.add_argument("--data", type=Path, default=HERE / "data", help="做题记录放在哪")
    options = parser.parse_args()

    if not judge.compiler_ready():
        print("还没有 C 编译器 clang。请先运行下面这句，装好以后再启动：")
        print("    xcode-select --install")
        return 1

    if already_running(options.port):
        print("工具已经在运行了，直接打开网页。")
        if not options.no_browser:
            webbrowser.open(f"http://127.0.0.1:{options.port}")
        return 0

    records = store.Store(options.data / "progress.db", problems.load())
    web = None
    for port in range(options.port, options.port + 10):
        try:
            web = server.make_server(records, port)
            break
        except OSError:
            print(f"端口 {port} 被别的程序占用了，换下一个。")
    if web is None:
        print("找不到能用的端口，用 --port 换一个试试。")
        return 1

    address = f"http://127.0.0.1:{web.server_address[1]}"
    print(f"刷题网页：{address}")
    print("关掉这个窗口，或者按 Control + C，就会停止。", flush=True)
    for name in ("SIGTERM", "SIGHUP"):
        signal.signal(getattr(signal, name), stop)
    threading.Thread(target=judge.warm_up, daemon=True).start()
    if not options.no_browser:
        threading.Timer(0.3, webbrowser.open, [address]).start()
    try:
        web.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        web.server_close()
        judge.stop_all()
        records.close()
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)  # 不等还开着的网页连接
