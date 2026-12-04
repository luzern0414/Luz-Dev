"""受限表达式求值：流程条件、规则公式共用（rules-engine.md §5、workflow-engine.md §5）。

只用标准库 `ast` 做白名单解释，不调用 `eval` / `exec` / `compile`，没有模型或配置能带进来的代码执行路径：
- 允许：常量、变量名、点取值与下标（只对 dict / list）、`and or not`、比较、`+ - * /` 与 `%`、三元、白名单函数；
- 不允许：`**`、位运算、lambda、推导式、f-string、赋值、`import`、任何以下划线开头的名字或属性、非白名单函数；
- 数值一律用 `Decimal`：字面量按十进制文本读入，超过 15 位有效数字的字面量被拒绝（改用 `d("…")`）；`/` 除以 0 报 `ExprError`；
- 长度、节点数、深度、结果位数都有上限，求值不会无限循环（语法里没有循环与递归）。
"""
from __future__ import annotations

import ast
import io
import re
import tokenize
from collections.abc import Callable, Mapping
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, Decimal, InvalidOperation, localcontext
from typing import Any

MAX_EXPR_CHARS = 500
MAX_NODES = 200
MAX_DEPTH = 20
MAX_LITERAL_DIGITS = 15
_DECIMAL_CONTEXT_PREC = 34

_ROUNDING = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN, "down": ROUND_DOWN, "up": ROUND_UP}


class ExprError(ValueError):
    """表达式不合法或求值失败；消息可直接写进校验报告与计算过程。"""


def d(value: Any) -> Decimal:
    """转 Decimal；float 不接受（会带入二进制误差），要先转成文本。"""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ExprError("布尔值不能当数字用")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        try:
            return Decimal(value.strip())
        except InvalidOperation as exc:
            raise ExprError(f"不是数字：{value!r}") from exc
    raise ExprError(f"不支持的数字类型：{type(value).__name__}")


def quantize(value: Any, places: int = 2, mode: str = "half_up") -> Decimal:
    """按位数舍入；mode 取 half_up（四舍五入）、half_even（银行家）、down（截断）、up（进一）。"""
    if mode not in _ROUNDING:
        raise ExprError(f"未知舍入方式：{mode}")
    if not isinstance(places, int) or isinstance(places, bool) or not 0 <= places <= 8:
        raise ExprError("舍入位数要在 0–8")
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_CONTEXT_PREC
        return d(value).quantize(Decimal(1).scaleb(-places), rounding=_ROUNDING[mode])


def _between(value: Any, low: Any, high: Any) -> bool:
    return d(low) <= d(value) <= d(high)


def _clamp(value: Any, low: Any, high: Any) -> Decimal:
    return min(max(d(value), d(low)), d(high))


def _sum(*items: Any) -> Decimal:
    flat: list[Any] = []
    for item in items:
        flat.extend(item) if isinstance(item, (list, tuple)) else flat.append(item)
    return sum((d(i) for i in flat), Decimal(0))


def _min(*items: Any) -> Decimal:
    flat = [d(i) for it in items for i in (it if isinstance(it, (list, tuple)) else [it])]
    if not flat:
        raise ExprError("min 需要至少一个数")
    return min(flat)


def _max(*items: Any) -> Decimal:
    flat = [d(i) for it in items for i in (it if isinstance(it, (list, tuple)) else [it])]
    if not flat:
        raise ExprError("max 需要至少一个数")
    return max(flat)


def _len(value: Any) -> int:
    if not isinstance(value, (list, tuple, str, dict)):
        raise ExprError("len 只用于列表、文本、对象")
    return len(value)


SAFE_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "d": d, "round": quantize, "min": _min, "max": _max, "sum": _sum, "abs": lambda v: abs(d(v)),
    "between": _between, "clamp": _clamp, "len": _len, "contains": lambda seq, item: item in seq,
}

_BIN = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b}
_CMP = {ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b, ast.Lt: lambda a, b: a < b,
        ast.LtE: lambda a, b: a <= b, ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b,
        ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}


def _check_literals(source: str) -> None:
    """只检查数字记号（字符串里的数字不算），避免 d("0.1234567890123456789") 被误拒。"""
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.NUMBER:
                digits = re.sub(r"\D", "", token.string.split("e")[0].split("E")[0]).lstrip("0")
                if len(digits) > MAX_LITERAL_DIGITS:
                    raise ExprError(f"数字字面量超过 {MAX_LITERAL_DIGITS} 位有效数字：{token.string}；改用 d(\"…\")")
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass                                           # 语法问题由后面的 ast.parse 报告


def parse(source: str) -> ast.Expression:
    """解析并校验（不求值）；校验器与执行器用同一份白名单，保存配置时就能报错。"""
    if not isinstance(source, str) or not source.strip():
        raise ExprError("表达式为空")
    if len(source) > MAX_EXPR_CHARS:
        raise ExprError(f"表达式超过 {MAX_EXPR_CHARS} 字符")
    _check_literals(source)
    try:
        tree = ast.parse(source.strip(), mode="eval")
    except SyntaxError as exc:
        raise ExprError(f"语法错误：{exc.msg}") from exc
    nodes = 0

    def walk(node: ast.AST, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise ExprError("表达式过长或嵌套过深")
        allowed = (ast.Expression, ast.Constant, ast.Name, ast.Load, ast.Attribute, ast.Subscript, ast.BoolOp, ast.And,
                   ast.Or, ast.UnaryOp, ast.Not, ast.USub, ast.UAdd, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div,
                   ast.Mod, ast.Compare, ast.IfExp, ast.Call, ast.List, ast.Tuple, *_CMP)
        if not isinstance(node, allowed):
            raise ExprError(f"不允许的语法：{type(node).__name__}")
        if isinstance(node, ast.Name) and (node.id.startswith("_") or node.id in {"eval", "exec", "compile", "open", "__import__"}):
            raise ExprError(f"不允许的名字：{node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ExprError(f"不允许的属性：{node.attr}")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float, str, bool, type(None))):
            raise ExprError("不允许的常量类型")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in SAFE_FUNCTIONS:
                raise ExprError("只能调用白名单函数：" + "、".join(sorted(SAFE_FUNCTIONS)))
            if node.keywords:
                raise ExprError("函数调用不支持关键字参数")
        for child in ast.iter_child_nodes(node):
            walk(child, depth + 1)

    walk(tree, 0)
    return tree


def referenced_names(source: str) -> set[str]:
    """表达式引用的顶层变量名，用于流程校验“引用的变量必须存在”。"""
    tree = parse(source)
    called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id not in called and n.id not in {"True", "False", "None"}}


def evaluate(source: str, variables: Mapping[str, Any] | None = None) -> Any:
    """在变量表上求值。变量里的 float 不接受（金额进来前就要是 Decimal、整数或文本）。"""
    tree = parse(source)
    env = dict(variables or {})

    def ev(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant):
            value = node.value
            return Decimal(repr(value)) if isinstance(value, float) else value
        if isinstance(node, ast.Name):
            if node.id in ("True", "False", "None"):
                return {"True": True, "False": False, "None": None}[node.id]
            if node.id not in env:
                raise ExprError(f"变量不存在：{node.id}")
            return _clean(env[node.id])
        if isinstance(node, ast.Attribute):
            base = ev(node.value)
            if not isinstance(base, Mapping) or node.attr not in base:
                raise ExprError(f"字段不存在：{node.attr}")
            return _clean(base[node.attr])
        if isinstance(node, ast.Subscript):
            base, key = ev(node.value), ev(node.slice)
            try:
                if isinstance(base, Mapping) or (isinstance(base, (list, tuple)) and isinstance(key, int)):
                    return _clean(base[key])
            except (KeyError, IndexError) as exc:
                raise ExprError(f"取值失败：{key!r}") from exc
            raise ExprError("下标只能用于对象与列表")
        if isinstance(node, (ast.List, ast.Tuple)):
            return [ev(e) for e in node.elts]
        if isinstance(node, ast.BoolOp):
            values = (ev(v) for v in node.values)
            return all(bool(v) for v in values) if isinstance(node.op, ast.And) else any(bool(v) for v in values)
        if isinstance(node, ast.UnaryOp):
            value = ev(node.operand)
            if isinstance(node.op, ast.Not):
                return not value
            return -d(value) if isinstance(node.op, ast.USub) else d(value)
        if isinstance(node, ast.BinOp):
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Add) and isinstance(left, str) and isinstance(right, str):
                return left + right
            a, b = d(left), d(right)
            with localcontext() as ctx:
                ctx.prec = _DECIMAL_CONTEXT_PREC
                if isinstance(node.op, (ast.Div, ast.Mod)):
                    if b == 0:
                        raise ExprError("除数为 0")
                    return a / b if isinstance(node.op, ast.Div) else a % b
                return _BIN[type(node.op)](a, b)
        if isinstance(node, ast.Compare):
            left = ev(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                right = ev(comparator)
                if not isinstance(op, (ast.In, ast.NotIn)) and _is_number(left) and _is_number(right):
                    result = _CMP[type(op)](d(left), d(right))
                elif isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) and not (isinstance(left, str) and isinstance(right, str)):
                    raise ExprError("大小比较只用于数字或文本")
                else:
                    result = _CMP[type(op)](left, right)
                if not result:
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            return ev(node.body) if ev(node.test) else ev(node.orelse)
        if isinstance(node, ast.Call):
            return SAFE_FUNCTIONS[node.func.id](*[ev(a) for a in node.args])  # type: ignore[union-attr]
        raise ExprError(f"不允许的语法：{type(node).__name__}")

    try:
        return ev(tree)
    except (TypeError, InvalidOperation, OverflowError) as exc:
        raise ExprError(f"求值失败：{exc}") from exc


def _is_number(value: Any) -> bool:
    return isinstance(value, (Decimal, int)) and not isinstance(value, bool)


def _clean(value: Any) -> Any:
    if isinstance(value, float):
        raise ExprError("变量里不能有 float；金额与比例请用 Decimal、整数或数字文本")
    return value
