"""判题：把代码编译成程序，喂测试数据，比较输出。

有两层保护。一层是各种限制（时间、内存、输出、进程数），不让写错的程序卡死电脑。
另一层是 macOS 自带的隔离（sandbox.sb），程序不能联网，也碰不到个人文件。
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
from contextlib import contextmanager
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

HERE = Path(__file__).resolve().parent

CLANG_FLAGS = [
    "-std=c11", "-Wall", "-g", "-O0",
    "-Wno-deprecated-declarations", "-fno-color-diagnostics", "-fno-caret-diagnostics",
    # 让数组越界、空指针、除以 0 这类错误当场停下并说明原因
    "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined",
    # 没给初值的变量先填上奇怪的数，免得里面碰巧是 0，错的代码也能蒙对
    "-ftrivial-auto-var-init=pattern",
    "-include", str(HERE / "guard.h"),
]

# 先设好限制，再换成学生的程序。用 && 连接：任何一条限制没设上，程序就不会运行。
LAUNCH = (
    f"ulimit -c 0 && ulimit -t {CPU_SECONDS} && ulimit -f {FILE_BLOCKS} "
    '&& ulimit -u 1 && exec "$0" "$@"'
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
        ["clang", *CLANG_FLAGS, "main.c", str(HERE / "guard.c"), "-o", "main", "-lm"],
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
    notes = explain.compiler_notes(err.decode("utf-8", "replace"), code)
    if process.returncode != 0:
        return None, notes
    return program, notes


# ---------- 隔离 ----------

SANDBOX_EXEC = "/usr/bin/sandbox-exec"
_runtime = None    # clang 的运行库在哪个文件夹，程序要读它
_sandbox = None    # 隔离能不能用：None 还没试过，True 能用，False 不能用


def sandboxed():
    return _sandbox is not False


def _command(program, folder):
    if not sandboxed():
        return [str(program)]
    return [SANDBOX_EXEC, "-D", f"PROGRAM={program}", "-D", f"FOLDER={folder}",
            "-D", f"RUNTIME={_runtime}", "-f", str(HERE / "sandbox.sb"), str(program)]


def _try_sandbox(root):
    """第一次判题前真的试一遍：开着隔离，一个最简单的程序能不能跑起来。"""
    global _runtime, _sandbox
    if _sandbox is not None:
        return
    trial = root / "trial"
    (trial / "run").mkdir(parents=True)
    _runtime = subprocess.run(["clang", "-print-runtime-dir"], capture_output=True,
                              text=True, timeout=30).stdout.strip()
    program, _ = _compile("int main(void) { return 42; }\n", trial)
    if program is None:
        return
    for way in (True, False):
        _sandbox = way
        if _run(program, trial / "run", "")["code"] == 42:
            return
    _sandbox = None  # 关掉隔离也跑不起来，说明不是隔离的问题，下次再试


# ---------- 运行 ----------

def _run(program, folder, stdin_text):
    """运行一次。返回 dict：status、stdout、stderr、code。

    status: ok / timeout / memory / output / crash
    """
    given = folder.parent / "stdin.txt"
    given.write_text(stdin_text, encoding="utf-8")
    with open(given, "rb") as stdin:
        process = subprocess.Popen(
            ["/bin/sh", "-c", LAUNCH, *_command(program, folder)],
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


def _line_at(program, address):
    """程序里的某个位置，对应 main.c 的第几行。"""
    try:
        looked = subprocess.run(
            ["/usr/bin/dwarfdump", f"--lookup={address}", f"{program}.dSYM"],
            capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"Line info: file 'main\.c', line (\d+)", looked.stdout)
    return int(found.group(1)) or None if found else None


def _crash_line(program, stderr):
    """从运行时报错里找出是 main.c 的第几行。"""
    found = re.search(r"main\.c:(\d+):\d+: runtime error", stderr)
    if found:
        return int(found.group(1))
    for path, address in re.findall(r"\((\S+?):\w+\+(0x[0-9a-f]+)\)", stderr):
        line = _line_at(program, address) if Path(path).name == "main" else None
        if line:
            return line
    return None


def _left_behind(program, stderr):
    """程序正常结束了，看看 guard.c 的报告：有没有没还的内存、没关的文件。"""
    found = re.findall(r"^\[lab\] blocks=(\d+) files=(\d+) place=(0x[0-9a-f]+)$", stderr, re.M)
    notes = []
    if found:
        blocks, files, place = found[-1]
        if int(blocks):
            notes.append({"line": _line_at(program, place), "level": "leak", "raw": "",
                          "text": f"这里借的内存没有还。一共有 {blocks} 块忘了 free。"})
        if int(files):
            notes.append({"line": None, "level": "file", "raw": "",
                          "text": "打开的文件没有关，用完要 fclose。不关的话，写进去的内容可能会丢。"})
    return notes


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

def _run_case(program, folder, case):
    """放好这组数据的文件，跑一次。没有正常结束的话，找出原因和行号。"""
    folder.mkdir()
    for name, content in case.get("files", {}).items():
        (folder / name).write_text(content, encoding="utf-8")
    result = _run(program, folder, case.get("in", ""))
    result.update(line=None, message="")
    if result["status"] != "ok":
        result["line"] = _crash_line(program, result["stderr"])
        result["message"] = explain.runtime_message(result["status"], result["stderr"],
                                                    result["code"])
    return result


def _check_case(program, folder, case):
    """跑一组数据。返回 (verdict, 详情, 运行结果)。"""
    result = _run_case(program, folder, case)
    detail = {
        "input": case.get("in", ""),
        "files": case.get("files", {}),
        "expected": case.get("out", ""),
        "got": _shorten(result["stdout"]),
        "where": "屏幕输出",
        "line": result["line"],
        "message": result["message"],
    }
    if result["status"] != "ok":
        return result["status"], detail, result

    checks = [("屏幕输出", case.get("out", ""), result["stdout"])]
    for name, expected in case.get("out_files", {}).items():
        target = folder / name
        if not target.is_file():
            detail.update(where=f"文件 {name}", expected=expected, got="",
                          message=f"程序结束后没有找到文件 {name}。检查 fopen 的文件名和打开方式。")
            return "wrong", detail, result
        checks.append((f"文件 {name}", expected,
                       target.read_bytes()[:OUTPUT_BYTES].decode("utf-8", "replace")))
    for where, expected, got in checks:
        same, row = compare(expected, got)
        if same != "same":
            detail.update(where=where, expected=expected, got=_shorten(got),
                          message=explain.difference_message(same, row, expected, got, where))
            return "format" if same == "space" else "wrong", detail, result
    return "pass", detail, result


def _function(code, name):
    """取出函数 name 的 { } 里面的内容。没有这个函数就返回空的。"""
    start = re.search(rf"\w[\s*]+{name}\s*\([^;{{]*\)\s*\{{", code)
    if not start:
        return ""
    depth, end = 1, start.end()
    while depth and end < len(code):
        depth += {"{": 1, "}": -1}.get(code[end], 0)
        end += 1
    return code[start.end():end]


def _broken_rule(code, rules, notes):
    """输出都对了，再看题目的特别要求做到没有，比如“不要用 strlen”。返回 (要求, 行号)。

    ban 是不能出现的写法，need 是必须出现的写法，in 是只看哪个函数，free 是内存要还干净。
    """
    plain = explain.only_code(code)
    for rule in rules:
        if rule.get("free"):
            leak = next((n for n in notes if n["level"] == "leak"), None)
            if leak:
                return rule["say"], leak["line"]
            continue
        place = _function(plain, rule["in"]) if "in" in rule else plain
        found = re.search(rule.get("ban") or rule["need"], place)
        if bool(found) == ("ban" in rule):
            return rule["say"], None
    return None


@contextmanager
def _built(code):
    """编译一份代码，给出 (临时文件夹, 程序或 None, 提示)，用完就清理。"""
    text = "代码太长了（超过 64 KB）。" if len(code.encode("utf-8")) > CODE_BYTES else ""
    notes = ([{"line": None, "level": "error", "raw": "", "text": text}] if text
             else explain.chinese_punctuation(code))
    if notes:
        yield None, None, notes
        return
    with _one_at_a_time, tempfile.TemporaryDirectory(prefix="c-lab-") as tmp:
        root = Path(tmp).resolve()
        _try_sandbox(root)
        yield (root, *_compile(code, root))


def judge(code, cases, rules=()):
    """判一份代码。返回可以直接变成 JSON 的 dict。"""
    with _built(code) as (root, program, notes):
        if program is None:
            return {"verdict": "compile", "notes": notes, "cases": [], "fail": None}
        verdict, fail, marks, left = "pass", None, [], []
        for number, case in enumerate(cases, 1):
            mark, detail, result = _check_case(program, root / f"case{number}", case)
            marks.append(mark)
            if mark != "pass" and fail is None:
                verdict, fail = mark, dict(detail, number=number)
            if mark == "pass" and not left:
                left = _left_behind(program, result["stderr"])
            if mark in ("timeout", "memory", "output"):
                break  # 后面的数据多半一样，不再浪费时间
        marks += ["skipped"] * (len(cases) - len(marks))
        if verdict == "pass":
            notes = notes + left
            broken = _broken_rule(code, rules, notes)
            if broken:
                verdict, fail = "rule", {"number": None, "message": broken[0], "line": broken[1]}
        return {"verdict": verdict, "notes": notes, "cases": marks, "fail": fail}


def try_run(code, stdin_text, files=None):
    """试运行：用自己写的输入跑一次，只给看结果，不判对错。"""
    with _built(code) as (root, program, notes):
        if program is None:
            return {"verdict": "compile", "notes": notes}
        result = _run_case(program, root / "case1", {"in": stdin_text, "files": files or {}})
        return {"verdict": result["status"], "notes": notes, "got": _shorten(result["stdout"]),
                "line": result["line"], "message": result["message"]}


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


def warm_up():
    """刚启动时先编译、运行一个空程序：第一次提交不用多等，也能知道隔离能不能用。"""
    judge("int main(void) { return 0; }\n", [{"out": ""}])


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
