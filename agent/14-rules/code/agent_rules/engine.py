"""配置驱动的确定性计算（rules-engine.md §4–§7）：规则内容 → 输入校验 → 逐步求值 → 结果快照 → 可复算。

计算只在这里发生，模型不心算。三种规则：
- tiered   提成 / 阶梯：按阶梯表对 base 输入分段（marginal，超过部分按更高档计）或整额（whole，整额按所在档计）；
- formula  公式：有序步骤，每步一个受限表达式（agent_core.safe_expr），可指定该步舍入；
- scorecard 评分卡：各项得分按权重加权，再按分数档给等级。
结果一律是整数分（或整数分数）；配置里的比例用 Decimal 文本，不接受 float。
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from agent_core.safe_expr import ExprError, evaluate, parse
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .money import round_to, to_decimal

ENGINE_VERSION = "1.0"
_NS = uuid.UUID("0b7d6b9e-8f58-4c43-9d0e-5a2d9a0c7e11")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InputSpec(Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    type: str = Field(default="decimal", pattern=r"^(decimal|integer|cents|string)$")
    required: bool = True
    min: str | None = None
    max: str | None = None
    description: str = Field(default="", max_length=80)


class Rounding(Strict):
    places: int = Field(default=0, ge=0, le=8)
    mode: str = Field(default="half_up", pattern=r"^(half_up|half_even|down|up)$")


class Tier(Strict):
    lower: str                              # 含
    upper: str | None = None                # 不含；最后一档为 None
    rate: str                               # 0.05 = 5%
    fixed_cents: int = 0


class Step(Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    expr: str
    round: Rounding | None = None


class ScoreItem(Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    weight: str


class Grade(Strict):
    min_score: str
    grade: str


class RuleContent(Strict):
    schema_version: str = "1"
    kind: str = Field(pattern=r"^(tiered|formula|scorecard)$")
    inputs: list[InputSpec] = Field(min_length=1)
    base: str | None = None                 # tiered：阶梯依据的输入名
    mode: str | None = Field(default=None, pattern=r"^(marginal|whole)$")
    tiers: list[Tier] = []
    steps: list[Step] = Field(default=[], max_length=50)   # formula，最多 50 步
    output: str | None = None               # formula：作为结果的步骤名
    items: list[ScoreItem] = []             # scorecard
    grades: list[Grade] = []
    rounding: Rounding = Rounding()         # 结果落到整数分 / 整数分数时的舍入

    @model_validator(mode="after")
    def _shape(self) -> "RuleContent":
        names = {i.name for i in self.inputs}
        if self.kind == "tiered":
            if self.base not in names or not self.mode or not self.tiers:
                raise ValueError("tiered 需要 base（输入名）、mode 与 tiers")
            lowers = [to_decimal(t.lower) for t in self.tiers]
            uppers = [to_decimal(t.upper) if t.upper is not None else None for t in self.tiers]
            if lowers[0] != 0 or lowers != sorted(lowers):
                raise ValueError("阶梯要从 0 开始、下限递增")
            for idx, (up, nxt) in enumerate(zip(uppers, lowers[1:])):
                if up is None or up != nxt:
                    raise ValueError(f"第 {idx + 1} 档上限必须等于下一档下限（不留缺口、不重叠）")
            if uppers[-1] is not None:
                raise ValueError("最后一档不设上限")
        elif self.kind == "formula":
            seen = set(names)
            if not self.steps or self.output not in {s.name for s in self.steps}:
                raise ValueError("formula 需要 steps 与存在的 output")
            for step in self.steps:
                parse(step.expr)
                if step.name in seen:
                    raise ValueError(f"步骤名与输入或前面的步骤重复：{step.name}")
                seen.add(step.name)
        else:
            if not self.items or not self.grades or {i.name for i in self.items} - names:
                raise ValueError("scorecard 需要 items（每项都是输入）与 grades")
            if sum(to_decimal(i.weight) for i in self.items) != 1:
                raise ValueError("权重之和必须等于 1")
        return self


@dataclass(frozen=True)
class RuleVersion:
    rule_set: str
    version: int
    content: dict[str, Any]
    status: str = "published"               # draft / reviewing / approved / published / retired
    effective_from: date = date.min
    effective_to: date | None = None        # 不含；None = 长期有效
    priority: int = 0
    scope: dict[str, list[str]] | None = None   # {"stores": [...], "roles": [...]}，None = 租户内通用
    visibility: dict[str, list[str]] | None = None   # 字段组 → 可见角色；见 config_tool
    rollout: dict[str, list[str]] | None = None      # 灰度：{"stores": [...]}，None = 全量

    @property
    def sha(self) -> str:
        return content_sha(self.content)


def content_sha(content: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def validate_content(content: dict[str, Any]) -> list[str]:
    """保存与发布前的校验：结构、阶梯连续、表达式白名单、权重合计；返回问题列表。"""
    try:
        RuleContent.model_validate(content)
    except ValidationError as exc:
        return [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()]
    except ExprError as exc:
        return [str(exc)]
    return []


class CalcError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _read_inputs(spec: RuleContent, raw: dict[str, Any]) -> dict[str, Decimal | str]:
    values: dict[str, Decimal | str] = {}
    unknown = set(raw) - {i.name for i in spec.inputs}
    if unknown:
        raise CalcError("INPUT_UNKNOWN", f"多余的输入：{'、'.join(sorted(unknown))}")
    for item in spec.inputs:
        if item.name not in raw or raw[item.name] is None:
            if item.required:
                raise CalcError("INPUT_MISSING", f"缺少输入 {item.name}")
            continue
        value = raw[item.name]
        if item.type == "string":
            values[item.name] = str(value)
            continue
        try:
            number = to_decimal(value)
        except (TypeError, ArithmeticError, ValueError) as exc:
            raise CalcError("INPUT_TYPE", f"{item.name} 不是有效数字（不接受 float）：{value!r}") from exc
        if item.type in ("integer", "cents") and number != number.to_integral_value():
            raise CalcError("INPUT_TYPE", f"{item.name} 必须是整数")
        if (item.min is not None and number < to_decimal(item.min)) or (item.max is not None and number > to_decimal(item.max)):
            raise CalcError("INPUT_RANGE", f"{item.name} 超出范围 [{item.min}, {item.max}]")
        values[item.name] = number
    return values


def calculate(version: RuleVersion, raw_inputs: dict[str, Any], as_of: date, *, context: dict[str, Any] | None = None) -> dict[str, Any]:
    """计算并返回结果快照（可存库、可复算）。context 是程序注入的业务上下文，只进快照，不参与取值。"""
    spec = RuleContent.model_validate(version.content)
    values = _read_inputs(spec, raw_inputs)
    trace: list[dict[str, Any]] = []
    if spec.kind == "tiered":
        outputs, trace = _tiered(spec, values)
    elif spec.kind == "formula":
        outputs, trace = _formula(spec, values)
    else:
        outputs, trace = _scorecard(spec, values)
    inputs_text = {k: str(v) for k, v in values.items()}
    digest = hashlib.sha256(json.dumps([version.sha, inputs_text, as_of.isoformat()], sort_keys=True).encode()).hexdigest()
    calc_id = str(uuid.uuid5(_NS, digest))
    input_hash = hashlib.sha256(json.dumps(inputs_text, sort_keys=True).encode()).hexdigest()
    # 同一份快照两套名字：calc_id / version / content_sha256 / trace 是服务内部名，
    # computation_id / config_version / config_hash / breakdown 是 Luz-System 配置台“计算记录”的字段名
    return {"calc_id": calc_id, "computation_id": calc_id, "rule_set": version.rule_set, "rule_set_key": version.rule_set,
            "version": version.version, "config_version": version.version, "content_sha256": version.sha, "config_hash": version.sha,
            "engine_version": ENGINE_VERSION, "as_of": as_of.isoformat(), "inputs": inputs_text, "input_hash": input_hash,
            "outputs": outputs, "result": outputs, "trace": trace, "breakdown": trace, "context": context or {}}


def _tiered(spec: RuleContent, values: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    base = values[spec.base]  # type: ignore[index]
    total, trace = Decimal(0), []
    for idx, tier in enumerate(spec.tiers, start=1):
        lower, upper, rate = to_decimal(tier.lower), (to_decimal(tier.upper) if tier.upper is not None else None), to_decimal(tier.rate)
        if spec.mode == "marginal":
            span = (min(base, upper) if upper is not None else base) - lower
            if span <= 0:
                continue
            part = span * rate + tier.fixed_cents
            trace.append({"tier": idx, "span": str(span), "rate": tier.rate, "amount": str(part)})
            total += part
        elif base >= lower and (upper is None or base < upper):
            total = base * rate + tier.fixed_cents
            trace.append({"tier": idx, "base": str(base), "rate": tier.rate, "amount": str(total)})
    amount = int(round_to(total, spec.rounding.places, spec.rounding.mode))
    return {"amount_cents": amount}, trace + [{"step": "round", "before": str(total), "after": amount, **spec.rounding.model_dump()}]


def _formula(spec: RuleContent, values: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    env: dict[str, Any] = dict(values)
    trace = []
    for step in spec.steps:
        result = evaluate(step.expr, env)
        if isinstance(result, bool) or not isinstance(result, (Decimal, int)):
            raise CalcError("STEP_TYPE", f"步骤 {step.name} 的结果不是数字")
        result = to_decimal(result)
        if step.round:
            result = round_to(result, step.round.places, step.round.mode)
        env[step.name] = result
        trace.append({"step": step.name, "expr": step.expr, "value": str(result)})
    final = to_decimal(env[spec.output])  # type: ignore[index]
    amount = int(round_to(final, spec.rounding.places, spec.rounding.mode))
    return {"amount_cents": amount}, trace + [{"step": "round", "before": str(final), "after": amount}]


def _scorecard(spec: RuleContent, values: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    score = sum((values[i.name] * to_decimal(i.weight) for i in spec.items), Decimal(0))
    score = round_to(score, spec.rounding.places, spec.rounding.mode)
    grade = next((g.grade for g in sorted(spec.grades, key=lambda g: -to_decimal(g.min_score)) if score >= to_decimal(g.min_score)), None)
    return {"score": str(score), "grade": grade}, [{"step": "weighted", "score": str(score), "grade": grade}]


def replay(snapshot: dict[str, Any], version: RuleVersion) -> dict[str, Any]:
    """复算：用快照里的输入和同一份规则内容重算，返回 {same, expected, actual}。内容哈希不同直接判不一致。"""
    if snapshot["content_sha256"] != version.sha:
        return {"same": False, "reason": "规则内容与快照不是同一份", "expected": snapshot["outputs"], "actual": None}
    actual = calculate(version, snapshot["inputs"], date.fromisoformat(snapshot["as_of"]), context=snapshot.get("context"))
    return {"same": actual["outputs"] == snapshot["outputs"], "expected": snapshot["outputs"], "actual": actual["outputs"]}


def run_golden(version: RuleVersion, cases: list[dict[str, Any]], as_of: date | None = None) -> list[dict[str, Any]]:
    """黄金样例回归：每条 {name, inputs, expected}；返回失败的样例（空 = 全部通过）。发布前和改规则后必跑。"""
    failed = []
    for case in cases:
        try:
            outputs = calculate(version, case["inputs"], as_of or date.today())["outputs"]
        except (CalcError, ExprError) as exc:
            outputs = {"error": str(exc)}
        if outputs != case["expected"]:
            failed.append({"name": case.get("name", ""), "expected": case["expected"], "actual": outputs})
    return failed
