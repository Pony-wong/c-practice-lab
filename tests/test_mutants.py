"""把参考答案自动改坏成很多份，看解释说不说得清。

每份只改一处，改法都是新手常犯的：漏分号、漏括号、拼错名字……
这样就知道哪里写错了，可以拿来检查：有没有中文解释，指的行号准不准。
"""
import os
import re
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor

from lab.explain import UNKNOWN, chinese_punctuation, compiler_notes
from lab.judge import CLANG_FLAGS
from lab.problems import load

# (怎么写错的, 找什么, 换成什么)
TYPOS = [
    ("漏分号", r";", ""), ("漏逗号", r",", ""), ("漏双引号", r'"', ""), ("漏取地址", r"&(?=[a-z])", ""),
    ("漏左圆括号", r"\(", ""), ("漏右圆括号", r"\)", ""),
    ("漏左方括号", r"\[", ""), ("漏右方括号", r"\]", ""),
    ("漏左花括号", r"\{", ""), ("漏右花括号", r"\}", ""), ("多右花括号", r"\}\n", "}}\n"),
    ("漏星号", r"\*(?=[a-z])", ""), ("漏 int", r"\bint (?=\w)", ""),
    ("漏 struct", r"\bstruct (?=\w+ [*\w])", ""), ("漏 return", r"return [^;0]*;", ";"),
    ("分号写成逗号", r";", ","), ("分号写成冒号", r";", ":"), ("分号写成中文", r";", "；"),
    ("多分号", r"\) \{", "); {"), ("== 写成 =", r"==", "="),
    ("= 写成 ==", r"(?<![=!<>])=(?!=)", "=="), ("-> 写成 .", r"->", "."),
    ("include 拼错", r"#include", "#inlcude"), ("头文件拼错", r"stdio\.h", "stdoi.h"),
    ("printf 拼错", r"\bprintf\b", "prinft"), ("return 拼错", r"\breturn\b", "retrun"),
    ("while 拼错", r"\bwhile\b", "whlie"), ("return 大写", r"\breturn\b", "Return"),
    ("int 大写", r"\bint\b", "Int"), ("NULL 小写", r"\bNULL\b", "null"),
    ("else if 连写", r"else if", "elseif"), ("%d 写成 %s", r"%d", "%s"),
    ("双引号写成单引号", r'"([^"\n]+)"', r"'\1'"), ("单引号写成双引号", r"'(\\?.)'", r'"\1"'),
    ("重复定义", r"(\bint \w+;)", r"\1 \1"), ("void 函数 return", r"^int (?!main)", "void "),
]
FLAGS = [f for f in CLANG_FLAGS if not f.startswith(("-fsanitize", "-fno-sanitize"))]


def broken():
    """每道题、每种写错，各改坏开头和末尾两处。给出 (怎么写错的, 第几行, 代码)。"""
    for item in load().values():
        code = item["solution"]
        for name, pattern, new in TYPOS:
            places = list(re.finditer(pattern, code, re.M))
            for place in {p.start(): p for p in places[:1] + places[-1:]}.values():
                line = code.count("\n", 0, place.start()) + 1
                yield name, line, code[:place.start()] + place.expand(new) + code[place.end():]


def first_note(job):
    code = job[2]
    notes = chinese_punctuation(code)
    if not notes:
        run = subprocess.run(["clang", *FLAGS, "-fsyntax-only", "-x", "c", "-"], input=code,
                             capture_output=True, text=True)
        notes = compiler_notes(run.stderr.replace("<stdin>:", "main.c:"), code)
    return job, notes[0] if notes else None  # 有的改法碰巧还是对的，没有提示


class Mutants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
            cls.noted = [r for r in pool.map(first_note, broken()) if r[1]]

    def test_enough_samples(self):
        self.assertGreater(len(self.noted), 1500)

    def test_almost_all_are_explained_in_chinese(self):
        missing = [(job[0], note["raw"]) for job, note in self.noted if note["text"] == UNKNOWN]
        self.assertLess(len(missing) / len(self.noted), 0.01, missing[:5])

    def test_line_is_close_to_the_real_one(self):
        far = [(job[0], job[1], note["line"], note["text"]) for job, note in self.noted
               if abs(note["line"] - job[1]) > 2]
        self.assertLess(len(far) / len(self.noted), 0.05, far[:5])

    def test_words_match_the_typo(self):
        """光有中文还不够，说的要是真正的原因。"""
        words = {"漏左圆括号": "圆括号|(", "漏右圆括号": "圆括号", "漏双引号": "双引号",
                 "漏左花括号": "花括号", "漏右花括号": "花括号", "多右花括号": "花括号",
                 "漏分号": "分号", "printf 拼错": "printf", "return 拼错": "return",
                 "while 拼错": "while", "int 大写": "int", "NULL 小写": "NULL"}
        for name, expected in words.items():
            texts = [note["text"] for job, note in self.noted if job[0] == name]
            good = [t for t in texts if any(w in t for w in expected.split("|"))]
            with self.subTest(name):
                self.assertGreater(len(good) / len(texts), 0.85,
                                   [t for t in texts if t not in good][:5])


if __name__ == "__main__":
    unittest.main()
