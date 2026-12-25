"""题库自查：每道题的参考答案都真的编译、运行一遍；故意写错的答案必须被判错。"""
import os
import unittest
from concurrent.futures import ProcessPoolExecutor

from lab.judge import judge
from lab.problems import FOLDER, TOPICS, load

PROBLEMS = load()
WORKERS = min(8, os.cpu_count() or 1)


def _judge(job):
    name, code, item = job
    return name, judge(code, item["cases"], item["rules"])


class ProblemBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        jobs = []
        for pid, item in PROBLEMS.items():
            jobs.append((pid + "/solution", item["solution"], item))
            if item["kind"] != "read":
                jobs.append((pid + "/starter", item["starter"], item))
            if item["kind"] == "code":
                wrong = (FOLDER / pid / "wrong.c").read_text(encoding="utf-8")
                jobs.append((pid + "/wrong", wrong, item))
        with ProcessPoolExecutor(WORKERS) as pool:
            cls.results = dict(pool.map(_judge, jobs))

    def verdicts(self, name, kind):
        """这种题型的每道题：(题目, 这份代码的结果)。"""
        return [(item, self.results[f"{pid}/{name}"]) for pid, item in PROBLEMS.items()
                if item["kind"] == kind]

    def test_every_topic_has_problems(self):
        for topic in TOPICS:
            count = sum(p["topic"] == topic for p in PROBLEMS.values())
            self.assertGreaterEqual(count, 5, topic)

    def test_no_two_problems_share_a_title(self):
        titles = [item["title"] for item in PROBLEMS.values()]
        self.assertEqual(len(titles), len(set(titles)))

    def test_solutions_pass_every_case(self):
        for pid in PROBLEMS:
            with self.subTest(pid):
                result = self.results[pid + "/solution"]
                self.assertEqual(result["verdict"], "pass", result)
                self.assertEqual(result["notes"], [], "参考答案不应该有提醒，也不能忘了 free 和 fclose")

    def test_wrong_answers_are_caught(self):
        for item, result in self.verdicts("wrong", "code"):
            with self.subTest(item["id"]):
                self.assertEqual(result["verdict"], item["mistake"]["verdict"], result)

    def test_starters_compile_but_do_not_pass(self):
        for item, result in self.verdicts("starter", "code"):
            with self.subTest(item["id"]):
                self.assertNotIn(result["verdict"], ("pass", "compile"))

    def test_programs_to_fix_really_have_that_bug(self):
        for item, result in self.verdicts("starter", "fix"):
            with self.subTest(item["id"]):
                self.assertEqual(result["verdict"], item["mistake"]["verdict"], result)


if __name__ == "__main__":
    unittest.main()
