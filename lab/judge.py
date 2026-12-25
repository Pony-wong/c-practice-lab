"""判题：把代码编译成程序，喂测试数据，比较输出。

这里有各种限制（时间、内存、输出、进程数），目的是不让写错的程序卡死电脑。
它不是安全沙箱：程序仍然能读写你有权限的文件，所以只能运行自己写的代码。
"""
import ctypes
import os
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import explain

CPU_SECONDS = 2                 # 最多占用 CPU 多久
WALL_SECONDS = 6                # 最多等多久（程序睡着不动也算）
COMPILE_SECONDS = 20
MEMORY_BYTES = 256 * 1024 * 1024
OUTPUT_BYTES = 64 * 1024
FILE_BLOCKS = 2048              # 写文件上限，单位 512 字节，也就是 1 MB
CODE_BYTES = 64 * 1024
SHOW_CHARS = 2000               # 网页上最多显示多少字

CLANG_FLAGS = [
    "-std=c11", "-Wall", "-g", "-O0",
    "-Wno-deprecated-declarations", "-fno-color-diagnostics", "-fno-caret-diagnostics",
    # 让数组越界、空指针、除以 0 这类错误当场停下并说明原因
    "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined",
]

# 先设好限制，再换成学生的程序。用 && 连接：任何一条限制没设上，程序就不会运行。
LAUNCH = (
    f"ulimit -c 0 && ulimit -t {CPU_SECONDS} && ulimit -f {FILE_BLOCKS} "
    '&& ulimit -u 1 && exec "$0"'
)

# 一次只判一份代码，避免同时跑很多程序
_one_at_a_time = threading.Lock()
_running = set()  # 正在跑的编译器和程序，退出工具时要一起结束


def stop_all():
    """退出工具时，结束还在跑的程序，并等它们把临时文件夹收拾好。"""
    for process in list(_running):
        _kill_group(process)
    if _one_at_a_time.acquire(timeout=3):
        _one_at_a_time.release()


# ---------- 量内存 ----------
# macOS 不理会 ulimit 的内存限制，所以自己隔一小会儿量一次，超了就结束程序。

class _Usage(ctypes.Structure):
    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [
        (f"n{i}", ctypes.c_uint64) for i in range(40)]


try:
    _measure = ctypes.CDLL(None).proc_pid_rusage
except (AttributeError, OSError):  # 不是 macOS
    _measure = None


def memory_of(pid):
    if _measure is None:
        return 0
    usage = _Usage()
    if _measure(pid, 2, ctypes.byref(usage)) != 0:
        return 0
    return usage.n7  # ri_phys_footprint，和“活动监视器”里的内存一致


# ---------- 编译 ----------

def _clean_env(folder):
    """不把自己电脑上的环境变量（可能有密钥）交给被运行的程序。"""
    return {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(folder),
        "TMPDIR": str(folder),
        "LANG": "en_US.UTF-8",
        "ASAN_OPTIONS": "symbolize=0:color=never:quarantine_size_mb=8:"
                        "allocator_may_return_null=1:detect_stack_use_after_return=0",
        "UBSAN_OPTIONS": "color=never",
    }


def _kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def _compile(code, folder):
    """返回 (程序路径或 None, 提示列表)。"""
    source = folder / "main.c"
    source.write_text(code, encoding="utf-8")
    program = folder / "main"
    env = _clean_env(folder)
    if os.environ.get("DEVELOPER_DIR"):
        env["DEVELOPER_DIR"] = os.environ["DEVELOPER_DIR"]
    process = subprocess.Popen(
        ["clang", *CLANG_FLAGS, "main.c", "-o", "main", "-lm"],
        cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE, start_new_session=True)
    _running.add(process)
    try:
        _, err = process.communicate(timeout=COMPILE_SECONDS)
    except subprocess.TimeoutExpired:
        _kill_group(process)
        process.communicate()
        return None, [{"line": None, "level": "error", "raw": "",
                       "text": "编译太久了，已经停下。检查一下 #include 和 #define 有没有写怪。"}]
    finally:
        _running.discard(process)
    notes = explain.compiler_notes(err.decode("utf-8", "replace"))
    if process.returncode != 0:
        return None, notes
    return program, notes


# ---------- 运行 ----------

def _run(program, folder, stdin_text):
    """运行一次。返回 dict：status、stdout、stderr、code。

    status: ok / timeout / memory / output / crash
    """
    given = folder.parent / "stdin.txt"
    given.write_text(stdin_text, encoding="utf-8")
    with open(given, "rb") as stdin:
        process = subprocess.Popen(
            ["/bin/sh", "-c", LAUNCH, str(program)],
            cwd=folder, env=_clean_env(folder), stdin=stdin,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    _running.add(process)
    texts = {"out": bytearray(), "err": bytearray()}
    status = None
    deadline = time.monotonic() + WALL_SECONDS
    try:
        with selectors.DefaultSelector() as pipes:
            pipes.register(process.stdout, selectors.EVENT_READ, "out")
            pipes.register(process.stderr, selectors.EVENT_READ, "err")
            while pipes.get_map() and status is None:
                for key, _ in pipes.select(timeout=0.01):
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        pipes.unregister(key.fileobj)
                        continue
                    texts[key.data] += chunk
                if len(texts["out"]) > OUTPUT_BYTES or len(texts["err"]) > 8 * OUTPUT_BYTES:
                    status = "output"
                elif memory_of(process.pid) > MEMORY_BYTES:
                    status = "memory"
                elif time.monotonic() > deadline:
                    status = "timeout"
        if status is None:
            # 输出都关了，程序也可能还没退出，继续等到时间用完
            try:
                process.wait(max(0.0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                status = "timeout"
    finally:
        _kill_group(process)
        process.wait()
        _running.discard(process)
        process.stdout.close()
        process.stderr.close()

    err = texts["err"].decode("utf-8", "replace")
    if status is None:
        code = process.returncode
        if code == -signal.SIGXCPU or (code == -signal.SIGKILL):
            status = "timeout"
        elif code == -signal.SIGXFSZ:
            status = "output"
        elif code < 0:
            status = "crash"
        else:
            status = "ok"
    return {
        "status": status,
        "code": process.returncode,
        "stdout": bytes(texts["out"][:OUTPUT_BYTES]).decode("utf-8", "replace"),
        "stderr": err,
    }


def _crash_line(program, stderr):
    """从运行时报错里找出是 main.c 的第几行。"""
    found = re.search(r"main\.c:(\d+):\d+: runtime error", stderr)
    if found:
        return int(found.group(1))
    for path, address in re.findall(r"\((\S+?):\w+\+(0x[0-9a-f]+)\)", stderr):
        if Path(path).name != "main":
            continue
        try:
            looked = subprocess.run(
                ["/usr/bin/dwarfdump", f"--lookup={address}", str(program) + ".dSYM"],
                capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return None
        found = re.search(r"Line info: file 'main\.c', line (\d+)", looked.stdout)
        if found and int(found.group(1)) > 0:
            return int(found.group(1))
    return None


# ---------- 比较 ----------

def tidy(text):
    """行尾的空格和最后的空行不算错。"""
    rows = [row.rstrip() for row in text.replace("\r\n", "\n").split("\n")]
    while rows and not rows[-1]:
        rows.pop()
    return rows


def compare(expected, got):
    """返回 (结果, 第一处不同的行号)。结果: same / space / different"""
    want, have = tidy(expected), tidy(got)
    if want == have:
        return "same", None
    line = next((i for i, (a, b) in enumerate(zip(want, have), 1) if a != b),
                min(len(want), len(have)) + 1)
    if "".join(expected.split()) == "".join(got.split()):
        return "space", line
    return "different", line


def _shorten(text):
    return text if len(text) <= SHOW_CHARS else text[:SHOW_CHARS] + "\n……（太长，后面省略）"


# ---------- 判一道题 ----------

def _check_case(program, folder, case):
    """跑一组数据。返回 (verdict, 详情)。"""
    folder.mkdir()
    for name, content in case.get("files", {}).items():
        (folder / name).write_text(content, encoding="utf-8")
    result = _run(program, folder, case.get("in", ""))
    detail = {
        "input": case.get("in", ""),
        "files": case.get("files", {}),
        "expected": case.get("out", ""),
        "got": _shorten(result["stdout"]),
        "where": "屏幕输出",
        "line": None,
    }
    if result["status"] != "ok":
        detail["line"] = _crash_line(program, result["stderr"])
        detail["message"] = explain.runtime_message(result["status"], result["stderr"],
                                                    result["code"])
        return result["status"], detail

    checks = [("屏幕输出", case.get("out", ""), result["stdout"])]
    for name, expected in case.get("out_files", {}).items():
        target = folder / name
        if not target.is_file():
            detail.update(where=f"文件 {name}", expected=expected, got="",
                          message=f"程序结束后没有找到文件 {name}。检查 fopen 的文件名和打开方式。")
            return "wrong", detail
        checks.append((f"文件 {name}", expected,
                       target.read_bytes()[:OUTPUT_BYTES].decode("utf-8", "replace")))
    for where, expected, got in checks:
        same, row = compare(expected, got)
        if same != "same":
            detail.update(where=where, expected=expected, got=_shorten(got),
                          message=explain.difference_message(same, row, expected, got, where))
            return "format" if same == "space" else "wrong", detail
    return "pass", detail


def judge(code, cases):
    """判一份代码。返回可以直接变成 JSON 的 dict。"""
    if len(code.encode("utf-8")) > CODE_BYTES:
        return {"verdict": "compile", "notes": [
            {"line": None, "level": "error", "raw": "", "text": "代码太长了（超过 64 KB）。"}],
            "cases": [], "fail": None}
    wide = explain.chinese_punctuation(code)
    if wide:
        return {"verdict": "compile", "notes": wide, "cases": [], "fail": None}

    with _one_at_a_time, tempfile.TemporaryDirectory(prefix="c-lab-") as tmp:
        root = Path(tmp).resolve()
        program, notes = _compile(code, root)
        if program is None:
            return {"verdict": "compile", "notes": notes, "cases": [], "fail": None}
        verdict, fail, marks = "pass", None, []
        for number, case in enumerate(cases, 1):
            result, detail = _check_case(program, root / f"case{number}", case)
            marks.append(result)
            if result != "pass" and fail is None:
                verdict, fail = result, dict(detail, number=number)
            if result in ("timeout", "memory", "output"):
                break  # 后面的数据多半一样，不再浪费时间
        marks += ["skipped"] * (len(cases) - len(marks))
        return {"verdict": verdict, "notes": notes, "cases": marks, "fail": fail}


def judge_reading(answer, expected):
    """读程序写结果：直接比较文字。"""
    same, row = compare(expected, answer)
    if same == "same":
        return {"verdict": "pass", "notes": [], "cases": ["pass"], "fail": None}
    message = ("数字和字母都对，只是空格或换行的位置不一样。" if same == "space"
               else f"第 {row} 行和真正的输出不一样，再一步一步推一遍。")
    # 不把正确输出发回去，想看就点“看答案”
    return {"verdict": "format" if same == "space" else "wrong", "notes": [],
            "cases": ["wrong"], "fail": {"number": 1, "message": message, "line": None}}


def compiler_ready():
    """clang 能不能用。macOS 没装命令行工具时，clang 只是个会弹窗的空壳。"""
    if sys.platform == "darwin":
        found = subprocess.run(["/usr/bin/xcode-select", "-p"], capture_output=True)
        if found.returncode != 0:
            return False
    try:
        return subprocess.run(["clang", "--version"], capture_output=True,
                              timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
