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

function row(item, left, right) {
  return h("li", null, h("a", { href: "#/p/" + item.id }, left,
    h("span", { className: "name" }, item.title,
      h("span", { className: "small soft" }, item.topic + " · " + item.kind)), right));
}

const tag = (text, kind = "") => h("span", { className: "tag " + kind }, text);
const mark = (done) => h("span", {
  className: "mark" + (done ? " done" : ""), role: "img", "aria-label": done ? "已完成" : "没完成",
}, done ? "✓" : "");

// ---------- 今天 ----------

async function showToday() {
  const { plan, weak, more } = await api("today");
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
  ];
}

// ---------- 错题本 ----------

async function showMistakes() {
  const items = await api("mistakes");
  if (!items.length) {
    return [h("h1", null, "错题本是空的"),
      h("p", { className: "soft" }, "做错的题会自动放到这里，并安排好哪天再做。")];
  }
  return [
    h("h1", null, `错题本里有 ${items.length} 道题`),
    h("p", { className: "soft" }, "到了日子会自动排进“今天”。隔几天做一次，连着 4 次都对，就移出去。"),
    h("ul", { className: "list" }, items.map((m) => row(m, null,
      h("span", { className: "small" }, tag(m.due + "做", m.is_due ? "weak" : "plain"),
        h("span", { className: "soft" }, ` 已做对 ${m.right}/${m.need} 次`))))),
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

function lines(count) {
  return Array.from({ length: count }, (_, i) => i + 1).join("\n");
}

function makeEditor(text, reading, onsubmit) {
  const numbers = h("pre", { className: "numbers", "aria-hidden": "true" });
  const area = h("textarea", {
    value: text, spellcheck: false, wrap: "off", autocapitalize: "off", autocomplete: "off",
    autocorrect: "off", "aria-label": reading ? "写出你认为的输出" : "写代码",
    placeholder: reading ? "把你认为的输出写在这里" : "",
  });
  let leave = false; // 按过 Esc 以后，Tab 恢复成切换焦点，方便只用键盘的人
  const refresh = () => {
    numbers.textContent = lines(area.value.split("\n").length);
    numbers.scrollTop = area.scrollTop;
  };
  // 用 insertText 是为了保留“撤销”
  const insert = (value) => document.execCommand("insertText", false, value);
  area.addEventListener("input", refresh);
  area.addEventListener("scroll", () => { numbers.scrollTop = area.scrollTop; });
  area.addEventListener("keydown", (event) => {
    if (event.isComposing) return;
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
      event.preventDefault();
      onsubmit();
      return;
    }
    if (event.key === "Escape") { leave = true; return; }
    if (reading) return;
    const before = area.value.slice(0, area.selectionStart);
    const current = before.slice(before.lastIndexOf("\n") + 1);
    if (event.key === "Tab" && !leave && !event.shiftKey) {
      event.preventDefault();
      insert("    ");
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
  refresh();
  return {
    el: h("div", { className: "editor" + (reading ? " short" : "") }, numbers, area),
    area,
    set(value) { area.value = value; refresh(); },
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

function showResult(result, editor, next, reading) {
  const at = (line) => (line ? [h("button", {
    className: "link", type: "button", onclick: () => editor.jump(line),
  }, `第 ${line} 行`), "："] : null);
  const notes = (result.notes || []).map((n) => h("li", null, at(n.line), n.text,
    n.raw && h("span", { className: "raw" }, n.raw)));
  const review = result.review && h("p", { className: "small", style: "margin-top: 10px" }, result.review);
  const { verdict, fail, cases } = result;

  if (verdict === "pass") {
    return h("section", { className: "result good" },
      h("h2", null, reading ? "对了" : `通过，${cases.length} 组数据全对`),
      h("p", null, result.why),
      notes.length ? [h("h3", null, "能通过，不过编译器有提醒"), h("ul", null, notes)] : null,
      review, next);
  }
  if (verdict === "compile") {
    return h("section", { className: "result" }, h("h2", null, "编译没通过，还没开始测试"),
      h("p", { className: "small" }, "先改第一条，后面的常常会跟着消失。"), h("ul", null, notes));
  }
  const titles = {
    format: "就差一点：空格或换行不对", wrong: "答案不对", crash: "程序中途崩溃了",
    timeout: "程序停不下来", output: "输出太多", memory: "用的内存太多",
  };
  if (reading) {
    return h("section", { className: "result" + (verdict === "format" ? " warn" : "") },
      h("h2", null, titles[verdict]), h("p", null, fail.message), review);
  }
  const names = { pass: "✓", skipped: "没测" };
  return h("section", { className: "result" + (verdict === "format" ? " warn" : "") },
    h("h2", null, `第 ${fail.number} 组数据：${titles[verdict]}`),
    h("p", null, at(fail.line), fail.message),
    notes.length ? [h("h3", null, "编译器也提醒了"), h("ul", null, notes)] : null,
    h("div", { className: "cases small", style: "margin-top: 10px" }, cases.map((c, i) => h("span", null, `第 ${i + 1} 组 ${names[c] || "✗"}`))),
    fail.input.trim() ? block("输入", fail.input) : null,
    files(fail.files, "文件"),
    h("div", { className: "pair" },
      h("div", null, marked("应该是（" + fail.where + "）", fail.expected, fail.got)),
      h("div", null, marked("你的", fail.got, fail.expected))),
    review);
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

  async function submit() {
    if (busy) return;
    busy = true;
    clearTimeout(timer);
    submitButton.disabled = true;
    submitButton.textContent = "正在检查…";
    try {
      const result = await api("submit", { id, code: editor.area.value });
      let next = null;
      if (result.verdict === "pass") {
        const left = (await api("today")).plan.filter((p) => !p.done && p.id !== id);
        next = left.length
          ? h("a", { className: "button primary", href: "#/p/" + left[0].id }, "下一道")
          : h("a", { className: "button primary", href: "#/" }, "回到今天");
      }
      show(showResult(result, editor, next, item.reading));
    } catch (error) {
      oops(error);
    }
    busy = false;
    submitButton.disabled = false;
    submitButton.textContent = "提交";
  }

  const submitButton = h("button", { className: "primary", type: "button", onclick: submit }, "提交");
  const hint = h("details", null, h("summary", { className: "soft" }, "看提示"), h("p", null, item.hint));
  let sure = false;
  const answerButton = h("button", {
    className: "link small", type: "button",
    async onclick() {
      if (!sure) { sure = true; answerButton.textContent = "确定看答案？没做对过的题会放进错题本"; return; }
      try {
        const answer = await api("answer", { id });
        show(h("section", { className: "result good" }, h("h2", null, "参考答案"),
          h("pre", { className: "program" }, answer.solution),
          h("p", { style: "margin-top: 10px" }, answer.why),
          answer.mistake && h("p", { className: "small" }, "常见的错：" + answer.mistake),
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
  }, "清空重写");

  const sample = item.sample;
  return [h("div", { className: "work" },
    h("section", null,
      h("p", { className: "small soft" }, item.topic + " · " + item.kind),
      h("h1", null, item.title),
      item.text.map((t) => h("p", null, t)),
      item.reading ? h("pre", { className: "program" }, item.program) : [
        h("h3", null, "输入"), h("p", null, item.input),
        h("h3", null, "输出"), h("p", { style: "white-space: pre-line" }, item.output),
        h("div", { className: "pair" },
          h("div", null, sample.in.trim() ? block("输入例子", sample.in) : null, files(sample.files, "文件")),
          h("div", null, sample.out ? block("输出例子", sample.out) : null, files(sample.out_files, "写好的文件"))),
      ],
      h("div", { style: "margin-top: 16px" }, hint)),
    h("section", null, editor.el,
      h("div", { className: "actions" }, submitButton,
        h("span", { className: "small soft" }, "或按 ⌘ + 回车"),
        h("span", { className: "push" }), resetButton, answerButton),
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
