"""金额：整数分存储与计算，Decimal 只在换算与比例中间过程里出现（rules-engine.md §6）。

- 对外一律是整数分（`*_cents`）；元、百分比、比例用 `Decimal`（从文本或整数构造，不接受 float）；
- 舍入只发生在配置里写明的步骤，方式由配置指定，不用默认；
- 把总额按比例分给多方时用“最大余数法”，保证各份之和恰好等于总额（MONEY-003）。
"""
from __future__ import annotations

from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, Decimal, localcontext
from typing import Sequence

ROUNDING = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN, "down": ROUND_DOWN, "up": ROUND_UP}


def to_decimal(value: object) -> Decimal:
    if isinstance(value, float):
        raise TypeError("金额与比例不接受 float；用整数、数字文本或 Decimal")
    if isinstance(value, bool):
        raise TypeError("布尔值不是数字")
    return value if isinstance(value, Decimal) else Decimal(str(value).strip())


def round_to(value: object, places: int = 0, mode: str = "half_up") -> Decimal:
    if mode not in ROUNDING:
        raise ValueError(f"未知舍入方式 {mode}")
    with localcontext() as ctx:
        ctx.prec = 34
        return to_decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUNDING[mode])


def yuan_to_cents(yuan: object, mode: str = "half_up") -> int:
    """元（Decimal / 文本）→ 整数分，按 mode 舍入到分。"""
    with localcontext() as ctx:
        ctx.prec = 34
        return int(round_to(to_decimal(yuan) * 100, 0, mode))


def cents_to_yuan(cents: int) -> Decimal:
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError("分必须是整数")
    return (Decimal(cents) / 100).quantize(Decimal("0.01"))


def allocate(total_cents: int, weights: Sequence[object]) -> list[int]:
    """按权重把 total_cents 分成 len(weights) 份，各份之和恰好等于 total_cents。
    先各取整数部分，剩余的分按小数部分从大到小依次补 1 分；小数部分相同按下标先后，结果可复现。"""
    if isinstance(total_cents, bool) or not isinstance(total_cents, int) or total_cents < 0:
        raise ValueError("总额必须是非负整数分")
    ws = [to_decimal(w) for w in weights]
    if not ws or any(w < 0 for w in ws) or sum(ws) == 0:
        raise ValueError("权重必须非负且合计大于 0")
    total_w = sum(ws)
    with localcontext() as ctx:
        ctx.prec = 34
        exact = [Decimal(total_cents) * w / total_w for w in ws]
    parts = [int(x.to_integral_value(rounding=ROUND_DOWN)) for x in exact]
    left = total_cents - sum(parts)
    order = sorted(range(len(ws)), key=lambda i: (-(exact[i] - parts[i]), i))
    for i in order[:left]:
        parts[i] += 1
    return parts
