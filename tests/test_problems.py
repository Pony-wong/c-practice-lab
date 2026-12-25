"""题库自查：每道题的参考答案都真的编译、运行一遍；故意写错的答案必须被判错。"""
import os
import unittest
from concurrent.futures import ProcessPoolExecutor

from lab.judge import judge
from lab.problems import FOLDER, TOPICS, load

PROBLEMS = load()
WORKERS = min(6, os.cpu_count() or 1)


def _judge(job):
    name, code, cases = job
    return name, judge(code, cases)


class ProblemBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        jobs = []
        for pid, item in PROBLEMS.items():
            jobs.append((pid + "/solution", item["solution"], item["cases"]))
            if item["kind"] == "code":
                wrong = (FOLDER / pid / "wrong.c").read_text(encoding="utf-8")
                jobs.append((pid + "/wrong", wrong, item["cases"]))
                jobs.append((pid + "/starter", item["starter"], item["cases"]))
        with ProcessPoolExecutor(WORKERS) as pool:
            cls.results = dict(pool.map(_judge, jobs))

    def test_every_topic_has_problems(self):
        for topic in TOPICS:
            count = sum(p["topic"] == topic for p in PROBLEMS.values())
            self.assertGreaterEqual(count, 4, topic)

    def test_solutions_pass_every_case(self):
        for pid in PROBLEMS:
            with self.subTest(pid):
                result = self.results[pid + "/solution"]
                self.assertEqual(result["verdict"], "pass", result)
                self.assertEqual(result["notes"], [], "参考答案不应该有警告")

    def test_wrong_answers_are_caught(self):
        for pid, item in PROBLEMS.items():
            if item["kind"] == "code":
                with self.subTest(pid):
                    result = self.results[pid + "/wrong"]
                    self.assertEqual(result["verdict"], item["mistake"]["verdict"], result)

    def test_starters_compile_but_do_not_pass(self):
        for pid, item in PROBLEMS.items():
            if item["kind"] == "code":
                with self.subTest(pid):
                    self.assertNotIn(self.results[pid + "/starter"]["verdict"],
                                     ("pass", "compile"))


if __name__ == "__main__":
    unittest.main()
