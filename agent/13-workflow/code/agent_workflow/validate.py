"""流程校验（workflow-engine.md §4）：保存草稿时给出警告，发布时任何一条错误都拒绝。

校验是纯函数，不执行流程、不联网。工具目录（`Catalog`）由调用方注入：校验器据此检查工具是否存在、参数类型是否匹配、
`write_high` 工具前面是否一定经过审批节点。
"""
from __future__ import annotations

import ast
import json
import re
from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol

from agent_core.safe_expr import ExprError, parse as parse_expr
from pydantic import ValidationError

from .dsl import IDENTITY_FIELDS, NODE_CONFIG, Edge, Node, VarType, Workflow

# 平台上限：流程配置只能在上限以内调整，上限本身不在流程里
CEILINGS: dict[str, float] = {
    "timeout_s": 60, "retry_max": 3, "max_iterations": 100, "max_tokens": 4000, "top_k": 20,
    "ttl_s": 7 * 86400, "max_concurrency": 5, "nodes": 200, "sub_depth": 3,
    "max_steps": 200, "max_duration_s": 1800, "max_cost_cents": 10000, "loop_max_iterations": 100, "concurrency": 5,
}
SECRET = re.compile(r"sk-[A-Za-z0-9_\-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._\-]{20,}")
_REF = re.compile(r"\{\{\s*([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]*)\s*\}\}")
CTX_ALLOWED = {"run_id", "now", "store_id", "locale"}   # 其余身份字段不经流程传递
POOL_ROOTS = {"ctx", "loop"}


@dataclass(frozen=True)
class ToolInfo:
    side_effect: str                                     # read / write / write_high
    params: dict[str, VarType] = field(default_factory=dict)
    required: frozenset[str] = frozenset()
    returns: dict[str, VarType] = field(default_factory=dict)


class Catalog(Protocol):
    def tool(self, name: str) -> ToolInfo | None: ...


@dataclass(frozen=True)
class Issue:
    code: str
    message: str
    node: str | None = None

    def __str__(self) -> str:
        return f"{self.code}{' ' + self.node if self.node else ''}: {self.message}"


def default_ports(node: Node, catalog: Catalog | None) -> dict[str, VarType]:
    """节点对下游暴露的输出字段与类型。"""
    declared = {p.name: p.type for p in node.outputs}
    base: dict[str, VarType] = {
        "llm": {"text": "string"}, "knowledge": {"chunks": "array", "hit": "boolean"}, "code": {"result": "any"},
        "rules": {"result": "object", "calc_id": "string"}, "approval": {"approved": "boolean", "comment": "string", "timed_out": "boolean"},
        "loop": {"results": "array"}, "notify": {"sent": "boolean"}, "schedule": {"fired_at": "string"},
    }.get(node.type, {})
    if node.type == "tool" and catalog is not None:
        info = catalog.tool(str(node.config.get("tool", "")))
        if info:
            base = dict(info.returns)
    if node.on_error in ("branch", "continue"):
        base = {**base, "error": "object"}            # 出错时的 {code, message}，下游走 error 出线或检查 error
    return {**base, **declared}


def _compatible(expected: VarType, actual: VarType) -> bool:
    return expected == "any" or actual == "any" or expected == actual or (expected == "number" and actual == "integer")


def _refs(value: Any) -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield from _REF.findall(value)
    elif isinstance(value, dict):
        for v in value.values():
            yield from _refs(v)
    elif isinstance(value, list):
        for v in value:
            yield from _refs(v)


def _expr_paths(source: str) -> tuple[set[str], list[tuple[str, str]]]:
    tree = parse_expr(source)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    paths = [(n.value.id, n.attr) for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)]
    return names - called - {"True", "False", "None"}, paths


def _topological(ids: list[str], edges: list[Edge]) -> list[str] | None:
    indeg = {i: 0 for i in ids}
    out: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        if e.source in indeg and e.target in indeg:
            indeg[e.target] += 1
            out[e.source].append(e.target)
    queue = deque(i for i in ids if indeg[i] == 0)
    order: list[str] = []
    while queue:
        cur = queue.popleft()
        order.append(cur)
        for nxt in out[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    return order if len(order) == len(ids) else None


def _reach(start: Iterable[str], adj: dict[str, set[str]]) -> set[str]:
    seen, stack = set(), list(start)
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(adj.get(cur, ()))
    return seen


def validate(definition: dict[str, Any] | Workflow, catalog: Catalog | None = None, *, known_workflows: set[tuple[str, int]] | None = None,
             references: dict[str, set[str]] | None = None) -> list[Issue]:
    """返回全部问题；空列表表示可以发布。definition 可以是 dict（先过模型校验）或 Workflow。"""
    if not isinstance(definition, Workflow):
        try:
            wf = Workflow.model_validate(definition)
        except ValidationError as exc:
            return [Issue("WF001", f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}") for e in exc.errors()]
    else:
        wf = definition
    issues: list[Issue] = []
    top_vars: dict[str, VarType] = {v.name: v.type for v in wf.variables}
    _graph(wf.nodes, wf.edges, top_vars, catalog, issues, known_workflows, in_loop=False)
    if len(wf.nodes) > CEILINGS["nodes"]:
        issues.append(Issue("WF011", f"节点数超过上限 {CEILINGS['nodes']}"))
    for key, value in wf.settings.model_dump().items():
        if value is not None and (value <= 0 or value > CEILINGS[key]):
            issues.append(Issue("WF014", f"settings.{key}={value} 超出平台上限 {CEILINGS[key]}"))
    conv_keys = {c.key for c in wf.conversation}
    for n in wf.nodes:
        if n.type == "assign" and n.config.get("target") not in conv_keys:
            issues.append(Issue("WF012", "变量赋值只能写已声明的会话变量", n.id))
    for var in wf.env:
        if var.secret and var.value not in (None, ""):
            issues.append(Issue("WF019", f"保密环境变量 {var.key} 不能带值，只以引用出现"))
    if references is not None:
        seen, stack = set(), [wf.workflow_id]
        while stack:
            cur = stack.pop()
            for nxt in references.get(cur, set()) | ({n.config.get("workflow_id") for n in wf.nodes if n.type == "sub_workflow"} if cur == wf.workflow_id else set()):
                if nxt == wf.workflow_id:
                    issues.append(Issue("WF020", f"子流程引用形成循环：{cur} → {nxt}"))
                    stack.clear()
                    break
                if nxt and nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    return issues


def lint(definition: dict[str, Any] | Workflow, *, has_eval_dataset: bool = False) -> list[Issue]:
    """警告（不阻断发布）：缺少异常处理、没设超时、未绑定评测集。"""
    wf = definition if isinstance(definition, Workflow) else Workflow.model_validate(definition)
    warnings: list[Issue] = []
    for n in wf.nodes:
        if n.type in ("llm", "tool", "http", "knowledge", "rules", "agent"):
            if n.on_error == "fail" and n.retry.max == 0:
                warnings.append(Issue("WL001", "没有配置异常处理（重试 / 降级 / 失败分支），出错会中止整个流程", n.id))
            if n.timeout_s is None:
                warnings.append(Issue("WL002", "没有设置超时，将使用平台默认上限", n.id))
    if not has_eval_dataset:
        warnings.append(Issue("WL003", "没有绑定评测数据集，发布前无法做回归对比"))
    return warnings


def _graph(nodes: list[Node], edges: list[Edge], start_ports: dict[str, VarType], catalog: Catalog | None,
           issues: list[Issue], known_workflows: set[tuple[str, int]] | None, *, in_loop: bool) -> None:
    ids = [n.id for n in nodes]
    by_id = {n.id: n for n in nodes}
    for dup in {i for i in ids if ids.count(i) > 1}:
        issues.append(Issue("WF002", "节点 id 重复", dup))
    edge_ids = [e.id for e in edges]
    for dup in {i for i in edge_ids if edge_ids.count(i) > 1}:
        issues.append(Issue("WF002", f"连线 id 重复：{dup}"))
    ok_edges = []
    for e in edges:
        if e.condition is not None:
            issues.append(Issue("WF012", f"连线 {e.id} 的 condition 在 v1 保留不用，分支请用 condition 节点"))
        if e.source not in by_id or e.target not in by_id:
            issues.append(Issue("WF003", f"连线 {e.id} 的端点不存在：{e.source} → {e.target}"))
        else:
            ok_edges.append(e)
    starts = [n for n in nodes if n.type == "start"] or [n for n in nodes if n.type == "schedule" and not any(e.target == n.id for e in edges)]
    ends = [n for n in nodes if n.type == "end"]
    if len(starts) != 1:
        issues.append(Issue("WF004", f"必须有且只有一个开始节点（或一个定时触发），现有 {len(starts)}"))
    if not ends:
        issues.append(Issue("WF004", "至少要有一个结束节点"))
    adj: dict[str, set[str]] = defaultdict(set)
    radj: dict[str, set[str]] = defaultdict(set)
    for e in ok_edges:
        adj[e.source].add(e.target)
        radj[e.target].add(e.source)
    for n in starts:
        if radj.get(n.id):
            issues.append(Issue("WF004", "开始节点不能有入线", n.id))
    for n in ends:
        if adj.get(n.id):
            issues.append(Issue("WF004", "结束节点不能有出线", n.id))
    order = _topological(ids, ok_edges)
    if order is None:
        issues.append(Issue("WF006", "主图有环；循环只能用 loop 节点（带 max_iterations）"))
    if len(starts) == 1:
        reachable = _reach([starts[0].id], adj)
        for n in nodes:
            if n.id not in reachable:
                issues.append(Issue("WF005", "孤立节点：从开始节点到不了", n.id))
    can_end = _reach([n.id for n in ends], radj)
    for n in nodes:
        if n.type != "end" and n.id not in can_end:
            issues.append(Issue("WF005", "走到这里之后到不了任何结束节点", n.id))
    # 祖先集合：引用只能指向上游
    ancestors = {n.id: _reach(radj.get(n.id, ()), radj) for n in nodes}
    ports = {n.id: default_ports(n, catalog) for n in nodes}
    for s in starts:
        ports[s.id] = dict(start_ports)
    for n in nodes:
        _node(n, by_id, ok_edges, ancestors, ports, catalog, issues, known_workflows, in_loop)
    _approval_gate(nodes, ok_edges, starts, catalog, issues)


def _node(n: Node, by_id: dict[str, Node], edges: list[Edge], ancestors: dict[str, set[str]], ports: dict[str, dict[str, VarType]],
          catalog: Catalog | None, issues: list[Issue], known_workflows: set[tuple[str, int]] | None, in_loop: bool) -> None:
    required, allowed = NODE_CONFIG[n.type]
    for key in required - set(n.config):
        issues.append(Issue("WF007", f"缺少必填配置 {key}", n.id))
    for key in set(n.config) - allowed:
        issues.append(Issue("WF012", f"配置项 {key} 不是 {n.type} 节点允许调的参数", n.id))
    for text in [json.dumps(n.config, ensure_ascii=False, default=str), json.dumps(n.inputs, ensure_ascii=False, default=str), json.dumps(n.fallback, ensure_ascii=False, default=str)]:
        if SECRET.search(text):
            issues.append(Issue("WF019", "配置里出现疑似明文密钥；密钥只能以凭证引用出现", n.id))
            break
    for key in n.inputs:
        if key in IDENTITY_FIELDS:
            issues.append(Issue("WF012", f"身份字段 {key} 由程序按令牌注入，不能出现在节点输入里", n.id))
    # 平台上限
    cfg = n.config
    limits = (("max_iterations", cfg.get("max_iterations")), ("max_tokens", cfg.get("max_tokens")), ("top_k", cfg.get("top_k")),
              ("ttl_s", cfg.get("ttl_s")), ("max_concurrency", cfg.get("max_concurrency")), ("timeout_s", n.timeout_s), ("retry_max", n.retry.max))
    for name, value in limits:
        if value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0 and name != "retry_max" or value > CEILINGS[name]):
            issues.append(Issue("WF014", f"{name}={value!r} 超出平台上限 {CEILINGS[name]}", n.id))
    # 引用：存在、在上游、类型匹配
    expected = _expected_types(n, catalog)
    for key, value in n.inputs.items():
        for src, fld in _refs(value):
            _check_ref(n, src, fld, ancestors, ports, issues)
            if isinstance(value, str) and _REF.fullmatch(value.strip()):
                actual = ports.get(src, {}).get(fld)
                if src not in POOL_ROOTS and actual and key in expected and not _compatible(expected[key], actual):
                    issues.append(Issue("WF009", f"输入 {key} 需要 {expected[key]}，引用 {src}.{fld} 是 {actual}", n.id))
    # 表达式
    for label, source in _expressions(n):
        try:
            names, paths = _expr_paths(source)
        except ExprError as exc:
            issues.append(Issue("WF013", f"{label}：{exc}", n.id))
            continue
        for name in names:
            if name not in by_id and name not in POOL_ROOTS:
                issues.append(Issue("WF008", f"{label} 引用了不存在的节点或变量 {name}", n.id))
            elif name in by_id and name not in ancestors.get(n.id, set()):
                issues.append(Issue("WF008", f"{label} 引用的 {name} 不在本节点上游", n.id))
        for src, fld in paths:
            if src in by_id and fld not in ports.get(src, {}) and ports.get(src):
                issues.append(Issue("WF008", f"{label} 引用了 {src} 没有的字段 {fld}", n.id))
    _by_type(n, by_id, edges, catalog, issues, known_workflows, in_loop)


def _check_ref(n: Node, src: str, fld: str, ancestors: dict[str, set[str]], ports: dict[str, dict[str, VarType]], issues: list[Issue]) -> None:
    if src == "ctx":
        if fld not in CTX_ALLOWED:
            issues.append(Issue("WF012", f"ctx.{fld} 不能经流程传递（可用：{'、'.join(sorted(CTX_ALLOWED))}）", n.id))
        return
    if src == "loop":
        return
    if src not in ports:
        issues.append(Issue("WF008", f"引用了不存在的节点 {src}", n.id))
    elif src not in ancestors.get(n.id, set()):
        issues.append(Issue("WF008", f"引用的 {src} 不在本节点上游", n.id))
    elif ports[src] and fld not in ports[src]:
        issues.append(Issue("WF008", f"{src} 没有输出字段 {fld}", n.id))


def _expected_types(n: Node, catalog: Catalog | None) -> dict[str, VarType]:
    if n.type == "tool" and catalog is not None:
        info = catalog.tool(str(n.config.get("tool", "")))
        return dict(info.params) if info else {}
    return {}


def _expressions(n: Node) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if n.type == "code" and isinstance(n.config.get("expression"), str):
        found.append(("expression", n.config["expression"]))
    if n.type == "condition":
        for i, case in enumerate(n.config.get("cases") or []):
            if isinstance(case, dict) and isinstance(case.get("when"), str):
                found.append((f"cases[{i}].when", case["when"]))
    return found


def _by_type(n: Node, by_id: dict[str, Node], edges: list[Edge], catalog: Catalog | None, issues: list[Issue],
             known_workflows: set[tuple[str, int]] | None, in_loop: bool) -> None:
    out = [e for e in edges if e.source == n.id]
    if n.type == "condition":
        cases = n.config.get("cases")
        handles = set()
        if not isinstance(cases, list) or not cases:
            issues.append(Issue("WF010", "condition 至少一个分支", n.id))
        else:
            for case in cases:
                if not isinstance(case, dict) or not case.get("handle") or not case.get("when"):
                    issues.append(Issue("WF010", "每个分支要有 handle 与 when", n.id))
                else:
                    handles.add(case["handle"])
        used = {e.source_handle for e in out}
        if "else" not in used:
            issues.append(Issue("WF010", "condition 必须有 else 出线（兜底分支）", n.id))
        for h in handles - used:
            issues.append(Issue("WF010", f"分支 {h} 没有出线", n.id))
        for h in used - handles - {"else"}:
            issues.append(Issue("WF010", f"出线 handle {h} 不在 cases 里", n.id))
    elif n.type == "parallel":
        if len(out) < 2:
            issues.append(Issue("WF007", "parallel 至少两条出线", n.id))
    elif n.type == "tool" and catalog is not None:
        info = catalog.tool(str(n.config.get("tool", "")))
        if info is None:
            issues.append(Issue("WF007", f"工具 {n.config.get('tool')!r} 不在已登记的工具目录里", n.id))
        else:
            for p in info.required - set(n.inputs):
                issues.append(Issue("WF007", f"工具 {n.config['tool']} 缺少必填参数 {p}", n.id))
            for p in set(n.inputs) - set(info.params):
                issues.append(Issue("WF012", f"工具 {n.config['tool']} 没有参数 {p}", n.id))
    elif n.type == "sub_workflow" and known_workflows is not None:
        key = (n.config.get("workflow_id"), n.config.get("version"))
        if key not in known_workflows:
            issues.append(Issue("WF007", f"子流程 {key[0]} v{key[1]} 不是已发布版本", n.id))
    elif n.type == "approval":
        if in_loop:
            issues.append(Issue("WF016", "审批节点不能放在循环体内（中断恢复不支持循环体）", n.id))
        if "timeout" not in {e.source_handle for e in out}:
            issues.append(Issue("WF018", "人工审批必须接超时去向（出线 handle 为 timeout）", n.id))
    elif n.type == "loop":
        body = n.config.get("body")
        if not isinstance(body, dict):
            return
        for inner in body.get("nodes", []):
            if isinstance(inner, dict) and inner.get("type") in ("loop", "parallel"):
                issues.append(Issue("WF017", "循环体内不再嵌套循环与并行", n.id))
        try:
            body_nodes = [Node.model_validate(x) for x in body.get("nodes", [])]
            body_edges = [Edge.model_validate(x) for x in body.get("edges", [])]
        except ValidationError as exc:
            issues.append(Issue("WF001", f"循环体：{exc.errors()[0]['msg']}", n.id))
            return
        sub: list[Issue] = []
        _graph(body_nodes, body_edges, {"item": "any", "index": "integer"}, catalog, sub, known_workflows, in_loop=True)
        issues.extend(Issue(i.code, f"循环体 {i.message}", n.id) for i in sub)
        if not isinstance(n.config.get("items"), (str, list)):
            issues.append(Issue("WF007", "loop.items 要引用数组或给出字面量列表", n.id))


def _approval_gate(nodes: list[Node], edges: list[Edge], starts: list[Node], catalog: Catalog | None, issues: list[Issue]) -> None:
    """write_high 工具必须落在审批节点之后：去掉所有审批节点后仍能从开始走到它，就是绕过审批。"""
    if catalog is None or len(starts) != 1:
        return
    approvals = {n.id for n in nodes if n.type == "approval"}
    adj: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        if e.source not in approvals and e.target not in approvals:
            adj[e.source].add(e.target)
    reachable = _reach([starts[0].id], adj)
    for n in nodes:
        if n.type == "tool":
            info = catalog.tool(str(n.config.get("tool", "")))
            if info and info.side_effect == "write_high" and n.id in reachable:
                issues.append(Issue("WF015", f"高风险写工具 {n.config.get('tool')} 存在不经审批节点的路径", n.id))
