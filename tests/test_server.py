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
        for path in ("/", "/app.js", "/style.css", "/icon.svg", "/api/ping", "/api/today",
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

    def test_solution_is_not_sent_early(self):
        for pid, item in self.store.problems.items():
            text = self.ask("GET", "/api/problem/" + pid)[1]
            data = json.loads(text)
            self.assertNotIn("solution", data)
            self.assertNotIn("why", data)

    def test_other_websites_are_refused(self):
        data = {"id": "io-01", "code": "int main(void) {}"}
        for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"},
                        {"Host": "evil.example"}, {"Host": f"evil.example:{self.port}"}):
            self.assertEqual(self.ask("POST", "/api/submit", data, headers)[0], 403, headers)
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
