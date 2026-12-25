"""判题核心：对错判断，以及崩溃时能不能说出原因和行号。"""
import unittest

from lab.judge import compare, judge, judge_reading, try_run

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

    def test_variable_without_a_value_cannot_pass_by_luck(self):
        result = body('int sum[2];\nsum[1] += 1;\nprintf("%d\\n", sum[1]);')
        self.assertEqual(result["verdict"], "wrong")
        self.assertIn("初值", result["fail"]["message"])

    def test_nearly_right_answers_are_explained(self):
        for got, want, words in (("Yes", "yes", "大小写"), ("3.5", "3.50", "位数")):
            result = body(f'puts("{got}");', [{"out": want + "\n"}])
            self.assertIn(words, result["fail"]["message"])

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


class Reminders(unittest.TestCase):
    """答案对了，但是忘了 free 或 fclose。"""

    def notes(self, code):
        result = body(code)
        self.assertEqual(result["verdict"], "pass", result)
        return [(n["line"], n["text"]) for n in result["notes"]]

    def test_memory_not_returned(self):
        line, text = self.notes('int *a = malloc(8);\na[0] = 1;\nprintf("%d\\n", a[0]);')[0]
        self.assertEqual(line, 6)
        self.assertIn("1 块忘了 free", text)

    def test_counts_every_block(self):
        text = self.notes('for (int i = 0; i < 5000; i++) {\nint *a = malloc(8);\na[0] = i;\n}\n'
                          'puts("1");')[0][1]
        self.assertIn("5000 块", text)

    def test_realloc_and_calloc_are_tracked(self):
        self.assertEqual(self.notes(
            "int *a = calloc(1, 4);\nfor (int i = 1; i < 9; i++) a = realloc(a, i * 4);\n"
            'free(a);\nputs("1");'), [])
        self.assertEqual(self.notes(
            'int *a = NULL;\na = realloc(a, 4);\na[0] = 1;\nprintf("%d\\n", a[0]);')[0][0], 7)

    def test_file_not_closed(self):
        opened = 'FILE *f = fopen("a.txt", "w");\nfputs("x", f);\nputs("1");\n'
        self.assertIn("fclose", self.notes(opened)[0][1])
        self.assertEqual(self.notes(opened + "fclose(f);"), [])

    def test_forgotten_header_is_still_an_error(self):
        result = judge("int main(void) {\n    int *a = malloc(4);\n    free(a);\n}\n", ONE)
        self.assertEqual(result["verdict"], "compile")
        self.assertIn("stdlib.h", result["notes"][0]["text"])


class Rules(unittest.TestCase):
    """题目的特别要求，比如“不要用 strlen”。"""

    CODE = ("#include <stdio.h>\n#include <string.h>\n"
            "int size(const char *s) {\n    %s\n}\n"
            'int main(void) { printf("%%d\\n", size("a") * (int)strlen("b")); }\n')
    BAN = [{"in": "size", "ban": r"\bstrlen\b", "say": "不能用 strlen"}]
    NEED = [{"in": "size", "need": r"\bwhile\b", "say": "要用 while"}]

    def verdict(self, inside, rules):
        result = judge(self.CODE % inside, ONE, rules)
        return result["verdict"], (result["fail"] or {}).get("message")

    def test_banned_word(self):
        self.assertEqual(self.verdict("return strlen(s);", self.BAN), ("rule", "不能用 strlen"))

    def test_only_that_function_and_only_real_code_counts(self):
        self.assertEqual(self.verdict("int n = 0; while (s[n]) n++; return n; // strlen",
                                      self.BAN)[0], "pass")

    def test_needed_word(self):
        self.assertEqual(self.verdict("return 1; // while", self.NEED), ("rule", "要用 while"))
        self.assertEqual(self.verdict("int n = 0; while (s[n]) n++; return n;", self.NEED)[0],
                         "pass")

    def test_wrong_answer_comes_first(self):
        self.assertEqual(self.verdict("return strlen(s) + 1;", self.BAN)[0], "wrong")

    def test_memory_must_be_returned(self):
        rule = [{"free": True, "say": "要还"}]
        code = HEAD + 'int *a = malloc(4);\nputs("1");\n%s}\n'
        result = judge(code % "", ONE, rule)
        self.assertEqual((result["verdict"], result["fail"]["line"]), ("rule", 6))
        self.assertEqual(judge(code % "free(a);", ONE, rule)["verdict"], "pass")


class TryRun(unittest.TestCase):
    """试运行：只给看结果，不判对错。"""

    def test_own_input(self):
        result = try_run(HEAD + 'int n; scanf("%d", &n); printf("%d\\n", n * 2);}', "21")
        self.assertEqual((result["verdict"], result["got"]), ("ok", "42\n"))

    def test_can_read_the_files_of_the_problem(self):
        result = try_run(HEAD + 'FILE *f = fopen("a.txt", "r"); putchar(fgetc(f)); fclose(f);}',
                         "", {"a.txt": "Z"})
        self.assertEqual(result["got"], "Z")

    def test_shows_what_was_printed_before_a_crash(self):
        result = try_run(HEAD + 'puts("到这里没问题");\nint *p = NULL;\n*p = 1;}', "")
        self.assertEqual((result["verdict"], result["got"], result["line"]),
                         ("crash", "到这里没问题\n", 8))

    def test_compile_error(self):
        self.assertEqual(try_run("int main(void) {", "")["verdict"], "compile")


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

    def test_pointer_without_a_value(self):
        self.crash("int *p;\n*p = 3;", 7, "指针还没有赋值")

    def test_new_node_without_next(self):
        self.crash("struct N { int x; struct N *next; } *p = malloc(sizeof *p);\np->x = 1;\n"
                   "while (p != NULL) {\n    p->x = 2;\n    p = p->next;\n}", 9, "next")

    def test_changing_fixed_text(self):
        self.crash('char *s = "abc";\ns[0] = 65;', 7, "char s[]")

    def test_divide_by_zero(self):
        self.crash("int a = 0;\nprintf(\"%d\", 5 / a);", 7, "除以 0")

    def test_endless_recursion(self):
        result = judge("int f(int n) { return f(n + 1) + 1; }\nint main(void) { return f(0); }",
                       ONE)
        self.assertEqual(result["verdict"], "crash")
        self.assertIn("递归", result["fail"]["message"])


if __name__ == "__main__":
    unittest.main()
