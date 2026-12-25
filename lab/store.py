"""保存做题记录，算出今天该做什么。数据放在本机的一个 SQLite 文件里。"""
import json
import sqlite3
import threading
from datetime import date, datetime, timedelta

from . import schedule
from .problems import TOPICS

TABLES = """
CREATE TABLE IF NOT EXISTS attempt (
    id INTEGER PRIMARY KEY, problem TEXT, day TEXT, at TEXT, verdict TEXT, code TEXT,
    note TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS book (
    problem TEXT PRIMARY KEY, stage INTEGER, due TEXT, wrong INTEGER);
CREATE TABLE IF NOT EXISTS plan (
    day TEXT, position INTEGER, problem TEXT, kind TEXT, PRIMARY KEY (day, position));
CREATE TABLE IF NOT EXISTS draft (problem TEXT PRIMARY KEY, day TEXT, code TEXT);
CREATE TABLE IF NOT EXISTS setting (name TEXT PRIMARY KEY, value TEXT);
"""

# 编译没过、只差空格、答案对了但没按要求写，都不算做错
NOT_COUNTED = ("compile", "format", "rule")  # 直接写进 SQL 里也正好是对的写法


def day_words(day, today):
    gap = (day - today).days
    if gap <= 0:
        return "今天"
    return {1: "明天", 2: "后天"}.get(gap, f"{gap} 天后")


class Store:
    def __init__(self, path, problems, today=date.today):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.problems = problems
        self.today = today
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(TABLES)
        if "note" not in {row["name"] for row in self._rows("PRAGMA table_info(attempt)")}:
            # 第一版的记录里没有“错在哪”这一列，补上，原来的记录不变
            self.db.execute("ALTER TABLE attempt ADD COLUMN note TEXT NOT NULL DEFAULT ''")

    def close(self):
        with self.lock:
            self.db.close()

    def _rows(self, sql, *values):
        return self.db.execute(sql, values).fetchall()

    # ---------- 记录 ----------

    def record(self, pid, verdict, code, note=""):
        """记下一次提交，更新错题本，返回一句给用户看的话。note 是一句“错在哪”。"""
        with self.lock, self.db:
            today = self.today()
            self.db.execute(
                "INSERT INTO attempt (problem, day, at, verdict, code, note) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (pid, today.isoformat(), datetime.now().isoformat(timespec="seconds"),
                 verdict, code, note))
            if verdict in NOT_COUNTED:
                return ""
            entry = self._entry(pid)
            if verdict == "pass":
                if entry is None:
                    return ""
                stage, due = schedule.after_right(entry["stage"], entry["due"], today)
                if due is None:
                    self.db.execute("DELETE FROM book WHERE problem = ?", (pid,))
                    return "这题连着几次都做对了，已经移出错题本。"
                self.db.execute("UPDATE book SET stage = ?, due = ? WHERE problem = ?",
                                (stage, due.isoformat(), pid))
                return f"这题在错题本里，{day_words(due, today)}再做一遍。"
            if verdict == "peek" and self.can_peek(pid):
                return ""
            stage, due = schedule.after_wrong(today)
            self.db.execute(
                "INSERT INTO book VALUES (?, ?, ?, 1) ON CONFLICT (problem) DO UPDATE "
                "SET stage = excluded.stage, due = excluded.due, wrong = wrong + 1",
                (pid, stage, due.isoformat()))
            return "已经放进错题本，明天会再安排一遍。"

    def _entry(self, pid):
        rows = self._rows("SELECT * FROM book WHERE problem = ?", pid)
        if not rows:
            return None
        return dict(rows[0], due=date.fromisoformat(rows[0]["due"]))

    def _passed(self, pid, day=None):
        sql = "SELECT 1 FROM attempt WHERE problem = ? AND verdict = 'pass'"
        return bool(self._rows(sql + " AND day = ?", pid, day) if day else self._rows(sql, pid))

    def can_peek(self, pid):
        """已经做对过、今天也不用复习的题，回头看看答案不算错。"""
        with self.lock:
            entry = self._entry(pid)
            return self._passed(pid) and (entry is None or entry["due"] > self.today())

    def save_draft(self, pid, code):
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO draft VALUES (?, ?, ?)",
                            (pid, self.today().isoformat(), code))

    def draft(self, pid):
        """上次写到哪了。到了复习的日子要从头写，不能一打开就是旧答案。"""
        with self.lock:
            rows = self._rows("SELECT day, code FROM draft WHERE problem = ?", pid)
            if not rows:
                return None
            entry, today = self._entry(pid), self.today()
            if entry and entry["due"] <= today and rows[0]["day"] < today.isoformat():
                return None
            return rows[0]["code"]

    # ---------- 想先练什么 ----------

    def focus(self):
        with self.lock:
            rows = self._rows("SELECT value FROM setting WHERE name = 'focus'")
            return json.loads(rows[0]["value"]) if rows else []

    def set_focus(self, topics):
        """改完以后，今天还没动过的新题会按新的选择重新挑。"""
        with self.lock, self.db:
            chosen = [t for t in TOPICS if t in topics]
            self.db.execute("INSERT OR REPLACE INTO setting VALUES ('focus', ?)",
                            (json.dumps(chosen),))
            day = self.today().isoformat()
            touched = {r["problem"] for r in
                       self._rows("SELECT DISTINCT problem FROM attempt WHERE day = ?", day)}
            plan = self._rows("SELECT * FROM plan WHERE day = ? ORDER BY position", day)
            if not plan:
                return
            keep = [(r["problem"], r["kind"]) for r in plan
                    if r["kind"] == "review" or r["problem"] in touched]
            taken = {pid for pid, _ in keep}
            fresh = self._pick(len(plan) - len(keep), taken)
            self._write_plan(day, keep + [(pid, "new") for pid in fresh])

    # ---------- 今天做什么 ----------

    def topics(self):
        with self.lock:
            tried = {r["problem"] for r in self._rows(
                f"SELECT DISTINCT problem FROM attempt WHERE verdict NOT IN {NOT_COUNTED}")}
            book = {r["problem"] for r in self._rows("SELECT problem FROM book")}
            focus = self.focus()
            result = []
            for key, name in TOPICS.items():
                items = [p for p in self.problems.values() if p["topic"] == key]
                done = [p for p in items if p["id"] in tried]
                in_book = [p for p in items if p["id"] in book]
                left = sorted((p for p in items if p["id"] not in tried),
                              key=lambda p: (p["level"], p["id"]))
                result.append({
                    "key": key, "name": name, "focus": key in focus,
                    "total": len(items), "tried": len(done), "in_book": len(in_book),
                    "state": schedule.topic_state(len(done), len(items), len(in_book)),
                    "left": [p["id"] for p in left],
                })
            return result

    def _pick(self, count, taken=()):
        topics = self.topics()
        for topic in topics:
            topic["left"] = [pid for pid in topic["left"] if pid not in taken]
        return schedule.pick_new(topics, count)

    def _write_plan(self, day, rows):
        self.db.execute("DELETE FROM plan WHERE day = ?", (day,))
        self.db.executemany("INSERT INTO plan VALUES (?, ?, ?, ?)",
                            [(day, i, pid, kind) for i, (pid, kind) in enumerate(rows)])

    def _due(self, today):
        rows = self._rows("SELECT problem FROM book WHERE due <= ? ORDER BY due, problem",
                          today.isoformat())
        return [r["problem"] for r in rows if r["problem"] in self.problems]

    def plan(self):
        """今天的安排。第一次打开时定下来，当天不再变，做完一道勾一道。"""
        with self.lock, self.db:
            today = self.today()
            day = today.isoformat()
            rows = self._rows("SELECT * FROM plan WHERE day = ? ORDER BY position", day)
            if not rows:
                reviews = self._due(today)[:schedule.MAX_REVIEWS]
                fresh = self._pick(max(1, schedule.DAILY - len(reviews)), set(reviews))
                self._write_plan(day, [(p, "review") for p in reviews]
                                 + [(p, "new") for p in fresh])
                rows = self._rows("SELECT * FROM plan WHERE day = ? ORDER BY position", day)
            return [{"id": r["problem"], "kind": r["kind"],
                     "done": self._passed(r["problem"], day)}
                    for r in rows if r["problem"] in self.problems]

    def one_more(self):
        """今天的做完了还想做：先给没排上的复习，再给新题。"""
        with self.lock:
            planned = {item["id"] for item in self.plan()}
            waiting = [p for p in self._due(self.today()) if p not in planned]
            return (waiting or self._pick(1, planned) or [None])[0]

    # ---------- 错题本和状态 ----------

    def mistakes(self):
        with self.lock:
            today = self.today()
            rows = self._rows(
                "SELECT *, (SELECT note FROM attempt WHERE attempt.problem = book.problem AND "
                f"note != '' AND verdict NOT IN {NOT_COUNTED} ORDER BY id DESC LIMIT 1) AS note "
                "FROM book ORDER BY due, problem")
            return [{"id": r["problem"], "wrong": r["wrong"], "right": r["stage"],
                     "note": r["note"] or "",
                     "need": len(schedule.GAPS),
                     "due": day_words(date.fromisoformat(r["due"]), today),
                     "is_due": date.fromisoformat(r["due"]) <= today}
                    for r in rows if r["problem"] in self.problems]

    def often(self):
        """最常犯的错，最多 3 种。同一天在同一道题上犯几次，只算一次。"""
        with self.lock:
            rows = self._rows(
                "SELECT note, COUNT(DISTINCT day || problem) AS times FROM attempt "
                "WHERE note != '' AND verdict != 'peek' AND note NOT LIKE '%行和%不一样%' "
                "GROUP BY note HAVING times > 1 ORDER BY times DESC, MAX(id) DESC LIMIT 3")
            return [{"note": r["note"], "times": r["times"]} for r in rows]

    def recent(self, count=14):
        """最近两周每天做对几道，以及到今天为止连着做了几天。"""
        with self.lock:
            done = {r["day"]: r["n"] for r in self._rows(
                "SELECT day, COUNT(DISTINCT problem) AS n FROM attempt "
                "WHERE verdict = 'pass' GROUP BY day")}
        today = self.today()
        days = [today - timedelta(days=back) for back in range(count - 1, -1, -1)]
        # 今天还没开始做，不算断了
        day = today if today.isoformat() in done else today - timedelta(days=1)
        streak = 0
        while day.isoformat() in done:
            streak += 1
            day -= timedelta(days=1)
        return {"streak": streak, "days": [
            {"day": f"{d.month} 月 {d.day} 日", "count": done.get(d.isoformat(), 0)} for d in days]}

    def states(self):
        """每道题的状态：book（在错题本）/ pass（做对过）/ none"""
        with self.lock:
            book = {r["problem"] for r in self._rows("SELECT problem FROM book")}
            passed = {r["problem"] for r in self._rows(
                "SELECT DISTINCT problem FROM attempt WHERE verdict = 'pass'")}
            return {pid: "book" if pid in book else "pass" if pid in passed else "none"
                    for pid in self.problems}
