"""大白话解释：拿真正的 clang 报错来试，不是拿想象中的报错。"""
import unittest

from lab.judge import judge

# (代码, 哪一行, 解释里应该有的话)
ERRORS = [
    ('#include <stdio.h>\nint main(void) {\n    int a = 1\n    printf("%d", a);\n}', 3, "少了分号"),
    ('#include <stdio.h>\nint main(void) {\n    printf("1")\n}', 3, "少了分号"),
    ('#include <stdio.h>\nint main(void) {\n    printf("1"；\n}', 3, "中文标点"),
    ('#include <stdio.h>\nint main(void) {\n    printf(“1”);\n}', 3, "中文标点"),
    ('#include <stdio.h>\nint main(void) {\n    print("1");\n}', 3, "是不是想写 printf"),
    ('int main(void) {\n    printf("1");\n}', 2, "#include <stdio.h>"),
    ('int main(void) {\n    a = 1;\n}', 2, "不认识 a"),
    ('int main(void) {\n    if (1) {\n        return 0;\n}', 4, "花括号"),
    ('int main(void) {\n    return (1 + 2;\n}', 2, ")"),
    ('struct A { int x; }\nint main(void) {\n    return 0;\n}', 1, "分号"),
    ('struct A { int x; };(\nint main(void) {\n    return 0;\n}', 2, ""),
    ('struct A { int x; };\nint main(void) {\n    struct A a;\n    a.y = 1;\n}', 4, "没有 y"),
    ('struct A { int x; };\nint main(void) {\n    struct A a, *p = &a;\n    p.x = 1;\n}', 4, "->"),
    ('struct A { int x; };\nint main(void) {\n    A a;\n}', 3, "struct"),
    ('void main(void) {\n}', 1, "int main"),
    ('int main(void) {\n    int a;\n    int a;\n}', 3, "两次"),
    ('int main(void) {\n    char s[9];\n    s = "abc";\n}', 3, "strcpy"),
    ('int main(void) {\n    int a = 5;\n    int *p = a;\n    return *p;\n}', 3, "&"),
    ('int f(int a) { return a; }\nint main(void) {\n    return f();\n}', 3, "少了"),
    ('int main(void) {\n    int 2a = 1;\n}', 2, ""),
    ('#include <stdoi.h>\nint main(void) {\n}', 1, "找不到头文件"),
    ('int main(void) {\n    break;\n}', 2, "break"),
    ('int main(void) {\n    for (int i = 0, i < 3, i++) {}\n}', 2, ""),
    ('#include <stdio.h>\nint main(void) {\n    printf("abc);\n}', 3, "双引号"),
    ("int main(void) {\n    char c = 'a;\n}", 2, "单引号"),
    ('#include <stdio.h>\nint man(void) {\n    return 0;\n}', None, "main"),
    ('int f(void);\nint main(void) {\n    return f();\n}', None, "函数 f 只有声明"),
    # 编译器说的不是真正的原因，要对着代码再看一眼
    ('#include <stdio.h>\nint main(void) {\n    printf"1");\n}', 3, "圆括号没配对"),
    ('#include <stdio.h>\nint main(void) {\n    printf(1");\n}', 3, "双引号"),
    ('#include <stdio.h>\nint main(void) {\n    int a = 1;\n    printf("%d" a);\n}', 4, "少了一个逗号"),
    ('#include <stdio.h>\nint main(void) {\n    int a;\n    scanf("%d" &a);\n}', 4, "少了一个逗号"),
    ('int main(void); {\n    return 0;\n}', 1, "多了一个分号"),
    ('int main(void) {\n    int a = 1;\n    if (a);\n    {\n        a = 2;\n    }\n    else {\n        a = 3;\n'
     '    }\n}', 7, "else"),
    ('int main(void) {\n    int a = 1;\n    if (a) {\n        a = 2;\n    return a;\n}', 5, "花括号没配对"),
    ('int main(void) {\n    int count = 1;\n    cuont = 2;\n}', 3, "是不是想写 count"),
    ('int main(void) {\n    int a = 1;\n    Return a;\n}', 3, "分大小写"),
    ('int main(void) {\n    int a = 5;\n    if (1 <= a <= 3) return 1;\n}', 3, "拆成两个比较"),
    ('struct N { int x; struct N next; };\nint main(void) {}', 1, "放指针"),
    ('int main(void) {\n    char c = "a";\n}', 2, "单引号"),
    ('int main(void) {\n    int a = 1, b = 2(a + 1);\n}', 2, "乘法"),
    ('int main(void) {\n    int a = 1；\n    int ｂ = 2;\n}', 2, "中文标点"),
    ('int main(void) {\n    int a = 1;\n    return a ≥ 1;\n}', 3, ">="),
]

# 能编译，但应该提醒
WARNINGS = [
    ('#include <stdio.h>\nint main(void) {\n    int a = 0;\n    scanf("%d", a);\n}', 4, "少了 &"),
    ('#include <stdio.h>\nint main(void) {\n    int a = 0;\n    if (a = 1) puts("x");\n}', 4, "=="),
    ('#include <stdio.h>\nint main(void) {\n    int a = 1;\n    printf("%f", a);\n}', 4, "对不上"),
    ('#include <stdio.h>\nint main(void) {\n    int a = 1;\n    if (a);\n    {\n        puts("x");\n'
     '    }\n}', 4, "分号"),
    ('#include <stdio.h>\nint main(void) {\n    int a;\n    printf("%d", a);\n}', 4, "初值"),
    ('int f(int a) {\n    if (a) return 1;\n}\nint main(void) { return f(1) - 1; }', 3, "return"),
    ('int main(void) {\n    int a[3] = {0};\n    return a[3];\n}', 3, "n-1"),
    ('#include <stdio.h>\nint main(void) {\n    char s[4] = "a";\n    if (s == "a") puts("x");\n}',
     4, "strcmp"),
    ('#include <stdio.h>\nint main(void) {\n    char s[4];\n    scanf("%s", &s);\n}', 4, "不用再写 &"),
    ('#include <stdio.h>\nint main(void) {\n    double d;\n    scanf("%f", &d);\n}', 4, "%lf"),
    ('#include <stdio.h>\nint main(void) {\n    int a = 1;\n    printf("%d", &a);\n}', 4, "多写了 &"),
    ('int main(void) {\n    int a = 3;\n    return a == 1 || 2;\n}', 3, "写完整"),
    ('#include <string.h>\nint main(void) {\n    char s[3];\n    strcpy(s, "hello");\n}', 4, "3 格"),
]


class Explain(unittest.TestCase):
    def check(self, samples, verdict_is_compile):
        for code, line, words in samples:
            with self.subTest(code):
                result = judge(code, [{"out": "?\n"}])
                self.assertEqual(result["verdict"] == "compile", verdict_is_compile, result)
                first = result["notes"][0]
                self.assertEqual(first["line"], line, result["notes"])
                self.assertIn(words, first["text"], result["notes"])
                self.assertNotIn("还没有中文解释", first["text"], first["raw"])

    def test_errors(self):
        self.check(ERRORS, True)

    def test_warnings(self):
        self.check(WARNINGS, False)

    def test_chinese_inside_text_is_fine(self):
        code = ('#include <stdio.h>\n// 注释里可以有，；（）\n/* 这里“也”可以 */\n'
                'int main(void) {\n    printf("你好，世界！\\"（）\\n");\n}\n')
        self.assertEqual(judge(code, [{"out": '你好，世界！"（）\n'}])["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
