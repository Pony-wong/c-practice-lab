"""死循环、疯狂输出、吃内存、乱开进程，都要能及时停下，不留下没关的程序。

还有隔离：程序不能联网，不能碰个人文件。
"""
import os
import socket
import tempfile
import time
import unittest
from unittest import mock

from lab import judge as judge_module
from lab.judge import judge
from tests.test_judge import HEAD, ONE, body


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        judge_module.warm_up()  # 第一次要试隔离能不能用，不算进下面的时间

    def stops(self, code, verdict):
        """要停得下来，而且说得对原因。时间里包括编译，电脑忙的时候会慢，所以留得宽一些。"""
        begin = time.monotonic()
        result = judge(code, ONE)
        self.assertEqual(result["verdict"], verdict, result)
        self.assertLess(time.monotonic() - begin, 12)
        return result

    def test_endless_loop(self):
        self.stops(HEAD + "while (1);}", "timeout")

    def test_sleeping_program(self):
        with mock.patch.object(judge_module, "WALL_SECONDS", 1.5):
            self.stops(HEAD + "sleep(60);}", "timeout")

    def test_ignoring_signals_and_closing_output_does_not_help(self):
        with mock.patch.object(judge_module, "WALL_SECONDS", 1.5):
            self.stops("#include <signal.h>\n#include <unistd.h>\nint main(void) {"
                       "signal(SIGXCPU, SIG_IGN); signal(SIGTERM, SIG_IGN);"
                       "close(1); close(2); while (1); }", "timeout")

    def test_endless_output(self):
        result = self.stops(HEAD + 'while (1) puts("aaaaaaaa");}', "output")
        self.assertLess(len(result["fail"]["got"]), 3000)

    def test_endless_error_output(self):
        self.stops(HEAD + 'while (1) fputs("aaaaaaaa", stderr);}', "output")

    def test_endless_file(self):
        self.stops(HEAD + 'FILE *f = fopen("x", "w"); while (1) fputs("aaaaaaaa", f);}',
                   "output")

    def test_eating_memory(self):
        self.stops(HEAD + "while (1) { char *p = malloc(1 << 20); memset(p, 1, 1 << 20); }}",
                   "memory")

    def test_cannot_start_other_processes(self):
        result = self.stops(HEAD + 'int n = fork() < 0; printf("%d\\n", n);}', "pass")
        self.assertEqual(result["cases"], ["pass"])
        self.stops(HEAD + "while (1) fork();}", "timeout")

    def test_nothing_left_running(self):
        result = self.stops(HEAD + 'printf("%d\\n", getpid()); fflush(stdout); while (1);}',
                            "timeout")
        with self.assertRaises(ProcessLookupError):
            os.kill(int(result["fail"]["got"]), 0)
        self.assertEqual(judge_module._running, set())

    def test_huge_source(self):
        self.assertEqual(judge("//" + "a" * 70000, ONE)["verdict"], "compile")

    def test_own_environment_is_hidden(self):
        with mock.patch.dict("os.environ", {"MY_SECRET": "1"}):
            result = body('printf(getenv("MY_SECRET") ? "seen" : "1");')
        self.assertEqual(result["verdict"], "pass")


class Sandbox(unittest.TestCase):
    def yes(self, code, includes=""):
        """运行一段代码。输出 1 表示事情没做成。"""
        result = judge(includes + HEAD + code + "}", ONE)
        self.assertEqual(result["verdict"], "pass", result)

    def test_is_on(self):
        judge(HEAD + "}", ONE)
        self.assertTrue(judge_module.sandboxed())

    def test_cannot_read_or_change_other_files(self):
        with tempfile.TemporaryDirectory(dir=os.path.dirname(__file__)) as folder:
            path = os.path.join(os.path.realpath(folder), "secret.txt")
            with open(path, "w", encoding="utf-8") as file:
                file.write("秘密")
            for way in "r", "w", "a":
                self.yes(f'puts(fopen("{path}", "{way}") ? "0" : "1");')
            self.yes(f'puts(remove("{path}") == 0 ? "0" : "1");')
            self.yes(f'puts(fopen("{path}2", "w") ? "0" : "1");')
            with open(path, encoding="utf-8") as file:
                self.assertEqual(file.read(), "秘密")

    def test_cannot_use_the_network(self):
        with socket.create_server(("127.0.0.1", 0)) as listener:
            port = listener.getsockname()[1]
            self.yes("int s = socket(AF_INET, SOCK_STREAM, 0); struct sockaddr_in a = {0};"
                     f"a.sin_family = AF_INET; a.sin_port = htons({port});"
                     "a.sin_addr.s_addr = htonl(0x7f000001);"
                     'puts(connect(s, (struct sockaddr *)&a, sizeof a) == 0 ? "0" : "1");'
                     "close(s);", "#include <sys/socket.h>\n#include <netinet/in.h>\n")

    def test_cannot_turn_into_another_program(self):
        self.yes('execl("/bin/echo", "echo", "0", NULL); puts("1");')

    def test_does_not_stop_judging_when_unavailable(self):
        """以后的系统如果去掉了 sandbox-exec，要还能判题，并且说得出没有隔离。"""
        with mock.patch.multiple(judge_module, _sandbox=None, SANDBOX_EXEC="/usr/bin/false"):
            self.assertEqual(body('puts("1");')["verdict"], "pass")
            self.assertFalse(judge_module.sandboxed())


if __name__ == "__main__":
    unittest.main()
