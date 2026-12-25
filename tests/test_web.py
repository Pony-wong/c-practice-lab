"""网页脚本：用 macOS 自带的 JavaScript 引擎真的跑一遍上色的部分。"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from lab.explain import WIDE
from lab.problems import load

WEB = Path(__file__).resolve().parent.parent / "web"


def pieces(codes):
    script = (WEB / "paint.js").read_text(encoding="utf-8")
    script += f"\nJSON.stringify({json.dumps(codes)}.map(pieces))"
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as file:
        file.write(script)
        file.flush()
        done = subprocess.run(["osascript", "-l", "JavaScript", file.name],
                              capture_output=True, text=True, timeout=30)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


class Paint(unittest.TestCase):
    def test_never_changes_the_code(self):
        codes = [item[name] for item in load().values() for name in ("solution", "starter")]
        codes += ["", "\n", '"', "'", "/*", "//", '"\\', "/* 没写完", 'printf("abc);\nint a；', "a\tb\r\n"]
        for code, parts in zip(codes, pieces(codes)):
            self.assertEqual("".join(text for _, text in parts), code)

    def test_kinds(self):
        code = '#include <stdio.h>\nint a = 0x1F; // 注释；\nchar *s = "int；", c = \'\\\'\'; /* x */ a2；'
        found = [tuple(p) for p in pieces([code])[0] if p[0]]
        self.assertEqual(found, [
            ("hash", "#include"), ("text", "<stdio.h>"), ("word", "int"), ("number", "0x1F"),
            ("note", "// 注释；"), ("word", "char"), ("text", '"int；"'), ("text", "'\\''"),
            ("note", "/* x */"), ("wide", "；")])

    def test_marks_the_same_punctuation_as_the_judge(self):
        marks = sorted(WIDE)
        for mark, parts in zip(marks, pieces(marks)):
            self.assertEqual(parts, [["wide", mark]])


class Pages(unittest.TestCase):
    def test_everything_is_on_this_computer(self):
        """网页不能去别的网站拿东西，断网也要能用。"""
        for path in WEB.iterdir():
            links = set(re.findall(r"(?:https?:)?//[\w.-]+\.\w+", path.read_text(encoding="utf-8")))
            self.assertLessEqual(links, {"http://www.w3.org"}, path.name)


if __name__ == "__main__":
    unittest.main()
