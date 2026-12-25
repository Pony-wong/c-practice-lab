"use strict";

const page = document.getElementById("page");

// 建一个网页元素。文字一律当普通文字放进去，不会被当成网页代码。
function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key in el) el[key] = value;
    else el.setAttribute(key, value);
  }
  el.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return el;
}

async function api(path, data) {
  const options = data && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
  let reply;
  try {
    reply = await fetch("/api/" + path, options);
  } catch {
    throw new Error("连不上刷题工具。它可能已经关了，重新启动一次再试。");
  }
  const result = await reply.json();
  if (!reply.ok) throw new Error(result.error || "出错了");
  return result;
}

function row(item, left, right, more) {
  return h("li", null, h("a", { href: "#/p/" + item.id }, left,
    h("span", { className: "name" }, item.title,
      h("span", { className: "small soft" }, item.topic + " · " + item.kind),
      more && h("span", { className: "small soft" }, more)), right));
}

const tag = (text, kind = "") => h("span", { className: "tag " + kind }, text);
const mark = (done) => h("span", {
  className: "mark" + (done ? " done" : ""), role: "img", "aria-label": done ? "已完成" : "没完成",
}, done ? "✓" : "");

// ---------- 今天 ----------

// 每天一根柱子，高度是那天做对了几道。只在最高的和今天的柱子上写数字
function recentDays({ streak, days }) {
  const counts = days.map((d) => d.count), most = Math.max(...counts), last = days.length - 1;
  if (!most) return null;
  return h("section", { className: "recent" },
    h("h2", null, "最近两周做对的题", streak > 1 && tag(`连着 ${streak} 天`)),
    h("ol", { className: "days" }, days.map(({ day, count }, i) => {
      const label = `${day}：做对 ${count} 道`;
      const bar = h("i");
      bar.style.height = 64 * count / most + "px";
      return h("li", { title: label, role: "img", "aria-label": label },
        h("b", null, count && (i === last || i === counts.indexOf(most)) ? count : ""), bar,
        h("span", null, i === last ? "今天" : i ? "" : day));
    })));
}

async function showToday() {
  const { plan, weak, more, recent } = await api("today");
  const left = plan.filter((p) => !p.done);
  const reviews = plan.filter((p) => p.why === "review").length;
  const parts = [reviews && `${reviews} 道复习`, plan.length - reviews && `${plan.length - reviews} 道新题`];
  let title = `今天做 ${plan.length} 道题`;
  if (left.length && left.length < plan.length) title = `还剩 ${left.length} 道题`;
  if (!left.length) title = plan.length ? "今天的题做完了" : "今天没有要做的题";
  return [
    h("h1", null, title),
    h("p", { className: "soft" }, !left.length ? "明天再来，或者多练一道。"
      : left.length < plan.length ? `一共 ${plan.length} 道，做完了 ${plan.length - left.length} 道`
      : parts.filter(Boolean).join("，")),
    plan.length ? h("ol", { className: "list" }, plan.map((p) =>
      row(p, mark(p.done), tag(p.why === "review" ? "复习" : "新题", p.why === "review" ? "weak" : "")))) : null,
    left.length ? h("a", { className: "button primary big", href: "#/p/" + left[0].id },
      left.length === plan.length ? "开始" : "继续")
      : more && h("a", { className: "button big", href: "#/p/" + more }, "再来一道"),
    weak.length ? h("p", { className: "soft small", style: "margin-top: 24px" }, "要加强：" + weak.join("、")) : null,
    recentDays(recent),
  ];
}

// ---------- 错题本 ----------

async function showMistakes() {
  const { items, often } = await api("mistakes");
  const usual = often.length ? [h("h2", { className: "sub" }, "你最常犯的错"),
    h("ul", { className: "list usual" }, often.map((o) => h("li", null,
      h("span", { className: "name" }, o.note), tag(o.times + " 次", "weak"))))] : null;
  if (!items.length) {
    return [h("h1", null, "错题本是空的"),
      h("p", { className: "soft" }, "做错的题会自动放到这里，并安排好哪天再做。"), usual];
  }
  return [
    h("h1", null, `错题本里有 ${items.length} 道题`),
    h("p", { className: "soft" }, "到了日子会自动排进“今天”。隔几天做一次，连着 4 次都对，就移出去。"),
    usual, usual && h("h2", { className: "sub" }, "要重做的题"),
    h("ul", { className: "list" }, items.map((m) => row(m, null,
      h("span", { className: "small" }, tag(m.due + "做", m.is_due ? "weak" : "plain"),
        h("span", { className: "soft" }, ` 已做对 ${m.right}/${m.need} 次`)),
      m.note && "上次：" + m.note.split("。")[0]))),
  ];
}

// ---------- 题目和进度 ----------

const STATES = { none: ["还没练", "plain"], weak: ["要加强", "weak"], ok: ["还可以", ""], done: ["都会了", ""] };

async function showTopics() {
  const topics = await api("topics");
  const picked = new Set(topics.filter((t) => t.focus).map((t) => t.key));
  const saved = h("span", { className: "small soft", role: "status" });
  return [
    h("h1", null, "题目和进度"),
    h("fieldset", { className: "choose" },
      h("legend", { className: "soft" }, "想先练哪些？勾上以后，新题会先从这里出。 ", saved),
      topics.map((t) => h("label", null, h("input", {
        type: "checkbox", checked: t.focus,
        async onchange(event) {
          if (event.target.checked) picked.add(t.key); else picked.delete(t.key);
          try { await api("focus", { topics: [...picked] }); saved.textContent = "已保存"; }
          catch (error) { saved.textContent = error.message; }
        },
      }), t.name))),
    topics.map((t) => {
      const [text, kind] = STATES[t.state];
      const good = h("i"), book = h("i", { className: "book" });
      good.style.width = (100 * (t.tried - t.in_book)) / t.total + "%";
      book.style.width = (100 * t.in_book) / t.total + "%";
      return h("details", { className: "topic" },
        h("summary", null, h("h2", null, t.name), tag(text, kind),
          h("span", { className: "small soft" }, `${t.total} 道题，做过 ${t.tried} 道`
            + (t.in_book ? `，${t.in_book} 道在错题本` : "")),
          h("span", { className: "small soft" }, "展开 ▾"),
          h("div", { className: "bar" }, good, book)),
        h("ul", { className: "list" }, t.problems.map((p) => row(p, mark(p.state === "pass"),
          p.state === "book" ? tag("错题", "weak") : tag(["", "简单", "中等", "较难"][p.level], "plain")))));
    }),
  ];
}

// ---------- 做题 ----------

// 上了颜色的代码，pieces 在 paint.js 里
const painted = (code) => pieces(code).map(([kind, text]) =>
  (kind ? h("span", { className: "c-" + kind }, text) : text));

// 编辑框是两层叠起来的：上面是真正能打字的 textarea，字是透明的；下面垫一层上了颜色的同样的字
function makeEditor(text, reading, onsubmit) {
  const numbers = h("pre", { "aria-hidden": "true" });
  const paint = h("pre", { className: "paint", "aria-hidden": "true" });
  const el = h("div", { className: "editor" + (reading ? " short" : "") });
  const area = h("textarea", {
    value: text, spellcheck: false, wrap: "off", autocapitalize: "off", autocomplete: "off",
    autocorrect: "off", "aria-label": reading ? "写出你认为的输出" : "写代码",
    placeholder: reading ? "把你认为的输出写在这里" : "",
    title: reading ? "" : "按 Tab 缩进，先按 Esc 再按 Tab 可以离开",
  });
  let leave = false; // 按过 Esc 以后，Tab 恢复成切换焦点，方便只用键盘的人
  let bad = new Set(); // 有错的行，行号标红
  const follow = () => {
    numbers.style.transform = `translateY(${-area.scrollTop}px)`;
    paint.style.transform = `translate(${-area.scrollLeft}px, ${-area.scrollTop}px)`;
  };
  const refresh = () => {
    const rows = area.value.split("\n");
    el.style.setProperty("--rows", rows.length); // 代码越长，编辑框越高
    numbers.replaceChildren(...rows.map((_, i) =>
      h("span", { className: bad.has(i + 1) ? "bad" : "" }, i + 1 + "\n")));
    paint.replaceChildren(...(reading ? [area.value] : painted(area.value)), "\n");
    follow();
  };
  // 用 insertText 是为了保留“撤销”
  const insert = (value) => document.execCommand("insertText", false, value);

  // 把选中的每一行都改一下，比如一起缩进。没有选中就只改光标在的这行
  function eachLine(change) {
    const { value, selectionStart: from, selectionEnd: to } = area;
    const start = value.lastIndexOf("\n", from - 1) + 1;
    const last = to > from && value[to - 1] === "\n" ? to - 1 : to; // 只选到行首，不算选中那一行
    const end = value.indexOf("\n", last) < 0 ? value.length : value.indexOf("\n", last);
    const old = value.slice(start, end).split("\n");
    const now = change(old);
    if (now.join("\n") === old.join("\n")) return;
    area.setSelectionRange(start, end);
    insert(now.join("\n"));
    const caret = Math.max(start, from + now[0].length - old[0].length);
    if (from === to) area.setSelectionRange(caret, caret);
    else area.setSelectionRange(start, start + now.join("\n").length);
  }
  const indent = (rows) => rows.map((r) => (r.trim() ? "    " + r : r));
  const outdent = (rows) => rows.map((r) => r.replace(/^( {1,4}|\t)/, ""));
  const comment = (rows) => {
    const real = rows.filter((r) => r.trim());
    if (real.length && real.every((r) => /^\s*\/\//.test(r))) return rows.map((r) => r.replace(/^(\s*)\/\/ ?/, "$1"));
    const space = Math.min(...real.map((r) => r.search(/\S/)));
    return rows.map((r) => (r.trim() ? r.slice(0, space) + "// " + r.slice(space) : r));
  };

  area.addEventListener("input", () => { bad = new Set(); refresh(); });
  area.addEventListener("scroll", follow);
  area.addEventListener("keydown", (event) => {
    if (event.isComposing) return;
    const command = event.metaKey || event.ctrlKey;
    if (event.key === "Enter" && command) {
      event.preventDefault();
      onsubmit();
      return;
    }
    if (event.key === "Escape") { leave = true; return; }
    if (event.key === "Shift" || reading) return;
    const before = area.value.slice(0, area.selectionStart);
    const current = before.slice(before.lastIndexOf("\n") + 1);
    if (event.key === "/" && command) {
      event.preventDefault();
      eachLine(comment);
    } else if (event.key === "Tab" && !leave) {
      event.preventDefault();
      if (event.shiftKey) eachLine(outdent);
      else if (area.value.slice(area.selectionStart, area.selectionEnd).includes("\n")) eachLine(indent);
      else insert(" ".repeat(4 - current.length % 4));
    } else if (event.key === "Enter") {
      event.preventDefault();
      insert("\n" + current.match(/^ */)[0] + (/\{\s*$/.test(current) ? "    " : ""));
    } else if (event.key === "}" && /^ {4,}$/.test(current) && area.selectionStart === area.selectionEnd) {
      event.preventDefault();
      area.setSelectionRange(area.selectionStart - 4, area.selectionStart);
      insert("}");
    }
    leave = false;
  });
  el.append(h("div", { className: "numbers" }, numbers), h("div", { className: "paper" }, paint, area));
  refresh();
  return {
    el, area,
    mark(lines) { bad = new Set(lines); refresh(); },
    jump(line) {
      const all = area.value.split("\n");
      const start = all.slice(0, line - 1).join("\n").length + (line > 1 ? 1 : 0);
      area.focus();
      area.setSelectionRange(start, start + (all[line - 1] || "").length);
      area.scrollTop = Math.max(0, (line - 5) * parseFloat(getComputedStyle(area).lineHeight));
    },
  };
}

const block = (title, text) => [h("h3", null, title), h("pre", { className: "box" }, text || "（空）")];
const files = (all, title) => Object.entries(all || {}).map(([name, text]) => block(`${title} ${name}`, text));

// 把不一样的行标出来
function marked(title, text, other) {
  const mine = text.replace(/\s+$/, "").split("\n"), theirs = other.replace(/\s+$/, "").split("\n");
  if (!text.trim()) return block(title, "");
  return [h("h3", null, title), h("pre", { className: "box" }, mine.map((line, i) =>
    line.trimEnd() === (theirs[i] ?? "\0").trimEnd() ? line + "\n"
      : h("span", { className: "off" }, line || " ")))];
}

const TITLES = {
  format: "就差一点：空格或换行不对", wrong: "答案不对", crash: "程序中途崩溃了",
  timeout: "程序停不下来", output: "输出太多", memory: "用的内存太多",
  rule: "输出对了，但没按要求写",
};

// “第 3 行”可以点，点了跳到那一行
const at = (editor, line) => (line ? [h("button", {
  className: "link", type: "button", onclick: () => editor.jump(line),
}, `第 ${line} 行`), "："] : null);

const noteList = (notes, editor) => h("ul", null, (notes || []).map((n) => h("li", null,
  at(editor, n.line), n.text, n.raw && h("span", { className: "raw" }, n.raw))));

function compileFailed(result, editor) {
  return h("section", { className: "result" }, h("h2", null, "编译没通过，还没开始运行"),
    result.notes.length > 1 && h("p", { className: "small" }, "先改第一条，后面的常常会跟着消失。"),
    noteList(result.notes, editor));
}

function showResult(result, editor, next, reading) {
  const { verdict, fail, cases, notes } = result;
  const review = result.review && h("p", { className: "small", style: "margin-top: 10px" }, result.review);
  const reminders = (title) => (notes.length ? [h("h3", null, title), noteList(notes, editor)] : null);

  if (verdict === "compile") return compileFailed(result, editor);
  if (verdict === "pass") {
    return h("section", { className: "result good" },
      h("h2", null, reading ? "对了" : `通过，${cases.length} 组数据全对`),
      h("p", null, result.why), reminders("能通过，不过还有要注意的"), review, next);
  }
  const box = "result" + (verdict === "format" || verdict === "rule" ? " warn" : "");
  if (reading || verdict === "rule") {
    return h("section", { className: box }, h("h2", null, TITLES[verdict]),
      h("p", null, at(editor, fail.line), fail.message), review);
  }
  const names = { pass: "✓", skipped: "没测" };
  return h("section", { className: box },
    h("h2", null, `第 ${fail.number} 组数据：${TITLES[verdict]}`),
    h("p", null, at(editor, fail.line), fail.message), reminders("编译器也提醒了"),
    h("div", { className: "cases small", style: "margin-top: 10px" }, cases.map((c, i) =>
      h("span", null, `第 ${i + 1} 组 ${names[c] || "✗"}`))),
    fail.input.trim() ? block("输入", fail.input) : null,
    files(fail.files, "文件"),
    h("div", { className: "pair" },
      h("div", null, marked("应该是（" + fail.where + "）", fail.expected, fail.got)),
      h("div", null, marked("你的", fail.got, fail.expected))),
    review);
}

// 试运行的结果：只给看输出，不说对错
function showTry(result, editor) {
  if (result.verdict === "compile") return compileFailed(result, editor);
  const ok = result.verdict === "ok";
  return h("section", { className: "result " + (ok ? "plain" : "") },
    h("h2", null, ok ? "试运行的结果" : TITLES[result.verdict]),
    ok ? null : h("p", null, at(editor, result.line), result.message),
    block(ok ? "屏幕输出" : "停下之前的屏幕输出", result.got),
    result.notes.length ? [h("h3", null, "编译器的提醒"), noteList(result.notes, editor)] : null,
    h("p", { className: "small soft", style: "margin-top: 10px" }, "试运行不算成绩，觉得没问题了再提交。"));
}

async function showProblem(id) {
  const item = await api("problem/" + id);
  const output = h("div", { "aria-live": "polite" });
  const start = item.reading ? "" : item.starter;
  let timer = null, busy = false;

  const editor = makeEditor(item.draft ?? start, item.reading, submit);
  editor.area.addEventListener("input", () => {
    clearTimeout(timer);
    const code = editor.area.value;
    timer = setTimeout(() => api("draft", { id, code }).catch(() => {}), 700);
  });
  const show = (...content) => {
    output.replaceChildren(...content.flat(Infinity).filter(Boolean));
    output.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };
  const oops = (error) => show(h("section", { className: "result" }, h("p", null, error.message)));

  // 把代码交给工具。检查完之前，两个按钮都不能再点
  async function send(path, extra, button, use) {
    if (busy) return;
    busy = true;
    clearTimeout(timer);
    const buttons = [submitButton, tryButton].filter(Boolean), label = button.textContent;
    for (const b of buttons) b.disabled = true;
    button.textContent = "正在运行…";
    try {
      const result = await api(path, { id, code: editor.area.value, ...extra });
      editor.mark([...(result.notes || []), result.fail || result].map((n) => n.line).filter(Boolean));
      await use(result);
    } catch (error) {
      oops(error);
    }
    busy = false;
    for (const b of buttons) b.disabled = false;
    button.textContent = label;
  }

  function submit() {
    return send("submit", {}, submitButton, async (result) => {
      let next = null;
      if (result.verdict === "pass") {
        item.can_peek = true;
        const left = (await api("today")).plan.filter((p) => !p.done && p.id !== id);
        next = left.length
          ? h("a", { className: "button primary", href: "#/p/" + left[0].id }, "下一道")
          : h("a", { className: "button primary", href: "#/" }, "回到今天");
      }
      show(showResult(result, editor, next, item.reading));
    });
  }

  const sample = item.sample;
  const needsInput = sample && sample.in.trim();
  const given = h("textarea", { className: "box given", rows: 3, spellcheck: false, value: sample ? sample.in : "",
    "aria-label": "试运行用的输入" });
  const tryButton = !item.reading && h("button", { type: "button",
    onclick: () => send("run", { input: given.value }, tryButton, (result) => show(showTry(result, editor))),
  }, "试运行");
  const submitButton = h("button", { className: "primary", type: "button", onclick: submit }, "提交");

  let sure = false;
  const answerButton = h("button", {
    className: "link small", type: "button",
    async onclick() {
      if (!sure && !item.can_peek) {
        sure = true;
        answerButton.textContent = "确定看答案？这题会放进错题本";
        return;
      }
      try {
        const answer = await api("answer", { id });
        show(h("section", { className: "result good" }, h("h2", null, "参考答案"),
          h("pre", { className: "program" }, item.reading ? answer.solution : painted(answer.solution)),
          h("p", { style: "margin-top: 10px" }, answer.why),
          answer.mistake && h("p", { className: "small" }, (item.fixing ? "原来错在：" : "常见的错：") + answer.mistake),
          answer.review && h("p", { className: "small" }, answer.review)));
      } catch (error) { oops(error); }
      sure = false;
      answerButton.textContent = "看答案";
    },
  }, "看答案");
  const resetButton = !item.reading && h("button", {
    className: "link small", type: "button",
    onclick() {
      editor.area.focus();
      editor.area.select();
      document.execCommand("insertText", false, start); // 点错了还能撤销
    },
  }, item.fixing ? "恢复原样" : "清空重写");

  return [h("div", { className: "work" + (item.reading ? " reading" : "") },
    h("section", null,
      h("p", { className: "small soft" }, item.topic + " · " + item.kind),
      h("h1", null, item.title),
      item.text.map((t) => h("p", null, t)),
      item.reading ? h("pre", { className: "program" }, painted(item.program)) : [
        h("h3", null, "输入"), h("p", null, item.input),
        h("h3", null, "输出"), h("p", { style: "white-space: pre-line" }, item.output),
        h("div", { className: "pair" },
          h("div", null, needsInput ? block("输入例子", sample.in) : null, files(sample.files, "文件")),
          h("div", null, sample.out ? block("输出例子", sample.out) : null, files(sample.out_files, "写好的文件"))),
      ],
      h("div", { style: "margin-top: 16px" },
        h("details", null, h("summary", { className: "soft" }, "看提示"), h("p", null, item.hint)))),
    h("section", null, editor.el,
      h("div", { className: "actions" }, submitButton, tryButton,
        h("span", { className: "small soft" }, "提交也可以按 ⌘ + 回车"),
        h("span", { className: "push" }, resetButton, answerButton)),
      needsInput ? h("details", { className: "own small" },
        h("summary", { className: "soft" }, "换成自己的输入来试运行"), given) : null,
      item.sandboxed ? null : h("p", { className: "small soft" }, "这台电脑上没能打开隔离保护，请只运行自己写的代码。"),
      output))];
}

// ---------- 切换页面 ----------

let visit = 0;
async function go() {
  const mine = ++visit;
  const path = location.hash.slice(1) || "/";
  for (const link of document.querySelectorAll("nav a")) {
    const here = link.getAttribute("href") === "#" + path;
    link.classList.toggle("here", here);
    if (here) link.setAttribute("aria-current", "page"); else link.removeAttribute("aria-current");
  }
  let content;
  try {
    if (path.startsWith("/p/")) content = await showProblem(path.slice(3));
    else if (path === "/mistakes") content = await showMistakes();
    else if (path === "/topics") content = await showTopics();
    else content = await showToday();
  } catch (error) {
    content = [h("h1", null, "出了点问题"), h("p", null, error.message)];
  }
  if (mine !== visit) return; // 已经切到别的页面了
  page.classList.toggle("wide", path.startsWith("/p/"));
  page.replaceChildren(...content.flat(Infinity).filter(Boolean));
  document.title = (page.querySelector("h1")?.textContent || "") + " · C 语言刷题";
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", go);
go();
