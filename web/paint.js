"use strict";

// 把 C 代码切成一段段，每段标明是什么，网页再按种类上色。
// 只切开，不改内容：所有段拼起来必须和原来一模一样。
const KINDS = {
  note: /\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$)/,                                   // 注释
  text: /"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?|<\w+\.h>/,                  // 引号里的内容、头文件名
  hash: /#[ \t]*\w+/,                                                          // #include、#define
  word: new RegExp("\\b(?:auto|break|case|char|const|continue|default|do|double|else|enum"
    + "|extern|FILE|float|for|goto|if|int|long|NULL|return|short|signed|sizeof|static|struct"
    + "|switch|typedef|union|unsigned|void|while)\\b"),
  number: /\b\d[\w.]*/,
  // 中文标点和英文的长得很像，混进代码里就编译不过，所以一打出来就标红
  wide: /[\uff01-\uff5e\u3000-\u3002\u300a\u300b\u3010\u3011\u2018\u2019\u201c\u201d\u2014\u2260\u2264\u2265\xa0\xd7\xf7]/,
};
const PIECES = new RegExp(
  Object.entries(KINDS).map(([kind, rule]) => `(?<${kind}>${rule.source})`).join("|"), "g");

function pieces(code) {
  const result = [];
  let last = 0;
  for (const found of code.matchAll(PIECES)) {
    if (found.index > last) result.push(["", code.slice(last, found.index)]);
    result.push([Object.keys(KINDS).find((kind) => found.groups[kind] !== undefined), found[0]]);
    last = found.index + found[0].length;
  }
  if (last < code.length) result.push(["", code.slice(last)]);
  return result;
}
