"""复习安排和做题记录。日期是假的，可以一天天往后拨。"""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from lab import schedule
from lab.problems import load
from lab.store import Store

PROBLEMS = load()


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "data" / "progress.db"
        self.now = date(2026, 2, 27)  # 特意选在月底
        self.store = Store(self.path, PROBLEMS, lambda: self.now)

    def tearDown(self):
        self.store.close()
        self.folder.cleanup()

    def later(self, days):
        self.now += timedelta(days=days)

    def book(self):
        return {m["id"]: m for m in self.store.mistakes()}

    def ids(self, kind=None):
        return [p["id"] for p in self.store.plan() if kind in (None, p["kind"])]

    def test_right_first_time_stays_out_of_book(self):
        self.store.record("io-01", "pass", "")
        self.assertEqual(self.book(), {})
        self.assertEqual(self.store.states()["io-01"], "pass")

    def test_typos_are_not_mistakes(self):
        self.store.record("io-01", "compile", "")
        self.store.record("io-01", "format", "")
        self.store.record("io-01", "rule", "")
        self.assertEqual(self.book(), {})
        self.assertEqual(self.store.topics()[0]["tried"], 0)

    def test_full_review_cycle(self):
        self.store.record("ptr-02", "wrong", "")
        self.store.record("ptr-02", "pass", "")  # 当天改对不算复习
        self.assertEqual((self.book()["ptr-02"]["right"], self.book()["ptr-02"]["due"]), (0, "明天"))
        for right, gap in ((1, 1), (2, 3), (3, 7)):
            self.later(gap)
            self.assertIn("ptr-02", self.ids("review"))
            self.store.record("ptr-02", "pass", "")
            self.assertEqual(self.book()["ptr-02"]["right"], right)
            self.assertFalse(self.book()["ptr-02"]["is_due"])
        self.later(14)
        self.assertIn("移出", self.store.record("ptr-02", "pass", ""))
        self.assertEqual(self.book(), {})

    def test_wrong_again_starts_over(self):
        self.store.record("ptr-02", "wrong", "")
        self.later(1)
        self.store.record("ptr-02", "pass", "")
        self.later(3)
        self.store.record("ptr-02", "crash", "")
        entry = self.book()["ptr-02"]
        self.assertEqual((entry["right"], entry["due"], entry["wrong"]), (0, "明天", 2))

    def test_early_practice_does_not_skip_waiting(self):
        self.store.record("ptr-02", "wrong", "")
        self.later(1)
        self.store.record("ptr-02", "pass", "")
        self.later(1)
        self.store.record("ptr-02", "pass", "")
        self.assertEqual((self.book()["ptr-02"]["right"], self.book()["ptr-02"]["due"]), (1, "后天"))

    def test_missed_days_do_not_lose_reviews(self):
        self.store.record("ptr-02", "wrong", "")
        self.later(40)
        self.assertIn("ptr-02", self.ids("review"))

    def test_peeking(self):
        self.store.record("io-01", "peek", "")
        self.assertIn("io-01", self.book())
        self.store.record("io-02", "pass", "")
        self.assertTrue(self.store.can_peek("io-02"))
        self.store.record("io-02", "peek", "")
        self.assertNotIn("io-02", self.book())

    def test_peeking_on_review_day_counts(self):
        self.store.record("ptr-02", "wrong", "")
        self.assertFalse(self.store.can_peek("ptr-02"))
        self.store.record("ptr-02", "pass", "")
        self.assertTrue(self.store.can_peek("ptr-02"))
        self.later(1)
        self.assertFalse(self.store.can_peek("ptr-02"))
        self.store.record("ptr-02", "peek", "")
        self.assertEqual(self.book()["ptr-02"]["wrong"], 2)

    def test_plan_is_stable_and_ticks_off(self):
        first = self.ids()
        self.assertEqual(len(first), schedule.DAILY)
        self.store.record(first[0], "wrong", "")
        self.assertEqual([p["done"] for p in self.store.plan()], [False] * 3)
        self.store.record(first[0], "pass", "")
        self.assertEqual(self.ids(), first)
        self.assertEqual([p["done"] for p in self.store.plan()], [True, False, False])

    def test_too_many_reviews_are_spread_out(self):
        for pid in list(PROBLEMS)[:10]:
            self.store.record(pid, "wrong", "")
        self.later(1)
        self.assertEqual(len(self.ids("review")), schedule.MAX_REVIEWS)
        self.assertEqual(len(self.ids("new")), 1)
        for pid in self.ids():
            self.store.record(pid, "pass", "")
        self.assertIn(self.store.one_more(), self.book())  # 多练一道时，先给没排上的复习

    def test_focus_changes_untouched_new_problems(self):
        before = self.ids()
        self.store.record(before[0], "pass", "")
        self.store.set_focus(["pointer", "string", "没有这个"])
        after = self.ids()
        self.assertEqual(after[0], before[0])
        self.assertEqual({PROBLEMS[p]["topic"] for p in after[1:]}, {"pointer", "string"})
        self.assertEqual(self.store.focus(), ["string", "pointer"])

    def test_weak_topic(self):
        self.store.record("str-01", "wrong", "")
        state = {t["key"]: t["state"] for t in self.store.topics()}
        self.assertEqual((state["string"], state["pointer"]), ("weak", "none"))

    def test_draft_is_hidden_on_review_day(self):
        self.store.record("ptr-02", "wrong", "")
        self.store.save_draft("ptr-02", "old")
        self.assertEqual(self.store.draft("ptr-02"), "old")
        self.later(1)
        self.assertIsNone(self.store.draft("ptr-02"))
        self.store.save_draft("ptr-02", "new")
        self.assertEqual(self.store.draft("ptr-02"), "new")

    def test_records_survive_restart(self):
        self.store.record("ptr-02", "wrong", "")
        self.store.close()
        self.store = Store(self.path, PROBLEMS, lambda: self.now)
        self.assertIn("ptr-02", self.book())

    def test_first_version_records_still_work(self):
        """第一版的记录文件里没有“错在哪”这一列，打开时要补上，原来的记录一条不少。"""
        old = Path(self.folder.name) / "old.db"
        with closing(sqlite3.connect(str(old))) as db:
            db.executescript("""
                CREATE TABLE attempt (id INTEGER PRIMARY KEY, problem TEXT, day TEXT, at TEXT,
                                      verdict TEXT, code TEXT);
                CREATE TABLE book (problem TEXT PRIMARY KEY, stage INTEGER, due TEXT, wrong INTEGER);
                INSERT INTO attempt VALUES (1, 'ptr-02', '2026-02-26', '', 'wrong', 'old code');
                INSERT INTO book VALUES ('ptr-02', 0, '2026-02-27', 1);""")
        for _ in range(2):  # 第二次打开，这一列已经有了
            with closing(Store(old, PROBLEMS, lambda: self.now)) as store:
                self.assertEqual([(m["id"], m["note"]) for m in store.mistakes()], [("ptr-02", "")])
                self.assertEqual(store._rows("SELECT code FROM attempt")[0]["code"], "old code")
                self.assertEqual(store.plan()[0]["id"], "ptr-02")

    def test_remembers_what_went_wrong(self):
        self.store.record("ptr-02", "wrong", "", "越界")
        self.store.record("ptr-02", "crash", "", "空指针")
        self.store.record("ptr-02", "compile", "", "少了分号")
        self.assertEqual(self.book()["ptr-02"]["note"], "空指针")

    def test_most_common_mistakes(self):
        for pid in ("io-01", "io-02", "io-03"):
            self.store.record(pid, "compile", "", "少了分号")
            self.store.record(pid, "compile", "", "少了分号")  # 同一题连着犯，只算一次
        self.store.record("io-01", "crash", "", "越界")
        self.assertEqual(self.store.often(), [{"note": "少了分号", "times": 3}])
        self.later(1)
        self.store.record("io-01", "crash", "", "越界")
        self.assertEqual([o["note"] for o in self.store.often()], ["少了分号", "越界"])

    def test_recent_days(self):
        self.assertEqual(self.store.recent()["streak"], 0)
        for pid in ("io-01", "io-02", "io-02"):
            self.store.record(pid, "pass", "")
        self.later(2)
        self.store.record("io-03", "pass", "")
        self.later(1)
        self.store.record("io-04", "wrong", "")
        recent = self.store.recent()
        self.assertEqual(recent["streak"], 1)  # 中间断过一天；今天还没做对，不算断
        self.assertEqual([d["count"] for d in recent["days"]], [0] * 10 + [2, 0, 1, 0])
        self.assertEqual([d["day"] for d in recent["days"]][-2:], ["3 月 1 日", "3 月 2 日"])
        self.store.record("io-04", "pass", "")
        self.assertEqual(self.store.recent()["streak"], 2)

    def test_everything_done(self):
        for pid in PROBLEMS:
            self.store.record(pid, "pass", "")
        self.later(1)
        self.assertEqual(self.store.plan(), [])
        self.assertIsNone(self.store.one_more())
        self.assertEqual({t["state"] for t in self.store.topics()}, {"done"})


if __name__ == "__main__":
    unittest.main()
