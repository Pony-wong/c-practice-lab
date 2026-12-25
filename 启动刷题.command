#!/bin/bash
# 双击启动。也可以在终端里运行：python3 run.py
cd "$(dirname "$0")" || exit 1
if ! xcode-select -p >/dev/null 2>&1; then
    echo "还没有 C 编译器。请在弹出的窗口里点“安装”，装好以后再双击一次。"
    xcode-select --install
    exit 1
fi
python3 run.py
