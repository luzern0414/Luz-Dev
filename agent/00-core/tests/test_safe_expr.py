"""受限表达式：允许什么、拒绝什么、Decimal 精度、资源上限（rules-engine.md §5、workflow-engine.md §2）。"""
from __future__ import annotations

from decimal import Decimal

import pytest

from agent_core.safe_expr import ExprError, evaluate, parse, quantize, referenced_names


def test_decimal_arithmetic_is_exact_and_rounding_is_explicit():
    assert evaluate("0.1 + 0.2") == Decimal("0.3")
    assert evaluate("round(amount * rate, 2)", {"amount": Decimal("1234.50"), "rate": Decimal("0.035")}) == Decimal("43.21")
    assert quantize("12.345", 2, "half_up") == Decimal("12.35") and quantize("12.345", 2, "half_even") == Decimal("12.34")
    assert quantize("12.349", 2, "down") == Decimal("12.34") and quantize("12.341", 2, "up") == Decimal("12.35")


def test_comparisons_conditionals_and_whitelisted_functions():
    env = {"o": {"amount": Decimal("150"), "tags": ["vip", "new"]}, "n": 3}
    assert evaluate("o.amount > 100 and 'vip' in o.tags", env) is True
    assert evaluate("clamp(o.amount, 0, 100) if n > 2 else 0", env) == Decimal("100")
    assert evaluate("between(n, 1, 5)", env) is True and evaluate("max(1, 2, 3) + min(4, 5) + abs(-1)") == Decimal("8")
    assert evaluate("sum([1, 2, 3]) + len(o.tags)", env) == Decimal("8")


@pytest.mark.parametrize("bad", [
    "__import__('os').system('x')", "a.__class__", "a._x", "2 ** 8", "[i for i in a]", "lambda: 1", "open('f')", "eval('1')", "a if", "x = 1",
    "f'{a}'", "a & b", "a << 1", "{1: 2}", "a(1)", "round(a, places=2)", "1" * 600,
])
def test_unsafe_or_invalid_expressions_are_rejected(bad):
    with pytest.raises(ExprError):
        parse(bad)


def test_literals_floats_and_division_by_zero():
    with pytest.raises(ExprError):
        evaluate("0.12345678901234567 + 1")                       # 超过 15 位有效数字：改用 d("…")
    assert evaluate('d("0.12345678901234567") + 1') == Decimal("1.12345678901234567")
    with pytest.raises(ExprError):
        evaluate("a + 1", {"a": 1.5})                             # 变量里不能有 float
    with pytest.raises(ExprError):
        evaluate("1 / 0")
    with pytest.raises(ExprError):
        evaluate("missing + 1", {})
    with pytest.raises(ExprError):
        evaluate("a < 'x'", {"a": 1})                             # 数字和文本不能比大小


def test_depth_limit_and_referenced_names():
    with pytest.raises(ExprError):
        parse("(" * 40 + "1" + ")" * 40 + " + " + " + ".join(["1"] * 250))
    assert referenced_names("round(a.b + c, 2) > d(1) and True") == {"a", "c"}
