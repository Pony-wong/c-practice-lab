"""网页服务：正常走一遍，再试试别的网页能不能偷偷发代码进来。"""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from lab import server
from lab.problems import load
from lab.store import Store


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.store = Store(Path(cls.folder.name) / "progress.db", load())
        cls.web = server.make_server(cls.store, 0)
        cls.port = cls.web.server_address[1]
        threading.Thread(target=cls.web.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.web.shutdown()
        cls.web.server_close()
        cls.store.close()
        cls.folder.cleanup()

    def ask(self, method, path, data=None, headers=None):
        link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        sent = {"Content-Type": "application/json", **(headers or {})}
        body = data if isinstance(data, (str, bytes)) else json.dumps(data) if data else None
        link.request(method, path, body.encode() if isinstance(body, str) else body, sent)
        reply = link.getresponse()
        text = reply.read().decode()
        link.close()
        return reply.status, text

    def test_only_listens_on_this_computer(self):
        self.assertEqual(self.web.server_address[0], "127.0.0.1")

    def test_pages(self):
        for path in ("/", "/app.js", "/paint.js", "/style.css", "/icon.svg", "/api/ping", "/api/today",
                     "/api/topics", "/api/mistakes", "/api/problem/ptr-01"):
            self.assertEqual(self.ask("GET", path)[0], 200, path)

    def test_cannot_read_other_files(self):
        for path in ("/run.py", "/../run.py", "/%2e%2e/run.py", "/data/progress.db",
                     "/api/problem/../../run"):
            self.assertEqual(self.ask("GET", path)[0], 404, path)

    def test_wrong_then_right(self):
        solution = self.store.problems["io-01"]["solution"]
        wrong = solution.replace("paid - price * count", "paid")
        status, text = self.ask("POST", "/api/submit", {"id": "io-01", "code": wrong})
        result = json.loads(text)
        self.assertEqual((status, result["verdict"]), (200, "wrong"))
        self.assertIn("错题本", result["review"])
        result = json.loads(self.ask("POST", "/api/submit", {"id": "io-01", "code": solution})[1])
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(json.loads(self.ask("GET", "/api/problem/io-01")[1])["draft"], solution)
        mistakes = json.loads(self.ask("GET", "/api/mistakes")[1])["items"]
        self.assertTrue(next(m for m in mistakes if m["id"] == "io-01")["note"])

    def test_trying_out_is_not_a_submission(self):
        before = len(self.store._rows("SELECT * FROM attempt"))
        code = '#include <stdio.h>\nint main(void) { int a; scanf("%d", &a); printf("%d", a * 2); }'
        status, text = self.ask("POST", "/api/run", {"id": "io-02", "code": code, "input": "21"})
        self.assertEqual((status, json.loads(text)["got"].strip()), (200, "42"))
        self.assertEqual(len(self.store._rows("SELECT * FROM attempt")), before)
        self.assertEqual(self.ask("POST", "/api/run", {"id": "io-02", "code": code})[0], 400)
        reading = next(p for p, item in self.store.problems.items() if item["kind"] == "read")
        self.assertEqual(
            self.ask("POST", "/api/run", {"id": reading, "code": code, "input": ""})[0], 404)

    def test_right_output_but_not_as_asked(self):
        solution = self.store.problems["memory-01"]["solution"]
        code = "\n".join(row for row in solution.split("\n") if "free(" not in row)
        result = json.loads(self.ask("POST", "/api/submit", {"id": "memory-01", "code": code})[1])
        self.assertEqual(result["verdict"], "rule")
        self.assertIn("free", result["fail"]["message"])
        self.assertEqual(self.store.states()["memory-01"], "none")

    def test_solution_is_not_sent_early(self):
        for pid, item in self.store.problems.items():
            text = self.ask("GET", "/api/problem/" + pid)[1]
            data = json.loads(text)
            self.assertNotIn("solution", data)
            self.assertNotIn("why", data)
            self.assertNotIn("mistake", data)
            if item["kind"] == "fix":  # 改错题不能提前说出错在哪
                self.assertNotIn(item["mistake"]["note"], text)

    def test_other_websites_are_refused(self):
        data = {"id": "io-01", "code": "int main(void) {}"}
        for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"},
                        {"Host": "evil.example"}, {"Host": f"evil.example:{self.port}"}):
            for path in ("/api/submit", "/api/run", "/api/draft"):
                self.assertEqual(self.ask("POST", path, data, headers)[0], 403, headers)
        self.assertEqual(self.ask("GET", "/api/today", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(
            self.ask("POST", "/api/submit", data, {"Content-Type": "text/plain"})[0], 415)
        same = {"Origin": f"http://127.0.0.1:{self.port}"}
        self.assertEqual(self.ask("POST", "/api/draft", data, same)[0], 200)

    def test_bad_requests(self):
        self.assertEqual(self.ask("POST", "/api/submit", "not json")[0], 400)
        self.assertEqual(self.ask("POST", "/api/submit", "[]")[0], 400)
        self.assertEqual(self.ask("POST", "/api/submit", {"id": "nope", "code": ""})[0], 404)
        self.assertEqual(self.ask("POST", "/api/submit", {"id": ["x"], "code": ""})[0], 404)
        self.assertEqual(self.ask("POST", "/api/submit", {"id": "io-01"})[0], 400)
        self.assertEqual(self.ask("POST", "/api/focus", {"topics": 3})[0], 400)
        self.assertEqual(self.ask("POST", "/api/draft", "x" * 300000)[0], 413)


if __name__ == "__main__":
    unittest.main()
