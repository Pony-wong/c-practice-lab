"""把编译器和程序崩溃时的英文，翻译成大白话。"""
import difflib
import re

MAX_NOTES = 4  # 一次最多讲几条，第一条改好后，后面的常常会跟着消失

# ---------- 中文标点 ----------

WIDE = {
    "【": "[", "】": "]", "“": '"', "”": '"', "‘": "'", "’": "'", "。": ".", "、": ",",
    "《": "<", "》": ">", "×": "*", "÷": "/", "≤": "<=", "≥": ">=", "≠": "!=", "—": "-",
    "\u3000": "空格", "\xa0": "空格",
}
# 其余的全角符号、字母和数字，编号正好都比英文的大 0xFEE0
WIDE.update({chr(n + 0xFEE0): chr(n) for n in range(0x21, 0x7F)})


def _outside_text(code):
    """逐个给出代码里的 (行号, 字符)。注释换成一个空格，引号里的内容去掉，只留引号。"""
    line, i, state = 1, 0, "code"
    while i < len(code):
        ch, two = code[i], code[i:i + 2]
        if ch == "\n":
            yield line, ch
            line += 1
            if state in ("line", "str", "chr"):
                state = "code"
        elif state == "code":
            if two in ("//", "/*"):
                state = "line" if two == "//" else "block"
                yield line, " "
                i += 1
            else:
                state = {'"': "str", "'": "chr"}.get(ch, "code")
                yield line, ch
        elif state == "block":
            if two == "*/":
                state = "code"
                i += 1
        elif state in ("str", "chr"):
            if ch == "\\":
                if code[i + 1:i + 2] == "\n":
                    line += 1
                i += 1
            elif ch == ('"' if state == "str" else "'"):
                state = "code"
                yield line, ch
        i += 1


def only_code(code):
    """去掉注释和引号里的内容，只留下真正的代码。"""
    return "".join(ch for _, ch in _outside_text(code))


def chinese_punctuation(code):
    """C 只认英文标点。中文标点引起的英文报错很难看懂，所以在编译之前先查一遍。"""
    notes, seen = [], set()
    for line, ch in _outside_text(code):
        if ch in WIDE and (line, ch) not in seen:
            seen.add((line, ch))
            right = WIDE[ch]
            text = ("用了中文输入法的空格，删掉重新打一个。" if right == "空格"
                    else f"用了中文标点 {ch}，要换成英文的 {right}")
            notes.append({"line": line, "level": "error", "text": text, "raw": ""})
    return notes[:MAX_NOTES]


# ---------- 编译器报错 ----------

HEADERS = {
    "printf": "stdio.h", "scanf": "stdio.h", "getchar": "stdio.h", "putchar": "stdio.h",
    "puts": "stdio.h", "fgets": "stdio.h", "fopen": "stdio.h", "fclose": "stdio.h",
    "fprintf": "stdio.h", "fscanf": "stdio.h", "sprintf": "stdio.h",
    "strlen": "string.h", "strcpy": "string.h", "strcmp": "string.h", "strcat": "string.h",
    "memset": "string.h", "strchr": "string.h",
    "malloc": "stdlib.h", "free": "stdlib.h", "calloc": "stdlib.h", "realloc": "stdlib.h",
    "abs": "stdlib.h", "atoi": "stdlib.h", "qsort": "stdlib.h",
    "sqrt": "math.h", "pow": "math.h", "fabs": "math.h",
    "isdigit": "ctype.h", "isalpha": "ctype.h", "islower": "ctype.h", "isupper": "ctype.h",
    "tolower": "ctype.h", "toupper": "ctype.h", "isspace": "ctype.h",
}


WORDS = ["auto", "break", "case", "char", "const", "continue", "default", "do", "double", "else",
         "float", "for", "if", "int", "long", "main", "return", "short", "sizeof", "static",
         "struct", "switch", "typedef", "unsigned", "void", "while", "NULL", "EOF", "FILE"]


def _similar(name, code):
    """没见过的名字多半是拼错了，从关键字、常用函数和代码里已有的名字中找一个最像的。"""
    known = {*WORDS, *HEADERS, *re.findall(r"[A-Za-z_]\w*", only_code(code))} - {name}
    same = sorted(word for word in known if word.lower() == name.lower())
    close = same or (difflib.get_close_matches(name, known, 1, 0.75) if len(name) > 2 else [])
    return close[0] if close else None


def _unknown(name, code, otherwise):
    if name == "elseif":
        return "else 和 if 中间要有空格：else if"
    right = _similar(name, code)
    if right and right.lower() == name.lower():
        return f"不认识 {name}。C 语言分大小写，这里要写 {right}。"
    return f"不认识 {name}，是不是想写 {right}？" if right else otherwise


def _unknown_function(m, code):
    name = m.group(1)
    if name in HEADERS:
        return f"用了 {name}，但开头少了 #include <{HEADERS[name]}>"
    return _unknown(name, code,
                    f"不认识函数 {name}。看看名字有没有拼错，或者把函数写在 main 前面。")


def _unknown_name(m, code):
    if m.group(1) in ("NULL", "EOF"):
        return f"用了 {m.group(1)}，但开头少了 #include <stdio.h>"
    return _unknown(m.group(1), code,
                    f"不认识 {m.group(1)}。看看有没有先定义，名字和大小写对不对")


def _unknown_type(m, code):
    if m.group(1) == "FILE":
        return "用了 FILE，但开头少了 #include <stdio.h>"
    if re.search(rf"\bstruct\s+{m.group(1)}\b", code):
        return f"结构体的类型要写全：struct {m.group(1)}"
    return _unknown(m.group(1), code, f"不认识类型 {m.group(1)}。看看有没有拼错，"
                    "结构体要写成 struct 名字（除非用了 typedef）")


def _format_mismatch(m, code):
    want, have = m.group(1), m.group(2)
    if want.endswith("*") and not have.endswith("*") and "[" not in have:
        return "scanf 的变量前面少了 &。scanf 要的是变量的地址。"
    if want == "char *" and "(*)[" in have:
        return "字符数组的名字本身就是地址，scanf 里不用再写 &。"
    if (want, have) == ("float *", "double *"):
        return "用 scanf 读 double 要写 %lf，不是 %f。"
    if want.endswith("*"):
        return f"scanf 的格式和变量类型对不上：格式要的是 {want}，你给的是 {have}。"
    if have == want + " *":
        return "printf 要的是变量里的数，你给的是地址。看看是不是多写了 &，或者少写了 *。"
    return (f"printf 的格式和变量类型对不上：格式要的是 {want}，你给的是 {have}。"
            "整数用 %d，小数用 %f，字符用 %c，字符串用 %s。")


def _named(text):
    """把报错里的名字填进这句话。"""
    return lambda m, code: text.format(m.group(1))


# (报错里的英文, 大白话)。大白话可以是文字，也可以是函数。按顺序找，先中先用。
RULES = [
    (r"expected ';' after return", "return 这一句末尾少了分号 ;"),
    (r"expected ';' after struct", "结构体定义的 } 后面少了分号 ;"),
    (r"expected ';' in 'for'|in 'for' statement specifier",
     "for 的括号里要有两个分号，像这样：for (i = 0; i < n; i++)"),
    (r"expected ';' (?:at end|after|in) (?:of )?(?:declaration list|member)",
     "结构体里每一项的末尾都要写分号 ;"),
    (r"expected member name", "结构体里每一项的末尾都要写分号 ;"),
    (r"expected ';'", "这里少了分号 ;"),
    (r"expected '\)'|unterminated function-like macro", "圆括号没配对，这里少了一个 )"),
    (r"expected '\('", "这里少了一个 ("),
    (r"expected '\]'", "方括号没配对，这里少了一个 ]"),
    (r"expected '\}'", "花括号没配对，少了一个 }。从这里往上，数一数每个 { 有没有对应的 }"),
    (r"extraneous closing brace", "多了一个 }，或者前面少了一个 {"),
    (r"extraneous '\)'", "多了一个 )"),
    (r"extraneous '\]'", "多了一个 ]，或者前面少了一个 ["),
    (r"expected function body", "函数名后面应该接 { ，检查前后有没有多写或少写符号"),
    (r"expected 'while' in do/while", "do { } 后面要接 while (条件);"),
    (r"expected expression", "这里应该有个值或算式，却没找到。看看前后有没有多写或漏写符号"),
    (r"expected identifier or '\('", "这行或上一行有多余的符号，常见的是多了一个 } 或者 ("),
    (r"expected identifier", "这里应该有个名字，看看前后有没有多写或漏写符号"),
    (r"expected parameter declarator", "函数的括号里写法不对，检查类型和逗号"),
    (r"(?:parameter|loop) .*outside of a function|outside of a function",
     "这一句跑到函数外面去了。看看前面的 { 和 } 是不是没配对"),
    (r"expected \"FILENAME\"", "#include 后面的文件名要用 < > 包起来，像 #include <stdio.h>"),
    (r"'(.+)' file not found", _named("找不到头文件 {}，检查有没有拼错")),
    (r"invalid preprocessing directive", "# 开头的这行拼错了，检查 include 或 define"),
    (r"missing terminating '\"'", "双引号没配对，看看字符串的左右两边是不是都有 \""),
    (r"missing terminating ' character",
     "单引号没配对。单引号里只放一个字符"),
    (r"empty character constant", "单引号里面是空的，里面要放一个字符"),
    (r"multi-character character constant|character constant too long",
     "单引号里只能放一个字符，多个字符要用双引号"),
    (r"call to undeclared (?:library )?function '(\w+)'", _unknown_function),
    (r"use of undeclared identifier '(\w+)'", _unknown_name),
    (r"unknown type name '(\w+)'", _unknown_type),
    (r"must use 'struct' tag to refer to type '(\w+)'",
     _named("结构体的类型要写全：struct {}")),
    (r"parameter '(\w+)' was not declared", _named("函数括号里的 {0} 少写了类型，比如 int {0}")),
    (r"redefinition of '(\w+)'", _named("{} 定义了两次，删掉一个")),
    (r"duplicate member '(\w+)'", _named("结构体里的 {} 写了两次，删掉一个")),
    (r"conflicting types for '(\w+)'", _named("函数 {} 前后两次写的类型不一样，要改成一样的")),
    (r"no member named '(\w+)'", _named("结构体里没有 {} 这一项，检查拼写")),
    (r"field has incomplete type", "结构体里不能直接放它自己，要放指针，像 struct Node *next;"),
    (r"incomplete (?:definition of )?type 'void'", "变量不能是 void 类型，换成 int 之类的"),
    (r"incomplete (?:definition of )?type", "这个结构体还没有定义，检查名字，定义要写在前面"),
    (r"member reference type .* is a pointer", "左边是指针，要用 -> 而不是 ."),
    (r"member reference type .* is not a pointer", "左边不是指针，要用 . 而不是 ->"),
    (r"member reference base type", "点号 . 左边的东西不是结构体"),
    (r"'main' must return 'int'", "main 前面要写 int：int main(void)"),
    (r"type specifier missing|type name requires a specifier", "这里少写了类型，比如 int"),
    (r"too few arguments to function call", "调用函数时，给的参数少了"),
    (r"too many arguments to function call", "调用函数时，给的参数多了"),
    (r"called object type .* is not a function", "括号前面不是函数。要做乘法的话，* 不能省"),
    (r"array type '.*' is not assignable",
     "数组不能直接用 = 赋值。字符串用 strcpy，别的数组用循环一个个赋值"),
    (r"non-object type .* is not assignable", "不能给函数名赋值。要交回结果，用 return"),
    (r"expression is not assignable", "= 左边必须是变量，不能是算式。判断相等要用 =="),
    (r"cannot assign to variable '(\w+)' with const", _named("{} 前面有 const，不能修改")),
    (r"read-only variable is not assignable", "这个东西带 const，不能修改"),
    (r"invalid '==' at end of declaration", "定义变量时给初值，要用一个 =，这里写成了 =="),
    (r"invalid ',' at end of declaration", "这里的逗号要改成分号 ;"),
    (r"array initializer must be", "数组的初值要写在 { } 里；字符数组可以用双引号"),
    (r"indirection requires pointer operand", "* 后面不是指针，不能取它指向的内容"),
    (r"incompatible integer to pointer", "这里要的是地址，你给的是整数。看看是不是少了 &"),
    (r"incompatible pointer to integer .*(?:'char'|'int') .*'char\[\d+\]'",
     "这里要的是一个字符或整数，你给的是字符串。单个字符要用单引号"),
    (r"incompatible pointer to integer", "这里要的是整数，你给的是地址。看看是不是少了 *"),
    (r"incompatible pointer types", "两边指针的类型不一样，检查 * 和 & 的个数"),
    (r"initializing 'FILE'", "文件要用指针：FILE *f = fopen(...)"),
    (r"initializing '.*with an expression of incompatible type|"
     r"assigning to '.*from incompatible type|passing '.*to parameter of incompatible type|"
     r"returning '.*from a function with incompatible result type",
     "两边的类型不一样，不能这样赋值、传参或返回"),
    (r"invalid operands to binary expression", "这两种类型不能这样运算"),
    (r"chained comparison",
     "不能连着写 1 <= x <= 3，要拆成两个比较：x >= 1 && x <= 3"),
    (r"use of logical '(..)' with constant operand",
     _named("{0} 的一边只写了一个数。每一边都要写完整，像 x == 1 {0} x == 2")),
    (r"subscripted value is not an array", "[ ] 左边不是数组，不能用下标"),
    (r"array subscript is not an integer", "数组下标必须是整数"),
    (r"void function '(\w+)' should not return a value",
     _named("函数 {} 写的是 void，不能 return 一个值")),
    (r"non-void function '(\w+)' should return a value", _named("函数 {} 需要 return 一个值")),
    (r"non-void function does not return a value",
     "这个函数要返回一个值，但有的情况下走到末尾也没有 return"),
    (r"'break' statement not in", "break 只能写在循环或 switch 里面"),
    (r"'continue' statement not in", "continue 只能写在循环里面"),
    (r"'(case|default)' statement not in", _named("{} 要写在 switch 的 {{ }} 里面")),
    (r"duplicate case value", "switch 里有两个一样的 case"),
    (r"expression is not an integer constant expression", "这里必须写固定的整数，不能用变量"),
    (r"variable-sized object may not be initialized",
     "用变量当长度的数组，不能同时写 = {...}，要用循环赋值"),
    (r"function definition is not allowed here",
     "函数不能写在另一个函数里面。看看上一个函数是不是少了 }"),
    (r"invalid suffix '(.+)' on integer constant",
     _named("数字后面多了 {}。变量名不能用数字开头")),
    (r"unterminated /\* comment", "注释 /* 没有写结尾的 */"),
    # 下面多数是提醒，能编译但很可能不是你想要的
    (r"format specifies type '(.+?)'(?: \(aka .+?\))? but the argument has type '(.+?)'",
     _format_mismatch),
    (r"more '%' conversions than data arguments", "格式里的 % 比后面的变量多，漏写了变量"),
    (r"data argument not used by format string", "后面的变量比格式里的 % 多"),
    (r"invalid conversion specifier|incomplete format specifier",
     "格式里的 % 后面写错了，常用的是 %d %f %c %s"),
    (r"using the result of an assignment as a condition", "判断相等要用 ==，一个 = 是赋值"),
    (r"equality comparison result unused", "赋值要用一个 =，这里写成了 =="),
    (r"has empty body", "这一行末尾多了个分号，后面的 { } 就不归它管了"),
    (r"variable '(\w+)' is (?:used )?uninitialized", _named("{} 还没有给初值就用了，里面是乱的数")),
    (r"array index .* is past the end", "下标超出了数组的范围。长度是 n 的数组，下标只到 n-1"),
    (r"array index .* is before the beginning", "数组下标不能是负数"),
    (r"will always overflow; destination buffer has size (\d+)",
     _named("字符数组只有 {} 格，放不下。别忘了结尾的 \\0 也要占一格")),
    (r"division by zero|remainder by zero", "这里除以 0 了"),
    (r"result of comparison against a string literal|comparison between pointer and integer",
     "字符串不能用 == 比较，要用 strcmp；单个字符要用单引号"),
    (r"comparing a pointer to a null character", "这里比的是地址。要比字符，前面加上 *"),
    (r"result of comparison .* is always (true|false)",
     lambda m, code: f"这个比较永远是{'真' if m.group(1) == 'true' else '假'}的，"
                     "看看括号和 = 有没有写错"),
    (r"address of stack memory", "返回了函数里局部变量的地址，函数一结束它就失效了"),
    (r"all paths through this function will call itself", "这个递归没有停下来的条件"),
    (r"unused variable '(\w+)'", _named("{} 定义了但没用到")),
    (r"variable '(\w+)' set but not used", _named("{} 赋了值但后面没用到")),
    (r"left operand of comma operator has no effect", "逗号左边的东西没有用上，看看逗号有没有写错"),
    (r"expression result unused", "这一行算了结果却没有用上"),
    (r"ignoring return value", "这个函数的结果没有用上"),
    (r"misleading indentation", "这一行看着像在循环或 if 里面，其实不是。想包进去就加上 { }"),
    (r"suggest braces|dangling else|add explicit braces",
     "这个 else 到底跟哪个 if 是一对，看不清。建议加上 { }"),
    (r"implicit conversion from .* changes value", "这个数放进去会变，类型装不下"),
]
UNKNOWN = "这条还没有中文解释，先看下面的英文原文。"


def translate(message, code=""):
    """翻译一条编译器的话。翻译不了就返回 None。"""
    for pattern, answer in RULES:
        found = re.search(pattern, message)
        if found:
            return answer(found, code) if callable(answer) else answer
    return None


def _look_again(message, number, plain):
    """编译器说的不一定是真正的原因，对着那一行代码再看一眼。看不出来就返回 None。

    比如 printf"%d", a); 少的是左括号，编译器却说少了分号。
    """
    rows = plain.split("\n")
    here = rows[number - 1]
    for left, right, name in ("()圆", "[]方"):
        have, need = here.count(left), here.count(right)
        if have != need and plain.count(left) != plain.count(right):
            return f"这一行的{name}括号没配对：{left} 有 {have} 个，{right} 有 {need} 个"
    if re.search(r"\bfor\s*\(", here) and here.count(";") < 2:
        return "for 的括号里要有两个分号，像这样：for (i = 0; i < n; i++)"
    if re.search(r'""\s*&?\w', here) and re.match(r"expected '\)'|invalid operands", message):
        return "双引号后面少了一个逗号 ,"
    if "''" in here and message.startswith("incompatible integer to pointer"):
        return "字符串要用双引号，单引号里只能放一个字符"
    if message.startswith("expected ')'"):
        return "括号里缺了东西，常见的是两个变量中间少了逗号或运算符号"
    if message.startswith("expected expression") and re.match(r"[\s}]*else\b", here):
        return "这个 else 没有和 if 配上对。看看上面 if (...) 的后面是不是多了分号"
    if message.startswith("expected identifier or '('") and re.search(
            r"\);\s*\{", "\n".join(rows[max(0, number - 2):number])):
        return "{ 前面多了一个分号"
    return None


def _brace_note(plain):
    """{ 和 } 的个数对不上时，靠缩进猜是从哪一行开始不对的。"""
    left, right = plain.count("{"), plain.count("}")
    if left == right:
        return None
    depth, before = 0, ";"
    for number, row in enumerate(plain.split("\n"), 1):
        text = row.strip()
        if not text or text.startswith("#"):
            continue
        indent = len(row) - len(row.lstrip())
        goes_on = before[-1] not in ";{}"  # 接着上一行的，比如没写 { } 的 if，缩进可以不一样
        if not goes_on and indent != 4 * (depth - text.startswith("}")):
            break
        depth += text.count("{") - text.count("}")
        before = text
    return {"line": number, "level": "error", "raw": "",
            "text": f"花括号没配对：{{ 有 {left} 个，}} 有 {right} 个。从这一行往上找"}


def compiler_notes(stderr, code=""):
    """整理编译器的输出：错误在前，提醒在后，最多 MAX_NOTES 条。"""
    plain = only_code(code)
    first, errors, warnings = [], [], []
    for line, level, message in re.findall(
            r"^main\.c:(\d+):\d+: (?:fatal )?(error|warning): (.*)$", stderr, re.M):
        again = _look_again(message, int(line), plain) if code and level == "error" else None
        note = {"line": int(line), "level": level, "raw": message,
                "text": again or translate(message, code) or UNKNOWN}
        # 引号没配对时，真正的原因常常夹在一堆别的错误中间，要提到最前面
        bucket = (first if "missing terminating" in message or "unterminated /*" in message
                  else errors if level == "error" else warnings)
        if not any(n["line"] == note["line"] and n["text"] == note["text"] for n in bucket):
            bucket.append(note)
    for name in re.findall(r'^\s+"_(\w+)", referenced from', stderr, re.M):
        text = ("没有找到 main 函数。程序从 main 开始运行，检查有没有写、有没有拼错。"
                if name == "main" else f"函数 {name} 只有声明，没有写内容。")
        errors.append({"line": None, "level": "error", "raw": f"Undefined symbol: {name}",
                       "text": text})
    braces = _brace_note(plain) if errors and not first and code else None
    if braces:
        errors = [braces] + [n for n in errors if "花括号" not in n["text"]]
    if first or errors:
        return (first + errors)[:MAX_NOTES]  # 有错误时先只看错误
    if warnings:
        return warnings[:MAX_NOTES]
    if "error" in stderr:
        return [{"line": None, "level": "error", "raw": stderr.strip()[:500],
                 "text": "编译没有成功，原因还没有中文解释，先看下面的英文原文。"}]
    return []


# ---------- 运行出错 ----------

CRASHES = [
    ("0xbebebebebebebebe", "malloc 借来的内存里是乱的数，还没赋值就用了。新结点的每一项都要赋值，"
                           "特别是 next：后面没有结点了就写 NULL。"),
    ("aaaaaaaaaaaa", "指针还没有赋值就用了。先让它指向一个变量，或者用 malloc 借一块内存。"),
    ("stack-overflow", "函数一层套一层停不下来，把内存用光了。检查递归有没有停下来的条件。"),
    ("heap-use-after-free", "用了已经 free 掉的内存。"),
    ("attempting double-free", "同一块内存 free 了两次。"),
    ("attempting free on address which was not malloc", "free 了不是 malloc 来的内存。"),
    ("strcpy-param-overlap", "复制字符串时，来源和目标是同一块地方。"),
    ("buffer-overflow", "数组越界了：用到了数组范围以外的位置。检查循环从几开始、到几结束，"
                        "字符数组还要给结尾的 '\\0' 留一格。"),
    ("buffer-underflow", "数组越界了：下标变成了负数。"),
    ("out of bounds", "数组越界了：下标超出了范围。长度是 n 的数组，下标是 0 到 n-1。"),
    ("null pointer", "用了空指针 NULL。先判断它是不是 NULL 再用。"),
    ("division by zero", "除以 0 了。"),
    ("signed integer overflow", "数太大，int 装不下了。检查循环会不会停，或者变量忘了给初值。"),
    ("misaligned address", "指针指向了奇怪的位置，可能没有给它赋值。"),
    ("shift exponent", "移位的位数不对。"),
    ("address points to the zero page",
     "用了空指针，或者 scanf 少写了 &。先看看指针有没有指向真正的变量。"),
    ("SEGV", "访问了不该碰的内存。常见原因：指针没赋值就用，或者 scanf 少写了 &。"),
    ("BUS", "改了不能改的内存。char *s = \"...\" 里的字不能改，要改就写成 char s[] = \"...\"。"),
]


def runtime_message(status, stderr, code):
    if status == "timeout":
        return "多半是死循环。检查循环的条件会不会变成假，循环变量有没有在变。"
    if status == "output":
        return "已经强行停下。多半是循环停不下来，一直在打印。"
    if status == "memory":
        return "已经强行停下。检查 malloc 是不是写在了停不下来的循环里。"
    for key, text in CRASHES:
        if key in stderr:
            return text
    return f"程序中途崩溃了（系统信号 {-code}）。检查数组下标和指针。"


def _same_numbers(expected, got):
    """每个数的大小都一样，只是写法不同，比如 3.5 和 3.50。"""
    want, have = expected.split(), got.split()
    try:
        return len(want) == len(have) and all(
            a == b or abs(float(a) - float(b)) < 0.005 for a, b in zip(want, have))
    except ValueError:
        return False


def difference_message(kind, row, expected, got, where):
    if not got.strip():
        return f"{where}是空的，什么都没有。"
    if kind == "space":
        return f"内容都对，只是空格或换行不一样，从第 {row} 行开始看。"
    # 判题时，没给初值的变量会先填上这些奇怪的数
    if re.search(r"-14316\d{5}\b|-10947\d{5}\b|\bnan\b", got):
        return "结果里有乱七八糟的数，说明有变量还没给初值就用了。求和的变量要先写 = 0。"
    if re.search("请|输入|[Pp]lease|[Ee]nter|[Ii]nput", got) and not re.search(
            "请|输入|please|enter|input", expected):
        return "多输出了提示文字。这里不要打印“请输入”之类的话，只输出答案。"
    if got.lower().split() == expected.lower().split():
        return "只有大小写不一样，改成和要求的一样。"
    if _same_numbers(expected, got):
        return "数是对的，只是小数的位数不一样。保留两位小数用 %.2f，一位用 %.1f。"
    return f"{where}第 {row} 行和要求的不一样。"
