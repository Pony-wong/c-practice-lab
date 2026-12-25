"""死循环、疯狂输出、吃内存、乱开进程，都要能及时停下，不留下没关的程序。"""
import os
import time
import unittest
from unittest import mock

from lab import judge as judge_module
from lab.judge import judge
from tests.test_judge import HEAD, ONE, body


class Limits(unittest.TestCase):
    def stops(self, code, verdict, seconds=8):
        begin = time.monotonic()
        result = judge(code, ONE)
        self.assertEqual(result["verdict"], verdict, result)
        self.assertLess(time.monotonic() - begin, seconds)
        return result

    def test_endless_loop(self):
        self.stops(HEAD + "while (1);}", "timeout", 5)

    def test_sleeping_program(self):
        with mock.patch.object(judge_module, "WALL_SECONDS", 1.5):
            self.stops(HEAD + "sleep(60);}", "timeout", 4)

    def test_ignoring_signals_and_closing_output_does_not_help(self):
        with mock.patch.object(judge_module, "WALL_SECONDS", 1.5):
            self.stops("#include <signal.h>\n#include <unistd.h>\nint main(void) {"
                       "signal(SIGXCPU, SIG_IGN); signal(SIGTERM, SIG_IGN);"
                       "close(1); close(2); while (1); }", "timeout", 4)

    def test_endless_output(self):
        result = self.stops(HEAD + 'while (1) puts("aaaaaaaa");}', "output", 4)
        self.assertLess(len(result["fail"]["got"]), 3000)

    def test_endless_error_output(self):
        self.stops(HEAD + 'while (1) fputs("aaaaaaaa", stderr);}', "output", 4)

    def test_endless_file(self):
        self.stops(HEAD + 'FILE *f = fopen("x", "w"); while (1) fputs("aaaaaaaa", f);}',
                   "output", 4)

    def test_eating_memory(self):
        self.stops(HEAD + "while (1) { char *p = malloc(1 << 20); memset(p, 1, 1 << 20); }}",
                   "memory", 4)

    def test_cannot_start_other_processes(self):
        result = self.stops(HEAD + 'int n = fork() < 0; printf("%d\\n", n);}', "pass", 4)
        self.assertEqual(result["cases"], ["pass"])
        self.stops(HEAD + "while (1) fork();}", "timeout", 5)

    def test_nothing_left_running(self):
        result = self.stops(HEAD + 'printf("%d\\n", getpid()); fflush(stdout); while (1);}',
                            "timeout", 5)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(result["fail"]["got"]), 0)
        self.assertEqual(judge_module._running, set())

    def test_huge_source(self):
        self.assertEqual(judge("//" + "a" * 70000, ONE)["verdict"], "compile")

    def test_own_environment_is_hidden(self):
        with mock.patch.dict("os.environ", {"MY_SECRET": "1"}):
            result = body('printf(getenv("MY_SECRET") ? "seen" : "1");')
        self.assertEqual(result["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
