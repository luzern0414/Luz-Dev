"""流程编排：DSL 校验、拓扑执行、死路消除、重试 / 超时 / 降级、中断恢复、循环、检查点、草稿 / 发布 / 回滚与权限分离。"""
from __future__ import annotations

import copy
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from agent_workflow import (CEILINGS, ExecEnv, Forbidden, InMemoryCheckpointStore, NodeError, PublishRefused, ResumeError, RunContext,
                            ToolInfo, WorkflowEngine, WorkflowRepository, export_schema, lint, validate)
from agent_workflow.checkpoint import dumps, loads


def node(id_, type_, **kw):
    return {"id": id_, "type": type_, **kw}


def edge(src, dst, handle="out", id_=None):
    return {"id": id_ or f"e_{src}_{dst}_{handle}", "source": src, "target": dst, "source_handle": handle}


def wf(nodes, edges, variables=None, wid="demo_flow"):
    return {"workflow_id": wid, "name": "演示", "variables": variables or [], "nodes": nodes, "edges": edges}


class Catalog:
    TOOLS = {
        "get_order": ToolInfo("read", {"order_id": "string"}, frozenset({"order_id"}), {"amount": "number", "status": "string"}),
        "refund_order": ToolInfo("write_high", {"order_id": "string", "amount": "number"}, frozenset({"order_id"}), {"refund_id": "string"}),
    }

    def tool(self, name):
        return self.TOOLS.get(name)


def basic():
    return wf(
        [node("start", "start"), node("o", "tool", config={"tool": "get_order"}, inputs={"order_id": "{{start.order_id}}"}),
         node("end", "end", inputs={"amount": "{{o.amount}}"})],
        [edge("start", "o"), edge("o", "end")], [{"name": "order_id", "type": "string"}])


def branching():
    return wf(
        [node("start", "start"), node("o", "tool", config={"tool": "get_order"}, inputs={"order_id": "{{start.order_id}}"}),
         node("c", "condition", config={"cases": [{"handle": "big", "when": "o.amount > 100"}]}),
         node("ok", "approval", config={"action": "refund_order", "ttl_s": 600}, inputs={"summary": "退款"}),
         node("small", "code", config={"expression": "o.amount * 2"}),
         node("end", "end", inputs={"r": "{{small.result}}"}), node("end2", "end", inputs={"approved": "{{ok.approved}}"}),
         node("end3", "end", inputs={"timed_out": "{{ok.timed_out}}"})],
        [edge("start", "o"), edge("o", "c"), edge("c", "ok", "big"), edge("c", "small", "else"), edge("small", "end"), edge("ok", "end2"),
         edge("ok", "end3", "timeout")],
        [{"name": "order_id", "type": "string"}])


def ctx(run_id="r1"):
    return RunContext(run_id, "t1", "u1", "clerk", ("s1",), None, "trace1")


def engine(**kw):
    amounts = kw.pop("amounts", {"A": Decimal("50"), "B": Decimal("500")})

    def get_order(n, inputs, c, env):
        return {"amount": amounts[inputs["order_id"]], "status": "paid"}

    executors = {"tool": get_order, **kw.pop("executors", {})}
    return WorkflowEngine(executors, sleep=lambda s: None, rand=lambda: 1.0, **kw)


# ------------------------------------------------------------------ 校验

def codes(issues):
    return {i.code for i in issues}


def test_valid_workflow_passes_and_schema_exports():
    assert validate(basic(), Catalog()) == []
    schema = export_schema()
    assert schema["properties"]["nodes"]["minItems"] == 2 and "Workflow" in schema.get("title", "Workflow")


def test_graph_shape_errors():
    d = basic()
    d["nodes"].append(node("lonely", "code", config={"expression": "1"}))
    assert {"WF005"} <= codes(validate(d, Catalog()))
    d = basic()
    d["edges"].append(edge("end", "o", id_="e_back"))
    assert {"WF006", "WF004"} <= codes(validate(d, Catalog()))
    d = basic()
    d["nodes"].append(node("o", "code", config={"expression": "1"}))
    assert "WF002" in codes(validate(d, Catalog()))
    d = basic()
    d["edges"][0]["target"] = "ghost"
    assert "WF003" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"] = [n for n in d["nodes"] if n["type"] != "end"]
    d["edges"] = d["edges"][:1]
    assert "WF004" in codes(validate(d, Catalog()))


def test_reference_rules():
    d = basic()
    d["nodes"][2]["inputs"] = {"amount": "{{ghost.amount}}"}
    assert "WF008" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][1]["inputs"] = {"order_id": "{{end.amount}}"}            # 引用下游
    assert "WF008" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][2]["inputs"] = {"amount": "{{o.nope}}"}
    assert "WF008" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][1]["inputs"] = {"order_id": "{{start.amount}}"}
    d["variables"].append({"name": "amount", "type": "number"})
    assert "WF009" in codes(validate(d, Catalog()))                       # number 填给 string 参数


def test_identity_fields_and_ceilings_and_unknown_config():
    d = basic()
    d["nodes"][1]["inputs"]["user_id"] = "u9"
    assert "WF012" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][1]["inputs"]["order_id"] = "{{ctx.user_id}}"
    assert "WF012" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][1]["timeout_s"] = CEILINGS["timeout_s"] + 1
    assert "WF014" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][1]["config"]["permissions"] = ["admin"]
    assert "WF012" in codes(validate(d, Catalog()))
    d = basic()
    d["nodes"][1]["config"] = {"tool": "unknown_tool"}
    assert "WF007" in codes(validate(d, Catalog()))


def test_condition_needs_else_and_valid_expression():
    d = branching()
    d["edges"] = [e for e in d["edges"] if e["source_handle"] != "else"]
    d["edges"].append(edge("c", "small", "other"))
    assert "WF010" in codes(validate(d, Catalog()))
    d = branching()
    d["nodes"][2]["config"]["cases"][0]["when"] = "o.amount ** 2 > 1"
    assert "WF013" in codes(validate(d, Catalog()))
    d = branching()
    d["nodes"][2]["config"]["cases"][0]["when"] = "ghost.amount > 1"
    assert "WF008" in codes(validate(d, Catalog()))


def test_write_high_tool_must_follow_an_approval_node():
    d = wf([node("start", "start"), node("r", "tool", config={"tool": "refund_order"}, inputs={"order_id": "o1"}), node("end", "end")],
           [edge("start", "r"), edge("r", "end")])
    assert "WF015" in codes(validate(d, Catalog()))
    d = wf([node("start", "start"), node("a", "approval", config={"action": "refund_order", "ttl_s": 600}),
            node("r", "tool", config={"tool": "refund_order"}, inputs={"order_id": "o1"}), node("end", "end"), node("t_end", "end")],
           [edge("start", "a"), edge("a", "r"), edge("r", "end"), edge("a", "t_end", "timeout")])
    assert validate(d, Catalog()) == []
    d["edges"].append(edge("start", "r", id_="e_skip"))                    # 多一条绕过审批的路
    assert "WF015" in codes(validate(d, Catalog()))


def test_loop_body_is_validated_and_approval_inside_loop_rejected():
    body = {"nodes": [node("start", "start"), node("a", "approval", config={"action": "x", "ttl_s": 60}), node("end", "end"), node("t", "end")],
            "edges": [edge("start", "a"), edge("a", "end"), edge("a", "t", "timeout")]}
    d = wf([node("start", "start"), node("l", "loop", config={"items": [1, 2], "max_iterations": 5, "body": body}), node("end", "end")],
           [edge("start", "l"), edge("l", "end")])
    assert "WF016" in codes(validate(d))
    d["nodes"][1]["config"]["max_iterations"] = 1000
    assert "WF014" in codes(validate(d))


# ------------------------------------------------------------------ 执行

def test_linear_run_returns_outputs_trace_and_checkpoints():
    eng = engine()
    result = eng.start(basic(), {"order_id": "A"}, ctx())
    assert result.status == "succeeded" and result.outputs == {"amount": Decimal("50")}
    assert [t["node"] for t in result.trace] == ["o", "end"] and all(t["status"] == "ok" for t in result.trace)
    assert eng.store.writes >= 3
    assert eng.store.load("r1")["status"] == "succeeded"


def test_missing_required_input_fails_before_running():
    result = engine().start(basic(), {}, ctx())
    assert result.status == "failed" and result.error["code"] == "INPUT_INVALID"


def test_condition_skips_the_other_branch():
    ran = []
    eng = engine(executors={"tool": lambda n, i, c, e: ran.append(n.id) or {"amount": Decimal("50"), "status": "paid"}})
    result = eng.start(branching(), {"order_id": "A"}, ctx())
    assert result.status == "succeeded" and result.outputs == {"r": Decimal("100")}
    state = eng.store.load("r1")
    assert state["node_status"]["ok"] == "skipped" and state["node_status"]["end2"] == "skipped"


def test_approval_interrupts_then_resumes_once():
    d = branching()
    eng = engine()
    first = eng.start(d, {"order_id": "B"}, ctx())
    assert first.status == "waiting_human" and first.pending["payload"]["action"] == "refund_order"
    approval_id = first.pending["payload"]["approval_id"]
    with pytest.raises(ResumeError) as bad:
        eng.resume(d, "r1", {"approval_id": "a_other", "approved": True}, ctx())
    assert bad.value.code == "APPROVAL_MISMATCH"
    done = eng.resume(d, "r1", {"approval_id": approval_id, "approved": True, "comment": "同意"}, ctx())
    assert done.status == "succeeded" and done.outputs == {"approved": True}
    again = eng.resume(d, "r1", {"approval_id": approval_id, "approved": True}, ctx())
    assert again.duplicate and again.outputs == {"approved": True}          # 重复提交不重新执行


def test_resume_rejects_expired_changed_definition_and_bad_payload():
    d = branching()
    now = [datetime(2026, 11, 2, tzinfo=timezone.utc)]
    eng = engine(clock=lambda: now[0])
    first = eng.start(d, {"order_id": "B"}, ctx())
    aid = first.pending["payload"]["approval_id"]
    changed = copy.deepcopy(d)
    changed["name"] = "改过"
    with pytest.raises(ResumeError) as err:
        eng.resume(changed, "r1", {"approval_id": aid, "approved": True}, ctx())
    assert err.value.code == "DEFINITION_CHANGED"
    with pytest.raises(ResumeError) as err:
        eng.resume(d, "r1", {"approval_id": aid, "approved": "yes"}, ctx())
    assert err.value.code == "RESUME_INVALID"
    now[0] += timedelta(seconds=601)
    expired = eng.resume(d, "r1", {"approval_id": aid, "approved": True}, ctx())
    assert expired.status == "succeeded" and expired.outputs == {"timed_out": True}          # 接了超时去向：走超时分支，不当作失败
    legacy = copy.deepcopy(d)                                                                  # 没接超时去向的旧定义（发布时 WF018 会拒绝）
    legacy["nodes"] = [n for n in legacy["nodes"] if n["id"] != "end3"]
    legacy["edges"] = [e for e in legacy["edges"] if e["source_handle"] != "timeout"]
    eng2 = engine(clock=lambda: now[0] - timedelta(seconds=700))
    first2 = eng2.start(legacy, {"order_id": "B"}, ctx("r2"))
    eng2.clock = lambda: now[0]
    failed = eng2.resume(legacy, "r2", {"approval_id": first2.pending["payload"]["approval_id"], "approved": True}, ctx("r2"))
    assert failed.status == "failed" and failed.error["code"] == "APPROVAL_EXPIRED"


def test_retry_only_retryable_errors_with_bounded_attempts():
    calls = []

    def flaky(n, i, c, e):
        calls.append(e.attempt)
        if e.attempt < 3:
            raise NodeError("UPSTREAM_5XX", "boom", retryable=True)
        return {"amount": Decimal("1"), "status": "paid"}

    d = basic()
    d["nodes"][1]["retry"] = {"max": 2, "backoff_s": 0.1}
    assert engine(executors={"tool": flaky}).start(d, {"order_id": "A"}, ctx()).status == "succeeded"
    assert calls == [1, 2, 3]
    calls.clear()
    d["nodes"][1]["retry"] = {"max": 1}
    result = engine(executors={"tool": flaky}).start(d, {"order_id": "A"}, ctx())
    assert result.status == "failed" and calls == [1, 2]
    calls.clear()

    def fatal(n, i, c, e):
        calls.append(1)
        raise NodeError("INVALID_ARGS", "bad", retryable=False)

    d["nodes"][1]["retry"] = {"max": 3}
    assert engine(executors={"tool": fatal}).start(d, {"order_id": "A"}, ctx()).status == "failed"
    assert calls == [1]


def test_error_policies_continue_fallback_branch():
    def broken(n, i, c, e):
        raise NodeError("X", "no")

    d = basic()
    d["nodes"][1]["on_error"] = "fallback"
    d["nodes"][1]["fallback"] = {"amount": Decimal("0"), "status": "unknown"}
    assert engine(executors={"tool": broken}).start(d, {"order_id": "A"}, ctx()).outputs == {"amount": Decimal("0")}
    d["nodes"][1]["on_error"] = "branch"
    d["nodes"].append(node("handler", "end", inputs={"err": "{{o.error}}"}))
    d["edges"].append(edge("o", "handler", "error"))
    out = engine(executors={"tool": broken}).start(d, {"order_id": "A"}, ctx())
    assert out.status == "succeeded" and out.outputs["err"]["code"] == "X"


def test_node_timeout_is_reported_and_retryable():
    def slow(n, i, c, e):
        time.sleep(0.3)
        return {"amount": Decimal("1")}

    d = basic()
    d["nodes"][1]["timeout_s"] = 0.05
    result = engine(executors={"tool": slow}).start(d, {"order_id": "A"}, ctx())
    assert result.status == "failed" and result.error["code"] == "NODE_TIMEOUT"


def test_parallel_fan_out_and_join():
    d = wf([node("start", "start"), node("p", "parallel", config={"max_concurrency": 2}),
            node("a", "code", config={"expression": "1 + 1"}), node("b", "code", config={"expression": "2 + 2"}),
            node("j", "join"), node("end", "end", inputs={"a": "{{a.result}}", "b": "{{b.result}}"})],
           [edge("start", "p"), edge("p", "a"), edge("p", "b"), edge("a", "j"), edge("b", "j"), edge("j", "end")])
    assert validate(d) == []
    result = engine().start(d, {}, ctx())
    assert result.status == "succeeded" and result.outputs == {"a": Decimal(2), "b": Decimal(4)}


def test_loop_runs_body_per_item_and_stops_over_the_limit():
    body = {"nodes": [node("start", "start"), node("calc", "code", config={"expression": "start.item * 10"}), node("end", "end", inputs={"v": "{{calc.result}}"})],
            "edges": [edge("start", "calc"), edge("calc", "end")]}
    d = wf([node("start", "start"), node("l", "loop", config={"items": "{{start.nums}}", "max_iterations": 3, "body": body, "collect": "v"}),
            node("end", "end", inputs={"all": "{{l.results}}"})], [edge("start", "l"), edge("l", "end")], [{"name": "nums", "type": "array"}])
    assert validate(d) == []
    ok = engine().start(d, {"nums": [1, 2, 3]}, ctx())
    assert ok.outputs == {"all": [Decimal(10), Decimal(20), Decimal(30)]}
    over = engine().start(d, {"nums": [1, 2, 3, 4]}, ctx("r2"))
    assert over.status == "failed" and over.error["code"] == "LOOP_LIMIT"


def test_step_and_token_limits_stop_the_run():
    assert engine(max_steps=1).start(basic(), {"order_id": "A"}, ctx()).error["code"] == "STEP_LIMIT"

    def heavy(n, i, c, e):
        return {"amount": Decimal("1"), "_usage": {"tokens": 900}}

    assert engine(executors={"tool": heavy}, max_tokens=500).start(basic(), {"order_id": "A"}, ctx()).error["code"] == "TOKEN_LIMIT"


def test_cancel_stops_before_the_next_node():
    result = engine().start(basic(), {"order_id": "A"}, ctx(), should_cancel=lambda: True)
    assert result.status == "cancelled"


def test_identity_comes_from_context_not_from_the_definition():
    seen = {}

    def spy(n, i, c, e):
        seen.update(user=c.user_id, tenant=c.tenant_id, key=e.idempotency_key)
        return {"amount": Decimal("1")}

    engine(executors={"tool": spy}).start(basic(), {"order_id": "A"}, ctx())
    first_key = seen["key"]
    assert seen["user"] == "u1" and seen["tenant"] == "t1"
    engine(executors={"tool": spy}).start(basic(), {"order_id": "A"}, ctx())
    assert seen["key"] == first_key                                         # 同一运行同一节点同一幂等键


def test_checkpoint_roundtrip_keeps_decimal():
    state = {"a": Decimal("1.10"), "b": [{"c": Decimal("0.001")}]}
    assert loads(dumps(state)) == state and isinstance(loads(dumps(state))["a"], Decimal)
    store = InMemoryCheckpointStore()
    store.save("x", state)
    assert store.load("x")["a"] == Decimal("1.10") and store.load("missing") is None


def test_sub_workflow_depth_and_result():
    child = basic()
    d = wf([node("start", "start"), node("s", "sub_workflow", config={"workflow_id": "basic_flow", "version": 1}, inputs={"order_id": "A"}),
            node("end", "end", inputs={"amount": "{{s.amount}}"})], [edge("start", "s"), edge("s", "end")])
    eng = engine(resolve_workflow=lambda wid, v: child)
    assert eng.start(d, {}, ctx()).outputs == {"amount": Decimal("50")}
    deep = RunContext("r9", "t1", "u1", depth=3)
    assert engine(resolve_workflow=lambda wid, v: child).start(d, {}, deep).error["code"] == "SUB_DEPTH"


# ------------------------------------------------------------------ 草稿 / 发布 / 回滚 / 权限

def test_repository_publish_rollback_and_permission_split():
    repo = WorkflowRepository(Catalog())
    editor, publisher, runner = {"workflow:edit"}, {"workflow:publish"}, {"workflow:run"}
    draft = basic()
    assert repo.save_draft("t1", "alice", editor, draft) == []
    with pytest.raises(Forbidden):
        repo.publish("t1", "demo_flow", "alice", editor)                    # 编辑者不能发布
    with pytest.raises(Forbidden):
        repo.save_draft("t1", "bob", publisher, draft)                      # 发布者不能改草稿
    v1 = repo.publish("t1", "demo_flow", "bob", publisher, "首版")
    with pytest.raises(Forbidden):
        repo.get_published("t1", "demo_flow", editor)
    got = repo.get_published("t1", "demo_flow", runner)
    got.definition["name"] = "被改"
    assert repo.get_published("t1", "demo_flow", runner).definition["name"] == "演示"       # 已发布版本不可变
    broken = basic()
    broken["nodes"][2]["inputs"] = {"amount": "{{ghost.x}}"}
    assert repo.save_draft("t1", "alice", editor, broken)                   # 草稿带问题可保存
    with pytest.raises(PublishRefused):
        repo.publish("t1", "demo_flow", "bob", publisher)                   # 有问题不能发布
    fixed = basic()
    fixed["name"] = "第二版"
    repo.save_draft("t1", "alice", editor, fixed)
    v2 = repo.publish("t1", "demo_flow", "bob", publisher)
    back = repo.rollback("t1", "demo_flow", 1, "bob", publisher)
    assert (v1.version, v2.version, back.version, back.rolled_back_from) == (1, 2, 3, 1)
    assert repo.get_published("t1", "demo_flow", runner).definition["name"] == "演示"
    assert repo.get_published("t1", "demo_flow", runner, version=2).definition["name"] == "第二版"
    assert repo.versions("t1", "demo_flow") == [1, 2, 3] and [a["action"] for a in repo.audit][-1] == "rollback"
    assert repo.versions("t2", "demo_flow") == []                           # 租户隔离


def test_last_editor_cannot_publish_own_draft():
    repo = WorkflowRepository(Catalog())
    repo.save_draft("t1", "alice", {"workflow:edit", "workflow:publish"}, basic())
    with pytest.raises(Forbidden):
        repo.publish("t1", "demo_flow", "alice", {"workflow:edit", "workflow:publish"})
    assert repo.publish("t1", "demo_flow", "bob", {"workflow:publish"}).version == 1
    relaxed = WorkflowRepository(Catalog(), separate_duties=False)
    relaxed.save_draft("t1", "alice", {"workflow:edit"}, basic())
    assert relaxed.publish("t1", "demo_flow", "alice", {"workflow:publish"}).version == 1


def test_publish_gate_blocks_when_evaluation_fails():
    repo = WorkflowRepository(Catalog(), publish_gate=lambda d: ["评测集通过率 0.82 低于 0.90"])
    repo.save_draft("t1", "alice", {"workflow:edit"}, basic())
    with pytest.raises(PublishRefused) as err:
        repo.publish("t1", "demo_flow", "bob", {"workflow:publish"})
    assert "评测集" in str(err.value)


# ------------------------------------------------------------------ 与 Luz-System 配置台存储形态对口

CONSOLE_FORM = {
    "schema_version": "1", "workflow_id": "WF-0007", "name": "提成核算", "version": 12, "status": "published", "content_hash": "sha256:abc",
    "settings": {"max_steps": 40, "max_duration_s": 300, "max_cost_cents": 200, "loop_max_iterations": 20, "concurrency": 4},
    "variables": {"env": [{"key": "tz", "type": "string", "value": "Asia/Shanghai", "secret": False}], "conversation": [{"key": "period", "type": "string"}]},
    "nodes": [
        {"id": "n_start", "type": "start", "title": "开始", "position": {"x": 0, "y": 0}, "outputs": [{"name": "order_id", "type": "string"}]},
        {"id": "n_order", "type": "tool", "title": "读取订单", "position": {"x": 260, "y": 0},
         "config": {"tool": "get_order", "args": {"order_id": {"ref": "n_start.order_id"}}},
         "inputs": [], "outputs": [{"name": "amount", "type": "number", "schema": "order.v1"}],
         "on_error": {"mode": "branch", "retry": {"max": 2, "backoff_ms": 500, "jitter": True}}, "timeout_s": 5, "guardrails": [], "run_as": "inherit"},
        {"id": "n_end", "type": "end", "outputs": [], "inputs": [{"name": "amount", "type": "number", "ref": "n_order.amount"}]},
        {"id": "n_err", "type": "end", "inputs": [{"name": "error", "type": "object", "ref": "n_order.error"}]},
    ],
    "edges": [
        {"id": "e1", "source": "n_start", "source_handle": "out", "target": "n_order", "target_handle": "in", "condition": None},
        {"id": "e2", "source": "n_order", "source_handle": "out", "target": "n_end", "target_handle": "in", "condition": None},
        {"id": "e3", "source": "n_order", "source_handle": "error", "target": "n_err", "target_handle": "in", "condition": None},
    ],
    "meta": {"created_by": "u_12", "parent_version": 11},
}


def test_console_storage_form_is_accepted_validated_and_runs():
    d = copy.deepcopy(CONSOLE_FORM)
    issues = validate(d, Catalog())
    assert issues == [], issues
    out = engine().start(d, {"order_id": "A"}, ctx())
    assert out.status == "succeeded" and out.outputs == {"amount": Decimal("50")}
    # 工具报错 → on_error=branch 走 error 出线；重试次数来自 on_error.retry
    def broken(n, i, c, e):
        raise NodeError("UPSTREAM_5XX", "boom", retryable=True)
    failed = engine(executors={"tool": broken}).start(d, {"order_id": "A"}, ctx("r2"))
    assert failed.status == "succeeded" and "error" in failed.outputs and sum(1 for t in failed.trace if t["node"] == "n_order") == 3


def test_node_cannot_choose_another_identity_and_settings_are_capped():
    d = copy.deepcopy(CONSOLE_FORM)
    d["nodes"][1]["run_as"] = "svc_admin"
    assert "WF001" in codes(validate(d, Catalog()))
    d = copy.deepcopy(CONSOLE_FORM)
    d["settings"]["max_steps"] = 5000
    d["settings"]["loop_max_iterations"] = 101
    assert "WF014" in codes(validate(d, Catalog()))
    d = copy.deepcopy(CONSOLE_FORM)
    d["edges"][0]["condition"] = "x > 1"
    assert "WF012" in codes(validate(d, Catalog()))


def test_settings_cost_cap_and_step_cap_apply_at_run_time():
    d = copy.deepcopy(CONSOLE_FORM)
    d["settings"] = {"max_cost_cents": 100}

    def pricey(n, i, c, e):
        return {"amount": Decimal("1"), "_usage": {"cost_cents": 150}}

    assert engine(executors={"tool": pricey}).start(d, {"order_id": "A"}, ctx()).error["code"] == "COST_LIMIT"
    d["settings"] = {"max_steps": 1}
    assert engine().start(d, {"order_id": "A"}, ctx("r3")).error["code"] == "STEP_LIMIT"


def test_secrets_nesting_cycles_and_env_secret_values_are_rejected():
    d = copy.deepcopy(CONSOLE_FORM)
    d["nodes"][1]["config"]["tool"] = "get_order"
    d["nodes"][1]["inputs"] = {"order_id": "sk-abcdefghijklmnopqrstuvwxyz0123456789"}
    assert "WF019" in codes(validate(d, Catalog()))
    d = copy.deepcopy(CONSOLE_FORM)
    d["variables"]["env"].append({"key": "api_key", "type": "string", "value": "hunter2", "secret": True})
    assert "WF019" in codes(validate(d, Catalog()))
    inner = {"nodes": [node("start", "start"), node("l2", "loop", config={"items": [], "max_iterations": 1, "body": {"nodes": [], "edges": []}}), node("end", "end")],
             "edges": [edge("start", "l2"), edge("l2", "end")]}
    d = wf([node("start", "start"), node("l", "loop", config={"items": [1], "max_iterations": 2, "body": inner}), node("end", "end")], [edge("start", "l"), edge("l", "end")])
    assert "WF017" in codes(validate(d))
    sub = wf([node("start", "start"), node("s", "sub_workflow", config={"workflow_id": "other_flow", "version": 1}), node("end", "end")],
             [edge("start", "s"), edge("s", "end")], wid="demo_flow")
    assert "WF020" in codes(validate(sub, references={"other_flow": {"demo_flow"}}))
    assert "WF020" not in codes(validate(sub, references={"other_flow": set()}))


def test_lint_warns_without_blocking_publication():
    warnings = lint(basic())
    assert {"WL001", "WL002", "WL003"} <= {w.code for w in warnings}
    d = basic()
    d["nodes"][1].update(timeout_s=5, retry={"max": 1})
    assert {w.code for w in lint(d, has_eval_dataset=True)} == set()


def test_assign_writes_only_declared_conversation_variables_and_schedule_can_be_the_entry():
    d = wf([node("start", "start"), node("a", "assign", config={"target": "period", "value": "2026-10"}), node("end", "end", inputs={"v": "{{a.value}}"})],
           [edge("start", "a"), edge("a", "end")])
    d["conversation"] = [{"key": "period", "type": "string"}]
    assert validate(d) == []
    eng = engine()
    assert eng.start(d, {}, ctx()).outputs == {"v": "2026-10"} and eng.store.load("r1")["conversation"] == {"period": "2026-10"}
    d["conversation"] = []
    assert "WF012" in codes(validate(d))
    entry = wf([node("sched", "schedule", config={"schedule_id": "SCH-0012"}), node("c", "code", config={"expression": "1 + 1"}), node("end", "end", inputs={"v": "{{c.result}}"})],
               [edge("sched", "c"), edge("c", "end")])
    assert validate(entry) == []
    assert engine().start(entry, {}, ctx("r5")).outputs == {"v": Decimal(2)}
