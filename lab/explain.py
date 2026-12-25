"""把编译器和程序崩溃时的英文，翻译成大白话。"""
import re

MAX_NOTES = 4  # 一次最多讲几条，第一条改好后，后面的常常会跟着消失

# ---------- 中文标点 ----------

WIDE = {
    "；": ";", "，": ",", "（": "(", "）": ")", "｛": "{", "｝": "}", "【": "[", "】": "]",
    "“": '"', "”": '"', "‘": "'", "’": "'", "：": ":", "！": "!", "＝": "=", "＋": "+",
    "－": "-", "＜": "<", "＞": ">", "＆": "&", "＃": "#", "％": "%", "　": "空格", "。": ".",
    "、": ",", "《": "<", "》": ">",
}


def _outside_text(code):
    """逐个给出不在注释、字符串、字符里面的 (行号, 字符)。"""
    line, i, state = 1, 0, "code"
    while i < len(code):
        ch, two = code[i], code[i:i + 2]
        if ch == "\n":
            line += 1
            if state in ("line", "str", "chr"):
                state = "code"
        elif state == "code":
            if two == "//":
                state = "line"
            elif two == "/*":
                state = "block"
                i += 1
            elif ch == '"':
                state = "str"
            elif ch == "'":
                state = "chr"
            else:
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
        i += 1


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


def _unknown_function(m):
    name = m.group(1)
    if name in HEADERS:
        return f"用了 {name}，但开头少了 #include <{HEADERS[name]}>"
    return f"不认识函数 {name}。看看名字有没有拼错，或者把函数写在 main 前面。"


def _format_mismatch(m):
    want, have = m.group(1), m.group(2)
    if want.endswith("*") and not have.endswith("*") and "[" not in have:
        return "scanf 的变量前面少了 &。scanf 要的是变量的地址。"
    if want.endswith("*"):
        return f"scanf 的格式和变量类型对不上：格式要的是 {want}，你给的是 {have}。"
    return (f"printf 的格式和变量类型对不上：格式要的是 {want}，你给的是 {have}。"
            "整数用 %d，小数用 %f，字符用 %c，字符串用 %s。")


# (报错里的英文, 大白话)。大白话可以是文字，也可以是函数。按顺序找，先中先用。
RULES = [
    (r"expected ';' after return", "return 这一句末尾少了分号 ;"),
    (r"expected ';' after struct", "结构体定义的 } 后面少了分号 ;"),
    (r"expected ';' in 'for'", "for 的括号里要有两个分号，像这样：for (i = 0; i < n; i++)"),
    (r"expected ';'", "这里少了分号 ;"),
    (r"expected '\)'", "圆括号没配对，这里少了一个 )"),
    (r"expected '\('", "这里少了一个 ("),
    (r"expected '\]'", "方括号没配对，这里少了一个 ]"),
    (r"expected '\}'", "花括号没配对，少了一个 }。从这里往上，数一数每个 { 有没有对应的 }"),
    (r"extraneous closing brace", "多了一个 }，或者前面少了一个 {"),
    (r"extraneous '\)'", "多了一个 )"),
    (r"expected function body", "函数名后面应该接 { ，检查前后有没有多写或少写符号"),
    (r"expected expression", "这里应该有个值或算式，却没找到。看看前后有没有多写或漏写符号"),
    (r"expected identifier or '\('", "这行或上一行有多余的符号，常见的是多了一个 } 或者 ("),
    (r"expected parameter declarator", "函数的括号里写法不对，检查类型和逗号"),
    (r"expected \"FILENAME\"", "#include 后面的文件名要用 < > 包起来，像 #include <stdio.h>"),
    (r"'(.+)' file not found", lambda m: f"找不到头文件 {m.group(1)}，检查有没有拼错"),
    (r"invalid preprocessing directive", "# 开头的这行拼错了，检查 include 或 define"),
    (r"missing terminating '\"'", "字符串少了右边的双引号 \""),
    (r"missing terminating ' character",
     "单引号没配对。单引号里只放一个字符"),
    (r"empty character constant", "单引号里面是空的，里面要放一个字符"),
    (r"multi-character character constant|character constant too long",
     "单引号里只能放一个字符，多个字符要用双引号"),
    (r"call to undeclared (?:library )?function '(\w+)'", _unknown_function),
    (r"use of undeclared identifier '(\w+)'",
     lambda m: f"不认识 {m.group(1)}。看看有没有先定义，名字和大小写对不对"),
    (r"unknown type name '(\w+)'",
     lambda m: f"不认识类型 {m.group(1)}。看看有没有拼错，"
               "结构体要写成 struct 名字（除非用了 typedef）"),
    (r"must use 'struct' tag", "结构体的类型前面要加 struct"),
    (r"redefinition of '(\w+)'", lambda m: f"{m.group(1)} 定义了两次，删掉一个"),
    (r"conflicting types for '(\w+)'",
     lambda m: f"函数 {m.group(1)} 前后两次写的类型不一样，要改成一样的"),
    (r"no member named '(\w+)'", lambda m: f"结构体里没有 {m.group(1)} 这一项，检查拼写"),
    (r"member reference type .* is a pointer", "左边是指针，要用 -> 而不是 ."),
    (r"member reference type .* is not a pointer", "左边不是指针，要用 . 而不是 ->"),
    (r"member reference base type", "点号 . 左边的东西不是结构体"),
    (r"'main' must return 'int'", "main 前面要写 int：int main(void)"),
    (r"type specifier missing", "这里少写了类型，比如 int"),
    (r"too few arguments to function call", "调用函数时，给的参数少了"),
    (r"too many arguments to function call", "调用函数时，给的参数多了"),
    (r"array type '.*' is not assignable",
     "数组不能直接用 = 赋值。字符串用 strcpy，别的数组用循环一个个赋值"),
    (r"expression is not assignable", "= 左边必须是变量，不能是算式。判断相等要用 =="),
    (r"cannot assign to variable '(\w+)' with const",
     lambda m: f"{m.group(1)} 前面有 const，不能修改"),
    (r"read-only variable is not assignable", "这个东西带 const，不能修改"),
    (r"indirection requires pointer operand", "* 后面不是指针，不能取它指向的内容"),
    (r"incompatible integer to pointer", "这里要的是地址，你给的是整数。看看是不是少了 &"),
    (r"incompatible pointer to integer",
     "这里要的是整数，你给的是地址。看看是不是少了 *，或者把双引号写成了单引号的意思"),
    (r"incompatible pointer types", "两边指针的类型不一样，检查 * 和 & 的个数"),
    (r"initializing '.*' with an expression of incompatible type|"
     r"assigning to '.*' from incompatible type|passing '.*' to parameter of incompatible type",
     "两边的类型不一样，不能这样赋值或传参"),
    (r"invalid operands to binary expression", "这两种类型不能这样运算"),
    (r"subscripted value is not an array", "[ ] 左边不是数组，不能用下标"),
    (r"array subscript is not an integer", "数组下标必须是整数"),
    (r"void function '(\w+)' should not return a value",
     lambda m: f"函数 {m.group(1)} 写的是 void，不能 return 一个值"),
    (r"non-void function '(\w+)' should return a value",
     lambda m: f"函数 {m.group(1)} 需要 return 一个值"),
    (r"non-void function does not return a value",
     "这个函数要返回一个值，但有的情况下走到末尾也没有 return"),
    (r"'break' statement not in", "break 只能写在循环或 switch 里面"),
    (r"'continue' statement not in", "continue 只能写在循环里面"),
    (r"duplicate case value", "switch 里有两个一样的 case"),
    (r"expression is not an integer constant expression", "这里必须写固定的整数，不能用变量"),
    (r"variable-sized object may not be initialized",
     "用变量当长度的数组，不能同时写 = {...}，要用循环赋值"),
    (r"function definition is not allowed here",
     "函数不能写在另一个函数里面。看看上一个函数是不是少了 }"),
    (r"invalid suffix '(.+)' on integer constant",
     lambda m: f"数字后面多了 {m.group(1)}。变量名不能用数字开头"),
    (r"unterminated /\* comment", "注释 /* 没有写结尾的 */"),
    # 下面多数是提醒，能编译但很可能不是你想要的
    (r"format specifies type '(.+?)' but the argument has type '(.+?)'", _format_mismatch),
    (r"more '%' conversions than data arguments", "格式里的 % 比后面的变量多，漏写了变量"),
    (r"data argument not used by format string", "后面的变量比格式里的 % 多"),
    (r"invalid conversion specifier", "格式里的 % 后面写错了，常用的是 %d %f %c %s"),
    (r"using the result of an assignment as a condition", "判断相等要用 ==，一个 = 是赋值"),
    (r"equality comparison result unused", "赋值要用一个 =，这里写成了 =="),
    (r"has empty body", "这一行末尾多了个分号，后面的 { } 就不归它管了"),
    (r"variable '(\w+)' is (?:used )?uninitialized",
     lambda m: f"{m.group(1)} 还没有给初值就用了，里面是乱的数"),
    (r"array index .* is past the end", "下标超出了数组的范围。长度是 n 的数组，下标只到 n-1"),
    (r"array index .* is before the beginning", "数组下标不能是负数"),
    (r"division by zero|remainder by zero", "这里除以 0 了"),
    (r"result of comparison against a string literal|comparison between pointer and integer",
     "字符串不能用 == 比较，要用 strcmp；单个字符要用单引号"),
    (r"address of stack memory", "返回了函数里局部变量的地址，函数一结束它就失效了"),
    (r"all paths through this function will call itself", "这个递归没有停下来的条件"),
    (r"unused variable '(\w+)'", lambda m: f"{m.group(1)} 定义了但没用到"),
    (r"variable '(\w+)' set but not used", lambda m: f"{m.group(1)} 赋了值但后面没用到"),
    (r"expression result unused", "这一行算了结果却没有用上"),
    (r"misleading indentation", "这一行看着像在循环或 if 里面，其实不是。想包进去就加上 { }"),
    (r"suggest braces|dangling else|add explicit braces",
     "这个 else 到底跟哪个 if 是一对，看不清。建议加上 { }"),
    (r"implicit conversion from .* changes value", "这个数放进去会变，类型装不下"),
]


def translate(message):
    """翻译一条编译器的话。翻译不了就返回 None。"""
    for pattern, answer in RULES:
        found = re.search(pattern, message)
        if found:
            return answer(found) if callable(answer) else answer
    return None


def compiler_notes(stderr):
    """整理编译器的输出：错误在前，提醒在后，最多 MAX_NOTES 条。"""
    errors, warnings = [], []
    for line, level, message in re.findall(
            r"^main\.c:(\d+):\d+: (?:fatal )?(error|warning): (.*)$", stderr, re.M):
        note = {
            "line": int(line), "level": level, "raw": message,
            "text": translate(message) or "这条还没有中文解释，先看下面的英文原文。",
        }
        # 引号没配对时，clang 只给提醒，真正的错误报在后面，反而看不出原因
        bucket = errors if level == "error" or "missing terminating" in message else warnings
        if not any(n["line"] == note["line"] and n["text"] == note["text"] for n in bucket):
            bucket.append(note)
    for name in re.findall(r'^\s+"_(\w+)", referenced from', stderr, re.M):
        text = ("没有找到 main 函数。程序从 main 开始运行，检查有没有写、有没有拼错。"
                if name == "main" else f"函数 {name} 只有声明，没有写内容。")
        errors.append({"line": None, "level": "error", "raw": f"Undefined symbol: {name}",
                       "text": text})
    if errors:
        return errors[:MAX_NOTES]  # 有错误时先只看错误
    if warnings:
        return warnings[:MAX_NOTES]
    if "error" in stderr:
        return [{"line": None, "level": "error", "raw": stderr.strip()[:500],
                 "text": "编译没有成功，原因还没有中文解释，先看下面的英文原文。"}]
    return []


# ---------- 运行出错 ----------

CRASHES = [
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
    ("BUS", "访问了不该碰的内存。检查指针有没有赋值。"),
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


def difference_message(kind, row, expected, got, where):
    if not got.strip():
        return f"{where}是空的，什么都没有。"
    if kind == "space":
        return f"内容都对，只是空格或换行不一样，从第 {row} 行开始看。"
    if "请" in got and "请" not in expected:
        return "多输出了提示文字。这里不要打印“请输入”之类的话，只输出答案。"
    return f"{where}第 {row} 行和要求的不一样。"
