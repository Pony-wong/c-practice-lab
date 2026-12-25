"""判题核心：对错判断，以及崩溃时能不能说出原因和行号。"""
import unittest

from lab.judge import compare, judge, judge_reading

HEAD = ("#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n"
        "#include <unistd.h>\nint main(void) {\n")
ONE = [{"in": "", "out": "1\n"}]


def body(code, cases=ONE):
    return judge(HEAD + code + "\n}\n", cases)


class Verdicts(unittest.TestCase):
    def test_right_answer(self):
        result = body('printf("1\\n");')
        self.assertEqual((result["verdict"], result["cases"]), ("pass", ["pass"]))

    def test_tells_which_case_failed(self):
        cases = [{"in": "1\n", "out": "2\n"}, {"in": "5\n", "out": "10\n"}]
        result = body('int n; scanf("%d", &n); printf("%d\\n", n + 1);', cases)
        self.assertEqual(result["cases"], ["pass", "wrong"])
        self.assertEqual(result["fail"]["number"], 2)
        self.assertEqual((result["fail"]["expected"], result["fail"]["got"]), ("10\n", "6\n"))

    def test_only_spacing_differs(self):
        self.assertEqual(body('printf("1 2");', [{"out": "1\n2\n"}])["verdict"], "format")

    def test_extra_prompt_is_explained(self):
        self.assertIn("提示文字", body('printf("请输入：1");')["fail"]["message"])

    def test_missing_output_file(self):
        result = body("", [{"out": "", "out_files": {"a.txt": "1\n"}}])
        self.assertEqual(result["verdict"], "wrong")
        self.assertIn("a.txt", result["fail"]["message"])

    def test_cases_do_not_share_files(self):
        code = ('FILE *f = fopen("x.txt", "r"); printf(f ? "old" : "1");'
                'f = fopen("x.txt", "w"); fclose(f);')
        self.assertEqual(body(code, ONE * 2)["verdict"], "pass")

    def test_reading_question_does_not_leak_answer(self):
        result = judge_reading("7", "42\n")
        self.assertEqual(result["verdict"], "wrong")
        self.assertNotIn("42", str(result))
        self.assertEqual(judge_reading(" 1 2 \n\n", " 1 2\n")["verdict"], "pass")

    def test_compare_ignores_line_ends_only(self):
        self.assertEqual(compare("a\nb\n", "a \r\nb\n\n"), ("same", None))
        self.assertEqual(compare("a b\n", "a  b\n"), ("space", 1))
        self.assertEqual(compare("a\nb\n", "a\n"), ("different", 2))


class Crashes(unittest.TestCase):
    def crash(self, code, line, words):
        result = judge(HEAD + code + "\n}\n", ONE)  # code 从第 6 行开始
        self.assertEqual(result["verdict"], "crash", result)
        self.assertEqual(result["fail"]["line"], line)
        self.assertIn(words, result["fail"]["message"])

    def test_null_pointer(self):
        self.crash("int *p = NULL;\n*p = 3;", 7, "空指针")

    def test_array_out_of_range(self):
        self.crash("int a[3], i;\nfor (i = 0; i <= 3; i++)\n    a[i] = i;", 8, "越界")

    def test_malloc_out_of_range(self):
        self.crash("int *a = malloc(3 * sizeof(int));\na[3] = 1;", 7, "越界")

    def test_use_after_free(self):
        self.crash("int *a = malloc(4);\nfree(a);\n*a = 1;", 8, "free")

    def test_divide_by_zero(self):
        self.crash("int a = 0;\nprintf(\"%d\", 5 / a);", 7, "除以 0")

    def test_endless_recursion(self):
        result = judge("int f(int n) { return f(n + 1) + 1; }\nint main(void) { return f(0); }",
                       ONE)
        self.assertEqual(result["verdict"], "crash")
        self.assertIn("递归", result["fail"]["message"])


if __name__ == "__main__":
    unittest.main()
