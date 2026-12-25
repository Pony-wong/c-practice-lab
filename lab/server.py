"""网页服务。只监听 127.0.0.1，别的电脑连不上。"""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from . import judge
from .problems import TOPICS

WEB = Path(__file__).resolve().parent.parent / "web"
FILES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/paint.js": ("paint.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
}
MAX_BODY = 256 * 1024
KINDS = {"code": "编程题", "fix": "改错题", "read": "读程序"}


def reason(result):
    """用一句话说这次错在哪，记到错题本里。"""
    if result["verdict"] == "compile":
        return result["notes"][0]["text"]
    return result["fail"]["message"] if result["fail"] else ""


class Refused(Exception):
    def __init__(self, status, text):
        super().__init__(text)
        self.status = status


class Handler(BaseHTTPRequestHandler):
    timeout = 60
    store = None  # 由 make_server 填上

    def log_message(self, *args):
        pass  # 不在终端里刷屏

    # ---------- 收发 ----------

    def _send(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status=200):
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json")

    def _guard(self):
        """这个服务会编译并运行代码，所以要防止别的网页偷偷往这里发代码。

        浏览器会如实写明请求发给谁（Host）、从哪个网页发出（Origin），两个都要对得上。
        """
        port = self.server.server_address[1]
        mine = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.headers.get("Host") not in mine:
            raise Refused(403, "只能在本机打开")
        origin = self.headers.get("Origin")
        if origin is not None and origin not in {"http://" + host for host in mine}:
            raise Refused(403, "不接受别的网页发来的请求")

    def _body(self):
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            raise Refused(415, "只接受 JSON")
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise Refused(411, "缺少长度") from None
        if not 0 <= size <= MAX_BODY:
            raise Refused(413, "内容太长")
        try:
            data = json.loads(self.rfile.read(size).decode("utf-8"))
        except ValueError:
            raise Refused(400, "内容不是 JSON") from None
        if not isinstance(data, dict):
            raise Refused(400, "内容格式不对")
        return data

    def _answer(self, work):
        try:
            self._guard()
            work()
        except Refused as error:
            self._json({"error": str(error)}, error.status)
        except (BrokenPipeError, ConnectionResetError):
            pass  # 网页提前关了
        except Exception as error:  # 一道题出错不能让整个服务停掉
            print(f"出错了：{type(error).__name__}: {error}")
            self._json({"error": "工具自己出错了，启动它的那个窗口里有详细信息。"}, 500)

    def do_GET(self):
        self._answer(self._get)

    def do_POST(self):
        self._answer(self._post)

    # ---------- 内容 ----------

    def _problem(self, pid):
        if not isinstance(pid, str) or pid not in self.store.problems:
            raise Refused(404, "没有这道题")
        return self.store.problems[pid]

    def _card(self, pid):
        item = self._problem(pid)
        return {"id": pid, "title": item["title"], "topic": TOPICS[item["topic"]],
                "kind": KINDS[item["kind"]], "level": item["level"]}

    def _get(self):
        path = urlsplit(self.path).path
        if path in FILES:
            name, kind = FILES[path]
            return self._send(200, (WEB / name).read_bytes(), kind)
        if path == "/api/ping":
            return self._json({"app": "c-practice-lab"})
        if path == "/api/today":
            return self._json(self._today())
        if path == "/api/topics":
            return self._json(self._topics())
        if path == "/api/mistakes":
            return self._json({
                "items": [{**self._card(m["id"]), **m} for m in self.store.mistakes()],
                "often": self.store.often()})
        found = re.fullmatch(r"/api/problem/([a-z0-9-]+)", path)
        if found:
            return self._json(self._detail(found.group(1)))
        raise Refused(404, "没有这个页面")

    def _today(self):
        plan = [{**self._card(p["id"]), "why": p["kind"], "done": p["done"]}
                for p in self.store.plan()]
        weak = [t["name"] for t in self.store.topics() if t["state"] == "weak"]
        more = self.store.one_more() if all(p["done"] for p in plan) else None
        return {"plan": plan, "weak": weak, "more": more, "recent": self.store.recent()}

    def _topics(self):
        states = self.store.states()
        topics = self.store.topics()
        for topic in topics:
            del topic["left"]
            topic["problems"] = [
                {**self._card(pid), "state": states[pid]}
                for pid, item in self.store.problems.items() if item["topic"] == topic["key"]]
        return topics

    def _detail(self, pid):
        item = self._problem(pid)
        data = {**self._card(pid), "reading": item["kind"] == "read",
                "fixing": item["kind"] == "fix", "text": item["text"],
                "input": item["input"], "output": item["output"], "hint": item["hint"],
                "starter": item["starter"], "draft": self.store.draft(pid), "sample": None,
                "can_peek": self.store.can_peek(pid), "sandboxed": judge.sandboxed()}
        if data["reading"]:
            data["program"] = item["solution"]
        else:
            first = item["cases"][0]
            data["sample"] = {"in": first.get("in", ""), "out": first.get("out", ""),
                              "files": first.get("files", {}),
                              "out_files": first.get("out_files", {})}
        return data

    def _post(self):
        data = self._body()
        path = urlsplit(self.path).path
        if path == "/api/focus":
            topics = data.get("topics")
            if not isinstance(topics, list):
                raise Refused(400, "内容格式不对")
            self.store.set_focus(topics)
            return self._json({"ok": True})

        item = self._problem(data.get("id"))
        if path == "/api/answer":
            message = self.store.record(item["id"], "peek", "", "看了答案")
            return self._json({
                "solution": item["cases"][0]["out"] if item["kind"] == "read"
                else item["solution"],
                "why": item["why"], "mistake": item.get("mistake", {}).get("note", ""),
                "review": message})

        code = data.get("code")
        if not isinstance(code, str):
            raise Refused(400, "没有收到内容")
        if path == "/api/draft":
            self.store.save_draft(item["id"], code)
            return self._json({"ok": True})
        if path == "/api/run" and item["kind"] != "read":
            self.store.save_draft(item["id"], code)
            given = data.get("input")
            if not isinstance(given, str):
                raise Refused(400, "没有收到输入")
            return self._json(judge.try_run(code, given, item["cases"][0].get("files")))
        if path == "/api/submit":
            self.store.save_draft(item["id"], code)
            if item["kind"] == "read":
                result = judge.judge_reading(code, item["cases"][0]["out"])
            else:
                result = judge.judge(code, item["cases"], item["rules"])
            result["review"] = self.store.record(item["id"], result["verdict"], code,
                                                 reason(result))
            if result["verdict"] == "pass":
                result["why"] = item["why"]
            return self._json(result)
        raise Refused(404, "没有这个功能")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # 刚关掉又马上启动时，不用等系统释放端口
    allow_reuse_address = True


def make_server(store, port):
    handler = type("LabHandler", (Handler,), {"store": store})
    return Server(("127.0.0.1", port), handler)
