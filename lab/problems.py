"""读取题库。每道题是 problems/ 下的一个文件夹。"""
import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "problems"

# 知识点，按学习的先后排
TOPICS = {
    "io": "变量与输入输出",
    "branch": "分支",
    "loop": "循环",
    "func": "函数",
    "array": "数组",
    "string": "字符串",
    "pointer": "指针",
    "struct": "结构体",
    "file": "文件",
    "memory": "动态内存与链表",
}


def _text(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


def load(folder=FOLDER):
    """返回 {题目编号: 题目}，按知识点顺序排好。题目写得不对就直接报错。"""
    order = list(TOPICS)
    found = []
    for path in sorted(folder.iterdir()):
        if not (path / "problem.json").exists():
            continue
        item = json.loads(_text(path / "problem.json"))
        item["id"] = path.name
        item["solution"] = _text(path / "solution.c")
        item["starter"] = _text(path / "starter.c")
        if item["topic"] not in TOPICS or item["kind"] not in ("code", "read"):
            raise ValueError(f"{path.name}：知识点或题型写错了")
        if not item["cases"] or not item["solution"]:
            raise ValueError(f"{path.name}：缺少测试数据或参考答案")
        found.append(item)
    found.sort(key=lambda p: (order.index(p["topic"]), p["id"]))
    return {p["id"]: p for p in found}
