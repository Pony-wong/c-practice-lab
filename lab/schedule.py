"""复习安排。规则很简单：

做错（或者看了答案）→ 进错题本，1 天后再做。
到期那天做对 → 下次隔 3 天，再下次 7 天，再下次 14 天。连着 4 次都对，就移出错题本。
到期那天做错 → 从头来，1 天后再做。
当天改对不算复习，因为刚看过，还没经过“快忘了再想起来”。
"""
from datetime import timedelta

GAPS = [1, 3, 7, 14]  # 每次复习之间隔几天

DAILY = 3             # 每天大约几道题
MAX_REVIEWS = 4       # 一天最多安排几道复习，免得堆太多不想做


def after_wrong(today):
    """返回 (已经连对几次, 哪天再做)。"""
    return 0, today + timedelta(days=GAPS[0])


def after_right(stage, due, today):
    """返回 (已经连对几次, 哪天再做)。哪天再做是 None 表示学会了，移出错题本。"""
    if today < due:
        return stage, due
    stage += 1
    if stage >= len(GAPS):
        return stage, None
    return stage, today + timedelta(days=GAPS[stage])


def topic_state(tried, total, in_book):
    """一个知识点练得怎么样：none / weak / ok / done"""
    if tried == 0:
        return "none"
    if in_book / tried >= 0.4:
        return "weak"
    return "done" if tried == total and in_book == 0 else "ok"


def pick_new(topics, count):
    """挑新题。topics 是一串 dict：focus、state、tried、left（还没做的题，先易后难）。

    先挑自己勾选的，再挑弱的，再挑练得少的。每个知识点轮流出一道。
    """
    ranked = sorted(topics, key=lambda t: (not t["focus"], t["state"] != "weak", t["tried"]))
    queues = [list(t["left"]) for t in ranked if t["left"]]
    picked = []
    while queues and len(picked) < count:
        for queue in queues:
            if len(picked) < count:
                picked.append(queue.pop(0))
        queues = [q for q in queues if q]
    return picked
