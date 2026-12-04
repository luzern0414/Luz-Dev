"""流程执行器（workflow-engine.md §5–§6）：拓扑调度 + 死路消除，变量池，节点超时 / 重试 / 降级，检查点，中断恢复。

程序控制运行：节点能不能执行、执行几次、重试几次、何时停止都由本模块与平台上限决定，流程配置只能在上限内调参数。
身份（租户、用户、角色、run_as）来自 `RunContext`，由调用方按令牌注入，节点配置与输入里写不进去。
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import time
import uuid
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from agent_core.safe_expr import ExprError, evaluate

from .checkpoint import CheckpointStore, InMemoryCheckpointStore
from .dsl import DEFAULT_HANDLE, Edge, Node, Workflow
from .validate import CEILINGS, CTX_ALLOWED

_REF = re.compile(r"\{\{\s*([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]*)\s*\}\}")
_NS = uuid.UUID("6f1c1a0e-5b7e-4c1d-9a55-0c2f3d7a9b10")
DEFAULT_MAX_STEPS = 200
DEFAULT_MAX_TOKENS = 20000


class NodeError(Exception):
    def __init__(self, code: str, message: str = "", retryable: bool = False):
        super().__init__(message or code)
        self.code, self.message, self.retryable = code, message or code, retryable


class Interrupt(Exception):
    """节点要等人处理：引擎保存检查点后返回 waiting_human，由 resume 继续。payload 会给到审批 / 预警界面。"""

    def __init__(self, payload: dict[str, Any]):
        super().__init__("interrupt")
        self.payload = payload


class ResumeError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class RunContext:
    """程序注入的运行上下文：只读，节点配置不能改。"""
    run_id: str
    tenant_id: str
    user_id: str
    role: str = ""
    store_ids: tuple[str, ...] = ()
    run_as: str | None = None
    trace_id: str = ""
    depth: int = 0
    locale: str = "zh-CN"

    def public(self, now: str) -> dict[str, Any]:
        """流程里 `{{ctx.*}}` 能读到的部分（不含身份字段）。"""
        data = {"run_id": self.run_id, "now": now, "store_id": self.store_ids[0] if self.store_ids else "", "locale": self.locale}
        return {k: v for k, v in data.items() if k in CTX_ALLOWED}


@dataclass
class ExecEnv:
    idempotency_key: str
    attempt: int
    loop: dict[str, Any] | None = None


Executor = Callable[[Node, dict[str, Any], RunContext, ExecEnv], dict[str, Any]]


@dataclass
class RunResult:
    run_id: str
    status: str                      # succeeded / failed / waiting_human / cancelled
    outputs: dict[str, Any] = field(default_factory=dict)
    error: dict[str, Any] | None = None
    pending: dict[str, Any] | None = None
    trace: list[dict[str, Any]] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)
    duplicate: bool = False


def definition_hash(definition: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(definition, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


class _Halt(Exception):
    def __init__(self, status: str, error: dict[str, Any] | None = None, pending: dict[str, Any] | None = None):
        super().__init__(status)
        self.status, self.error, self.pending = status, error, pending


class WorkflowEngine:
    def __init__(self, executors: Mapping[str, Executor] | None = None, store: CheckpointStore | None = None, *,
                 sleep: Callable[[float], None] = time.sleep, rand: Callable[[], float] = random.random,
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc), max_workers: int = 4,
                 max_steps: int = DEFAULT_MAX_STEPS, max_tokens: int = DEFAULT_MAX_TOKENS,
                 resolve_workflow: Callable[[str, int], dict[str, Any]] | None = None):
        self.executors: dict[str, Executor] = dict(executors or {})
        self.store = store or InMemoryCheckpointStore()
        self.sleep, self.rand, self.clock = sleep, rand, clock
        self.max_workers, self.max_steps, self.max_tokens = max_workers, max_steps, max_tokens
        self.resolve_workflow = resolve_workflow

    # ------------------------------------------------------------------ 对外接口
    def start(self, definition: dict[str, Any], inputs: dict[str, Any], ctx: RunContext,
              should_cancel: Callable[[], bool] = lambda: False) -> RunResult:
        wf = Workflow.model_validate(definition)
        missing = [v.name for v in wf.variables if v.required and v.name not in inputs]
        if missing:
            return RunResult(ctx.run_id, "failed", error={"code": "INPUT_INVALID", "message": f"缺少输入：{'、'.join(missing)}"})
        st = wf.settings
        limits = {"max_steps": min(self.max_steps, st.max_steps or self.max_steps),
                  "max_cost_cents": st.max_cost_cents, "max_duration_s": st.max_duration_s,
                  "loop_max_iterations": min(int(CEILINGS["max_iterations"]), st.loop_max_iterations or int(CEILINGS["max_iterations"]))}
        state = {"run_id": ctx.run_id, "status": "running", "def_hash": definition_hash(definition), "inputs": inputs,
                 "pool": {}, "node_status": {}, "edge_state": {}, "pending": None, "trace": [], "steps": 0, "tokens": 0,
                 "cost_cents": 0, "error": None, "outputs": {}, "limits": limits, "conversation": {}, "exec_s": 0.0}
        return self._drive(wf, state, ctx, should_cancel)

    def resume(self, definition: dict[str, Any], run_id: str, value: Any, ctx: RunContext,
               should_cancel: Callable[[], bool] = lambda: False) -> RunResult:
        state = self.store.load(run_id)
        if state is None:
            raise ResumeError("NOT_FOUND", "没有这次运行的检查点")
        if state["def_hash"] != definition_hash(definition):
            raise ResumeError("DEFINITION_CHANGED", "流程定义与中断时的版本不一致，不能续跑")
        if state["status"] != "waiting_human":                 # 重复提交：返回已有结果，不重新执行
            return self._result(state, duplicate=True)
        pending = state["pending"]
        if not isinstance(value, Mapping) or value.get("approval_id") != pending["payload"].get("approval_id"):
            raise ResumeError("APPROVAL_MISMATCH", "恢复值与待处理的审批不一致")
        expires = pending["payload"].get("expires_at")
        if expires and self.clock() > datetime.fromisoformat(expires.replace("Z", "+00:00")):
            wf_timeout = Workflow.model_validate(definition)
            if any(e.source == pending["node_id"] and e.source_handle == "timeout" for e in wf_timeout.edges):
                # 审批节点接了超时去向：按流程定义走超时分支，不当作失败
                state["pool"][pending["node_id"]] = {"approved": False, "comment": "", "timed_out": True}
                state["node_status"][pending["node_id"]] = "done"
                self._activate_edges(wf_timeout.edges, state, pending["node_id"], "timeout")
                state.update(status="running", pending=None)
                return self._drive(wf_timeout, state, ctx, should_cancel)
            state.update(status="failed", pending=None, error={"code": "APPROVAL_EXPIRED", "message": "审批已过期", "node": pending["node_id"]})
            self.store.save(run_id, state)
            return self._result(state)
        if not isinstance(value.get("approved"), bool):
            raise ResumeError("RESUME_INVALID", "approved 必须是布尔值")
        state["pool"][pending["node_id"]] = {"approved": value["approved"], "comment": str(value.get("comment", ""))[:200]}
        state["node_status"][pending["node_id"]] = "done"
        self._activate_edges(Workflow.model_validate(definition).edges, state, pending["node_id"], DEFAULT_HANDLE)
        state.update(status="running", pending=None)
        return self._drive(Workflow.model_validate(definition), state, ctx, should_cancel)

    # ------------------------------------------------------------------ 内部
    def _drive(self, wf: Workflow, state: dict[str, Any], ctx: RunContext, should_cancel: Callable[[], bool]) -> RunResult:
        state["seg_start"] = self.clock().isoformat()
        try:
            outputs = self._run_graph(wf.nodes, wf.edges, state, ctx, should_cancel, scope_start=state["inputs"], loop=None, top=True)
            state.update(status="succeeded", outputs=outputs)
        except _Halt as halt:
            state.update(status=halt.status, error=halt.error, pending=halt.pending)
        state["exec_s"] += (self.clock() - datetime.fromisoformat(state["seg_start"])).total_seconds()
        self.store.save(state["run_id"], state)
        return self._result(state)

    @staticmethod
    def _result(state: dict[str, Any], duplicate: bool = False) -> RunResult:
        return RunResult(state["run_id"], state["status"], state.get("outputs", {}), state.get("error"), state.get("pending"),
                         state.get("trace", []), {"steps": state["steps"], "tokens": state["tokens"], "cost_cents": state["cost_cents"]}, duplicate)

    def _run_graph(self, nodes: list[Node], edges: list[Edge], state: dict[str, Any], ctx: RunContext,
                   should_cancel: Callable[[], bool], *, scope_start: dict[str, Any], loop: dict[str, Any] | None, top: bool) -> dict[str, Any]:
        by_id = {n.id: n for n in nodes}
        incoming: dict[str, list[Edge]] = {n.id: [] for n in nodes}
        for e in edges:
            incoming[e.target].append(e)
        if top:
            node_status, edge_state, pool = state["node_status"], state["edge_state"], state["pool"]
        else:
            node_status, edge_state, pool = {}, {}, dict(state["pool"])
        start = next((n for n in nodes if n.type == "start"), None) or next(n for n in nodes if n.type == "schedule")
        if start.id not in node_status:
            pool[start.id] = dict(scope_start)
            node_status[start.id] = "done"
            self._activate_edges(edges, {"edge_state": edge_state}, start.id, DEFAULT_HANDLE)
        while True:
            if should_cancel():
                raise _Halt("cancelled", {"code": "CANCELLED", "message": "已取消"})
            cap_s = state["limits"].get("max_duration_s")
            if cap_s and top and state["exec_s"] + (self.clock() - datetime.fromisoformat(state["seg_start"])).total_seconds() > cap_s:
                raise _Halt("failed", {"code": "RUN_TIMEOUT", "message": f"执行时间超过 {cap_s} 秒（不含等待人工的时间）"})
            ready, progressed = [], False
            for n in nodes:
                if n.id in node_status:
                    continue
                states = [edge_state.get(e.id) for e in incoming[n.id]]
                if any(s is None for s in states) and not (n.type == "join" and n.config.get("mode") == "any" and any(s is True for s in states)):
                    continue
                if any(s is True for s in states):
                    ready.append(n)
                else:                                          # 所有入线都是死路：本节点跳过，出线也是死路
                    node_status[n.id] = "skipped"
                    for e in edges:
                        if e.source == n.id:
                            edge_state[e.id] = False
                    progressed = True
            if not ready:
                if progressed:
                    continue
                break
            parallel_ok = [n for n in ready if incoming[n.id] and all(by_id[e.source].type == "parallel" for e in incoming[n.id])]
            serial = [n for n in ready if n not in parallel_ok]
            results: dict[str, Any] = {}
            if len(parallel_ok) > 1:
                width = min(self.max_workers, int(CEILINGS["max_concurrency"]))
                with ThreadPoolExecutor(max_workers=width) as pool_exec:
                    futures = {n.id: pool_exec.submit(self._execute, n, pool, state, ctx, loop) for n in parallel_ok}
                    for n in parallel_ok:                       # 按 DSL 顺序取结果，保证确定性
                        results[n.id] = self._settle(futures[n.id])
            else:
                serial = ready if not parallel_ok else serial + parallel_ok
            for n in serial:
                results[n.id] = self._settle_call(lambda n=n: self._execute(n, pool, state, ctx, loop))
            for n in ready:
                status, out, handle = results[n.id]
                pool[n.id] = out
                node_status[n.id] = status
                self._activate_edges(edges, {"edge_state": edge_state}, n.id, handle)
                if top:
                    self.store.save(state["run_id"], {**state, "status": "running"})
        done_ends = [n for n in nodes if n.type == "end" and node_status.get(n.id) == "done"]
        if not done_ends:
            raise _Halt("failed", {"code": "NO_END_REACHED", "message": "没有走到任何结束节点"})
        return pool[done_ends[0].id]

    def _settle(self, future: Any) -> tuple[str, dict[str, Any], str]:
        return self._settle_call(future.result)

    @staticmethod
    def _settle_call(call: Callable[[], tuple[str, dict[str, Any], str]]) -> tuple[str, dict[str, Any], str]:
        try:
            return call()
        except _Halt:
            raise
        except Interrupt as it:
            raise _Halt("waiting_human", pending={"node_id": getattr(it, "node_id", ""), "payload": it.payload}) from it

    @staticmethod
    def _activate_edges(edges: list[Edge], holder: dict[str, Any], node_id: str, handle: str) -> None:
        edge_state = holder["edge_state"]
        for e in edges:
            if e.source == node_id:
                edge_state[e.id] = e.source_handle == handle

    def _execute(self, node: Node, pool: dict[str, Any], state: dict[str, Any], ctx: RunContext, loop: dict[str, Any] | None) -> tuple[str, dict[str, Any], str]:
        """执行一个节点：返回 (状态, 输出, 出线 handle)。"""
        state["steps"] += 1
        if state["steps"] > state["limits"]["max_steps"]:
            raise _Halt("failed", {"code": "STEP_LIMIT", "message": f"节点执行次数超过上限 {state['limits']['max_steps']}", "node": node.id})
        inputs = self._resolve(node.inputs, pool, ctx, loop)
        key = str(uuid.uuid5(_NS, f"{ctx.run_id}:{node.id}:{(loop or {}).get('index', '')}"))
        attempt, started = 0, time.monotonic()
        limit = node.retry.max
        while True:
            attempt += 1
            try:
                out = self._call(node, inputs, pool, state, ctx, ExecEnv(key, attempt, loop))
                usage = out.pop("_usage", None) or {}
                state["tokens"] += int(usage.get("tokens", 0))
                state["cost_cents"] += int(usage.get("cost_cents", 0))
                if state["tokens"] > self.max_tokens:
                    raise _Halt("failed", {"code": "TOKEN_LIMIT", "message": "本次运行 token 用完", "node": node.id})
                cap = state["limits"].get("max_cost_cents")
                if cap and state["cost_cents"] > cap:
                    raise _Halt("failed", {"code": "COST_LIMIT", "message": "本次运行费用达到上限", "node": node.id})
                handle = str(out.pop("_handle", DEFAULT_HANDLE))
                self._trace(state, node, attempt, "ok", started, out, None, usage)
                return "done", out, handle
            except Interrupt as it:
                it.node_id = node.id                            # type: ignore[attr-defined]
                self._trace(state, node, attempt, "waiting_human", started, {}, None, {})
                raise
            except _Halt:
                raise
            except NodeError as err:
                error = {"code": err.code, "message": err.message}
                if err.retryable and attempt <= limit:
                    self._trace(state, node, attempt, "retry", started, {}, error, {})
                    self.sleep(self.rand() * min(8.0, node.retry.backoff_s * 2 ** (attempt - 1)))
                    continue
                self._trace(state, node, attempt, "failed", started, {}, error, {})
                return self._on_error(node, error)
            except ExprError as err:
                error = {"code": "EXPR_ERROR", "message": str(err)}
                self._trace(state, node, attempt, "failed", started, {}, error, {})
                return self._on_error(node, error)

    def _on_error(self, node: Node, error: dict[str, Any]) -> tuple[str, dict[str, Any], str]:
        if node.on_error == "continue":
            return "done", {"error": error}, DEFAULT_HANDLE
        if node.on_error == "fallback":
            return "done", dict(node.fallback), DEFAULT_HANDLE
        if node.on_error == "branch":
            return "done", {"error": error}, "error"
        raise _Halt("failed", {**error, "node": node.id})

    def _call(self, node: Node, inputs: dict[str, Any], pool: dict[str, Any], state: dict[str, Any], ctx: RunContext, env: ExecEnv) -> dict[str, Any]:
        now = self.clock().isoformat()
        if node.type in ("start", "parallel"):
            return {}
        if node.type == "join":
            return {}
        if node.type == "end":
            return dict(inputs)
        if node.type == "condition":
            variables = {**{k: v for k, v in pool.items()}, "ctx": ctx.public(now), "loop": env.loop or {}}
            for case in node.config["cases"]:
                if evaluate(case["when"], variables):
                    return {"_handle": case["handle"]}
            return {"_handle": "else"}
        if node.type == "code":
            return {"result": evaluate(node.config["expression"], {**pool, "ctx": ctx.public(now), "loop": env.loop or {}})}
        if node.type == "approval":
            expires = self.clock() + timedelta(seconds=min(float(node.config["ttl_s"]), CEILINGS["ttl_s"]))
            raise Interrupt({"approval_id": f"a_{uuid.uuid5(_NS, ctx.run_id + node.id).hex[:12]}", "node": node.id,
                             "action": node.config["action"], "summary": str(inputs.get("summary", ""))[:200],
                             "expires_at": expires.isoformat()})
        if node.type == "assign":
            value = inputs.get("value", node.config.get("value"))
            state.setdefault("conversation", {})[node.config["target"]] = value
            return {"value": value, "target": node.config["target"]}
        if node.type == "loop":
            return self._loop(node, inputs, pool, state, ctx)
        if node.type == "sub_workflow" and node.type not in self.executors:
            return self._sub(node, inputs, ctx)
        executor = self.executors.get(node.type)
        if executor is None:
            raise NodeError("NO_EXECUTOR", f"没有注册 {node.type} 节点的执行器")
        timeout = min(node.timeout_s or CEILINGS["timeout_s"], CEILINGS["timeout_s"])
        with ThreadPoolExecutor(max_workers=1) as one:
            future = one.submit(executor, node, inputs, ctx, env)
            try:
                return dict(future.result(timeout=timeout))
            except FutureTimeout as exc:
                raise NodeError("NODE_TIMEOUT", f"节点超时 {timeout}s", retryable=True) from exc

    def _loop(self, node: Node, inputs: dict[str, Any], pool: dict[str, Any], state: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        items = self._resolve(node.config["items"], pool, ctx, None) if isinstance(node.config["items"], str) else node.config["items"]
        if not isinstance(items, list):
            raise NodeError("LOOP_ITEMS_INVALID", "loop.items 不是列表")
        limit = int(min(node.config["max_iterations"], CEILINGS["max_iterations"], state["limits"]["loop_max_iterations"]))
        if len(items) > limit:
            raise NodeError("LOOP_LIMIT", f"循环 {len(items)} 次超过上限 {limit}")      # 触发即停止，不静默截断
        body = node.config["body"]
        b_nodes = [Node.model_validate(x) for x in body["nodes"]]
        b_edges = [Edge.model_validate(x) for x in body["edges"]]
        results = []
        for index, item in enumerate(items):
            scope = {"item": item, "index": index}
            sub_state = {**state, "node_status": {}, "edge_state": {}, "pool": state["pool"]}
            out = self._run_graph(b_nodes, b_edges, sub_state, ctx, lambda: False, scope_start=scope, loop=scope, top=False)
            state["steps"], state["tokens"], state["cost_cents"] = sub_state["steps"], sub_state["tokens"], sub_state["cost_cents"]
            results.append(out.get(node.config["collect"]) if node.config.get("collect") else out)
        return {"results": results}

    def _sub(self, node: Node, inputs: dict[str, Any], ctx: RunContext) -> dict[str, Any]:
        if ctx.depth + 1 > CEILINGS["sub_depth"]:
            raise NodeError("SUB_DEPTH", f"子流程嵌套超过 {int(CEILINGS['sub_depth'])} 层")
        if self.resolve_workflow is None:
            raise NodeError("NO_RESOLVER", "没有配置子流程解析器")
        definition = self.resolve_workflow(node.config["workflow_id"], int(node.config["version"]))
        child = RunContext(f"{ctx.run_id}.{node.id}", ctx.tenant_id, ctx.user_id, ctx.role, ctx.store_ids, ctx.run_as, ctx.trace_id, ctx.depth + 1, ctx.locale)
        result = WorkflowEngine(self.executors, InMemoryCheckpointStore(), sleep=self.sleep, rand=self.rand, clock=self.clock,
                                max_workers=self.max_workers, max_steps=self.max_steps, max_tokens=self.max_tokens,
                                resolve_workflow=self.resolve_workflow).start(definition, inputs, child)
        if result.status != "succeeded":
            raise NodeError(str((result.error or {}).get("code", "SUB_FAILED")), "子流程未成功")
        return dict(result.outputs)

    def _resolve(self, value: Any, pool: dict[str, Any], ctx: RunContext, loop: dict[str, Any] | None) -> Any:
        now = self.clock().isoformat()

        def lookup(src: str, fld: str) -> Any:
            if src == "ctx":
                return ctx.public(now).get(fld)
            if src == "loop":
                return (loop or {}).get(fld)
            if src not in pool or fld not in pool[src]:
                raise NodeError("REF_MISSING", f"引用不到 {src}.{fld}")
            return pool[src][fld]

        if isinstance(value, str):
            whole = _REF.fullmatch(value.strip())
            if whole:
                return lookup(*whole.groups())
            return _REF.sub(lambda m: str(lookup(m.group(1), m.group(2))), value)
        if isinstance(value, dict):
            return {k: self._resolve(v, pool, ctx, loop) for k, v in value.items()}
        if isinstance(value, list):
            return [self._resolve(v, pool, ctx, loop) for v in value]
        return value

    @staticmethod
    def _trace(state: dict[str, Any], node: Node, attempt: int, status: str, started: float, out: dict[str, Any],
               error: dict[str, Any] | None, usage: dict[str, Any]) -> None:
        state["trace"].append({"node": node.id, "type": node.type, "attempt": attempt, "status": status,
                               "duration_ms": int((time.monotonic() - started) * 1000), "outputs": _digest(out), "error": error,
                               "usage": usage})


def _digest(out: dict[str, Any]) -> dict[str, Any]:
    """trace 里的输出：保留键与值的摘要，长文本截断（完整输出在节点记录里按权限查看）。"""
    result: dict[str, Any] = {}
    for key, value in out.items():
        text = str(value)
        result[key] = text if len(text) <= 120 else text[:117] + "..."
    return result


__all__ = ["WorkflowEngine", "RunContext", "RunResult", "ExecEnv", "NodeError", "Interrupt", "ResumeError", "definition_hash", "Decimal"]
