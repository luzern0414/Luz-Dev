"""规则与配置驱动计算：整数分与舍入、阶梯 / 公式 / 评分卡、确定性与复算、版本选择、配置读取权限与审计、复核差异、黄金样例。"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from agent_core.safe_expr import ExprError
from agent_rules import (CalculateParams, CalcError, Caller, CompareParams, ConfigError, DictRepository, ReadConfigParams, RuleConfigService,
                         RuleVersion, allocate, calculate, replay, run_golden, validate_content, yuan_to_cents)

COMMISSION = {
    "kind": "tiered", "inputs": [{"name": "sales_cents", "type": "cents", "min": "0"}], "base": "sales_cents", "mode": "marginal",
    "tiers": [{"lower": "0", "upper": "1000000", "rate": "0.03"}, {"lower": "1000000", "upper": "3000000", "rate": "0.05"},
              {"lower": "3000000", "rate": "0.08", "fixed_cents": 0}],
    "rounding": {"places": 0, "mode": "half_up"},
}
WHOLE = {**COMMISSION, "mode": "whole"}
FORMULA = {
    "kind": "formula", "inputs": [{"name": "amount_cents", "type": "cents", "min": "0"}, {"name": "member_rate", "type": "decimal", "min": "0", "max": "1"}],
    "steps": [{"name": "discounted", "expr": "amount_cents * (1 - member_rate)", "round": {"places": 0, "mode": "half_up"}},
              {"name": "floor_price", "expr": "max(discounted, 100)"}],
    "output": "floor_price",
}
SCORECARD = {
    "kind": "scorecard", "inputs": [{"name": "attendance", "type": "decimal", "min": "0", "max": "100"}, {"name": "quality", "type": "decimal", "min": "0", "max": "100"}],
    "items": [{"name": "attendance", "weight": "0.4"}, {"name": "quality", "weight": "0.6"}],
    "grades": [{"min_score": "90", "grade": "A"}, {"min_score": "75", "grade": "B"}, {"min_score": "0", "grade": "C"}],
    "rounding": {"places": 1, "mode": "half_up"},
}


def ver(content, **kw):
    return RuleVersion(kw.pop("rule_set", "performance.commission"), kw.pop("version", 1), content, **kw)


def test_money_rounding_and_allocation_keep_the_total():
    assert yuan_to_cents("12.345") == 1235 and yuan_to_cents("12.345", "half_even") == 1234 and yuan_to_cents("12.349", "down") == 1234
    with pytest.raises(TypeError):
        yuan_to_cents(12.345)
    parts = allocate(100, [1, 1, 1])
    assert parts == [34, 33, 33] and sum(parts) == 100
    assert allocate(5, ["0.7", "0.3"]) == [4, 1] and sum(allocate(9999, [3, 5, 7, 11])) == 9999
    with pytest.raises(ValueError):
        allocate(100, [0, 0])


def test_tiered_marginal_vs_whole_are_distinct_and_exact():
    # 销售额 40,000 元 = 4,000,000 分：10,000 元 3%、20,000 元 5%、其余 8%
    out = calculate(ver(COMMISSION), {"sales_cents": 4_000_000}, date(2026, 10, 31))["outputs"]
    assert out == {"amount_cents": 30_000 + 100_000 + 80_000}
    assert calculate(ver(WHOLE), {"sales_cents": 4_000_000}, date(2026, 10, 31))["outputs"] == {"amount_cents": 320_000}
    assert calculate(ver(COMMISSION), {"sales_cents": 999_999}, date(2026, 10, 31))["outputs"] == {"amount_cents": 30_000}   # 29999.97 四舍五入


def test_formula_steps_round_where_declared_and_use_decimal():
    snap = calculate(ver(FORMULA), {"amount_cents": 999, "member_rate": "0.15"}, date(2026, 10, 31))
    assert snap["outputs"] == {"amount_cents": 849} and [t["step"] for t in snap["trace"]][:2] == ["discounted", "floor_price"]
    assert calculate(ver(FORMULA), {"amount_cents": 50, "member_rate": "0.5"}, date(2026, 10, 31))["outputs"] == {"amount_cents": 100}


def test_scorecard_weights_and_grade():
    assert calculate(ver(SCORECARD), {"attendance": "95", "quality": "88"}, date(2026, 10, 31))["outputs"] == {"score": "90.8", "grade": "A"}
    assert calculate(ver(SCORECARD), {"attendance": "60", "quality": "60"}, date(2026, 10, 31))["outputs"] == {"score": "60.0", "grade": "C"}


def test_inputs_are_validated_and_floats_are_refused():
    for bad, code in (({}, "INPUT_MISSING"), ({"sales_cents": 1.5}, "INPUT_TYPE"), ({"sales_cents": "12.5"}, "INPUT_TYPE"),
                      ({"sales_cents": -1}, "INPUT_RANGE"), ({"sales_cents": 1, "x": 2}, "INPUT_UNKNOWN")):
        with pytest.raises(CalcError) as err:
            calculate(ver(COMMISSION), bad, date(2026, 10, 31))
        assert err.value.code == code


def test_content_validation_rejects_gaps_unsafe_expressions_and_bad_weights():
    assert validate_content(COMMISSION) == [] and validate_content(FORMULA) == [] and validate_content(SCORECARD) == []
    gap = {**COMMISSION, "tiers": [{"lower": "0", "upper": "100", "rate": "0.1"}, {"lower": "200", "rate": "0.2"}]}
    assert any("缺口" in p for p in validate_content(gap))
    unsafe = {**FORMULA, "steps": [{"name": "discounted", "expr": "__import__('os').system('x')"}], "output": "discounted"}
    assert validate_content(unsafe)
    power = {**FORMULA, "steps": [{"name": "discounted", "expr": "amount_cents ** 2"}], "output": "discounted"}
    assert validate_content(power)
    assert any("权重" in p for p in validate_content({**SCORECARD, "items": [{"name": "attendance", "weight": "0.5"}, {"name": "quality", "weight": "0.6"}]}))
    assert validate_content({"kind": "formula"})


def test_same_inputs_same_rule_same_result_and_replay_detects_drift():
    v = ver(COMMISSION)
    a = calculate(v, {"sales_cents": 2_000_000}, date(2026, 10, 31))
    b = calculate(v, {"sales_cents": "2000000"}, date(2026, 10, 31))
    assert a["calc_id"] == b["calc_id"] and a["outputs"] == b["outputs"]            # 确定性：同输入同规则同结果同编号
    assert replay(a, v)["same"] is True
    changed = ver({**COMMISSION, "tiers": [{"lower": "0", "upper": "1000000", "rate": "0.04"}, *COMMISSION["tiers"][1:]]}, version=2)
    again = replay(a, changed)
    assert again["same"] is False and "不是同一份" in again["reason"]


def test_golden_cases_catch_a_regression():
    cases = [{"name": "低档", "inputs": {"sales_cents": 500_000}, "expected": {"amount_cents": 15_000}},
             {"name": "跨档", "inputs": {"sales_cents": 2_000_000}, "expected": {"amount_cents": 80_000}},
             {"name": "越界输入", "inputs": {"sales_cents": -5}, "expected": {"error": "x"}}]
    assert [c["name"] for c in run_golden(ver(COMMISSION), cases)] == ["越界输入"]
    cheaper = ver({**COMMISSION, "tiers": [{"lower": "0", "upper": "1000000", "rate": "0.02"}, *COMMISSION["tiers"][1:]]})
    assert {c["name"] for c in run_golden(cheaper, cases)} >= {"低档", "跨档"}


# ------------------------------------------------------------------ 配置读取 / 计算 / 复核

def service():
    repo = DictRepository()
    repo.add("t1", ver(COMMISSION, version=1, effective_from=date(2026, 1, 1), effective_to=date(2026, 10, 1)))
    repo.add("t1", ver({**COMMISSION, "tiers": [{"lower": "0", "upper": "1000000", "rate": "0.04"}, *COMMISSION["tiers"][1:]]}, version=2,
                       effective_from=date(2026, 10, 1), visibility={"tiers": ["finance"]}))
    repo.add("t1", ver(COMMISSION, version=3, status="draft", effective_from=date(2026, 10, 1)))
    repo.add("t1", ver(FORMULA, rule_set="pricing.member_discount", scope={"stores": ["s9"]}))
    repo.add("t2", ver(COMMISSION, version=7, effective_from=date(2026, 1, 1)))
    return RuleConfigService(repo)


def clerk(**kw):
    base = dict(tenant_id="t1", user_id="u1", roles=frozenset({"clerk"}), permissions=frozenset({"rules:read", "rules:calculate", "rules:verify"}),
                store_ids=frozenset({"s1"}), run_as=None, run_id="run_1", business={"store_id": "s1", "period": "2026-10"})
    base.update(kw)
    return Caller(**base)


def test_read_config_picks_the_version_effective_on_as_of_and_hides_detail():
    svc = service()
    old = svc.get_rule_config(clerk(), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 9, 30)))
    new = svc.get_rule_config(clerk(), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 10, 1)))
    assert (old["version"], new["version"]) == (1, 2)                                  # 起含止不含；草稿不生效
    assert set(new["content"]) == {"kind", "inputs"}
    assert "tiers" in new["hidden_fields"] and "tiers" not in new["content"]            # 无明细权限：看不到阶梯
    detail = svc.get_rule_config(clerk(permissions=frozenset({"rules:read", "rules:read_detail"})), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 10, 2), include=["summary", "tiers"]))
    assert detail["content"]["tiers"] and detail["hidden_fields"] == []
    finance = svc.get_rule_config(clerk(roles=frozenset({"finance"})), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 10, 2), include=["tiers"]))
    assert "tiers" in finance["content"]                                               # 按字段组声明的角色可见


def test_tenant_store_and_permission_filtering_are_done_by_the_program():
    svc = service()
    with pytest.raises(ConfigError) as err:
        svc.get_rule_config(clerk(), ReadConfigParams(rule_set_key="pricing.member_discount", as_of=date(2026, 10, 2)))
    assert err.value.code == "NO_RULE"                                                  # 门店范围不覆盖
    ok = svc.get_rule_config(clerk(store_ids=frozenset({"s9"}), business={"store_id": "s9"}), ReadConfigParams(rule_set_key="pricing.member_discount", as_of=date(2026, 10, 2)))
    assert ok["scope"] == "pricing.member_discount"
    t2 = svc.get_rule_config(clerk(tenant_id="t2"), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 10, 2)))
    assert t2["version"] == 7                                                           # 租户隔离：t1 看不到 t2 的，反之亦然
    with pytest.raises(ConfigError) as err:
        svc.get_rule_config(clerk(permissions=frozenset()), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 10, 2)))
    assert err.value.code == "FORBIDDEN"


def test_tool_parameters_cannot_carry_identity():
    assert "user_id" not in CalculateParams.model_fields and "tenant_id" not in CalculateParams.model_fields
    with pytest.raises(Exception):
        CalculateParams(rule_set_key="performance.commission", as_of=date(2026, 10, 2), inputs={"sales_cents": 1}, tenant_id="t2")   # extra=forbid


def test_calculate_snapshot_carries_version_context_and_is_audited():
    svc = service()
    snap = svc.calculate(clerk(run_as="auto_bot"), CalculateParams(rule_set_key="performance.commission", as_of=date(2026, 10, 15), inputs={"sales_cents": 2_000_000}))
    assert snap["version"] == 2 and snap["outputs"] == {"amount_cents": 40_000 + 50_000} and snap["context"]["store_id"] == "s1"
    assert snap["content_sha256"] and snap["engine_version"]
    last = svc.records[-1]
    assert (last["action"], last["run_as"], last["run_id"], last["version"], last["ok"]) == ("calculate", "auto_bot", "run_1", 2, True)
    with pytest.raises(ConfigError):
        svc.calculate(clerk(), CalculateParams(rule_set_key="performance.commission", as_of=date(2026, 10, 15), inputs={"sales_cents": -1}))
    assert svc.records[-1]["ok"] is False


def test_compare_with_actual_reports_differences_and_unexplained_items():
    svc = service()
    snap = svc.calculate(clerk(), CalculateParams(rule_set_key="performance.commission", as_of=date(2026, 10, 15), inputs={"sales_cents": 2_000_000}))
    ok = svc.compare_with_actual(clerk(), CompareParams(computation_id=snap["computation_id"], actual={"amount_cents": 90_000}))
    assert ok["match"] is True
    bad = svc.compare_with_actual(clerk(), CompareParams(computation_id=snap["computation_id"], actual={"amount_cents": 95_000, "bonus_cents": 100}))
    assert bad["match"] is False and bad["diffs"][0]["difference"] == -5000 and bad["diffs"][0]["ratio"] == round(-5000 / 95000, 6)
    assert bad["unexplained"] == [{"field": "bonus_cents", "actual": 100}]
    with pytest.raises(ConfigError) as err:
        svc.compare_with_actual(clerk(permissions=frozenset({"rules:calculate"})), CompareParams(computation_id=snap["computation_id"], actual={"amount_cents": 1}))
    assert err.value.code == "FORBIDDEN"
    with pytest.raises(ConfigError) as err:                                                  # 他租户的计算记录看不到
        svc.compare_with_actual(clerk(tenant_id="t2"), CompareParams(computation_id=snap["computation_id"], actual={"amount_cents": 1}))
    assert err.value.code in ("NO_COMPUTATION", "FORBIDDEN")


def test_dry_run_is_not_stored_and_pin_version_keeps_the_run_on_one_version():
    svc = service()
    params = dict(rule_set_key="performance.commission", as_of=date(2026, 10, 15), inputs={"sales_cents": 2_000_000})
    dry = svc.calculate(clerk(), CalculateParams(**params, mode="dry_run"))
    assert (clerk().tenant_id, dry["computation_id"]) not in svc.snapshots and dry["computed_at"]
    pinned = svc.calculate(clerk(), CalculateParams(**params, pin_version=1))
    assert pinned["config_version"] == 1 and pinned["outputs"] != dry["outputs"] and pinned["superseded_during_run"] is True   # 续跑固定旧版本，不被新版本带走，并标注
    with pytest.raises(ConfigError):
        svc.calculate(clerk(), CalculateParams(**params, pin_version=99))


def test_get_rule_config_returns_console_fields_and_masks_by_include():
    svc = service()
    view = svc.get_rule_config(clerk(), ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 10, 2), include=["summary", "tiers"]))
    assert view["version_hash"] == view["content_sha256"] and view["etag"].startswith("2-") and view["ttl_s"] == 60
    assert {"field": "tiers", "reason": "no_permission"} in view["masked_fields"] and view["context"]["store_id"] == "s1"


def test_overlapping_equal_rules_are_a_config_error_and_priority_resolves_it():
    repo = DictRepository()
    repo.add("t1", ver(COMMISSION, version=1, effective_from=date(2026, 1, 1)))
    repo.add("t1", ver(WHOLE, version=1, effective_from=date(2026, 1, 1)))
    svc = RuleConfigService(repo)
    p = ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 5, 1))
    with pytest.raises(ConfigError) as err:
        svc.get_rule_config(clerk(), p)
    assert err.value.code == "RULE_AMBIGUOUS"
    repo.add("t1", replace(ver(WHOLE, version=1, effective_from=date(2026, 1, 1)), priority=5))
    assert svc.get_rule_config(clerk(), p)["content"]["kind"] == "tiered"


def test_gray_rollout_limits_the_new_version_to_listed_stores():
    repo = DictRepository()
    repo.add("t1", ver(COMMISSION, version=1, effective_from=date(2026, 1, 1)))
    repo.add("t1", ver(WHOLE, version=2, effective_from=date(2026, 1, 1), rollout={"stores": ["s2"]}))
    svc = RuleConfigService(repo)
    p = ReadConfigParams(rule_set_key="performance.commission", as_of=date(2026, 5, 1))
    assert svc.get_rule_config(clerk(), p)["version"] == 1
    assert svc.get_rule_config(clerk(business={"store_id": "s2"}), p)["version"] == 2


def test_expression_errors_surface_as_calc_errors_not_exceptions_in_the_model():
    bad = ver({**FORMULA, "steps": [{"name": "discounted", "expr": "amount_cents / member_rate"}], "output": "discounted"})
    with pytest.raises(ExprError):
        calculate(bad, {"amount_cents": 100, "member_rate": "0"}, date(2026, 10, 1))
    assert run_golden(bad, [{"name": "除零", "inputs": {"amount_cents": 100, "member_rate": "0"}, "expected": {"amount_cents": 0}}])[0]["actual"]["error"]
