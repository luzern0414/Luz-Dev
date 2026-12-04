"""流程定义 DSL（workflow-engine.md §2）：Pydantic 模型即契约，`export_schema()` 导出 JSON Schema。

与 Luz-System 配置台的存储形态对口（`normalize` 把配置台的写法转成本模型）：
- 连线 `source_handle` / `target_handle` / `condition`；默认出线 `out`，旧写法 `handle` / `default` 兼容；
- 节点 `position`、`guardrails`、`run_as: "inherit"`（只能继承，写别的值被拒）；
- `inputs` 可写成 `[{name, type, ref, required}]`，`on_error` 可写成 `{mode: stop|default|branch, retry: {max, backoff_ms, jitter}}`，
  工具节点的 `config.args` 并入 `inputs`；`settings` 是流程级上限；`variables` 可写成 `{env: [...], conversation: [...]}`。

约定：
- 主图是有向无环图；循环只通过 `loop` 节点（带 `max_iterations`，循环体是内嵌子图），不允许图上成环。
- 节点之间的数据只通过 `{{节点id.字段}}` 引用；`{{ctx.*}}` 是程序注入的运行上下文，流程里不能赋值、不能改写。
- 配置里能调的只有各节点类型声明的参数，且受平台上限约束（见 validate.CEILINGS）；权限、审批、上限不在流程里。
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1"
DEFAULT_HANDLE = "out"
VarType = Literal["string", "number", "integer", "boolean", "object", "array", "date", "any"]
NodeType = Literal["start", "end", "llm", "knowledge", "tool", "code", "condition", "loop", "parallel", "join",
                   "approval", "schedule", "sub_workflow", "rules", "notify", "assign", "http", "agent"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Variable(Strict):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    type: VarType = "string"
    required: bool = True
    description: str = Field(default="", max_length=120)


class EnvVar(Strict):
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    type: VarType = "string"
    value: Any = None
    secret: bool = False                        # 保密类：只以引用出现，不含值，导出与日志都不带


class ConversationVar(Strict):
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    type: VarType = "string"


class Port(Strict):
    """节点的一个输出字段；校验器据此检查下游引用的类型。"""
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    type: VarType = "any"
    schema_ref: str | None = Field(default=None, alias="schema")

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class RetryPolicy(Strict):
    max: int = Field(default=0, ge=0, le=3)
    backoff_s: float = Field(default=0.5, ge=0, le=8)


class Settings(Strict):
    """流程级上限；只能收紧，不能超过平台上限（validate.CEILINGS）。"""
    max_steps: int | None = None
    max_duration_s: int | None = None
    max_cost_cents: int | None = None
    loop_max_iterations: int | None = None
    concurrency: int | None = None


class Node(Strict):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    type: NodeType
    title: str = Field(default="", max_length=40)
    position: dict[str, float] | None = None
    config: dict[str, Any] = {}
    inputs: dict[str, Any] = {}                 # 参数名 → 字面量或 "{{节点.字段}}"
    outputs: list[Port] = []                    # 声明输出；工具 / 规则节点可由目录补全
    timeout_s: float | None = Field(default=None, gt=0)
    retry: RetryPolicy = RetryPolicy()
    on_error: Literal["fail", "continue", "fallback", "branch"] = "fail"
    fallback: dict[str, Any] = {}               # on_error=fallback 时的固定输出
    guardrails: list[str] = []
    run_as: Literal["inherit"] = "inherit"      # 节点只能继承运行身份，不能另指身份

    @model_validator(mode="before")
    @classmethod
    def _console_form(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data = dict(data)
        config = dict(data.get("config") or {})
        inputs = data.get("inputs")
        if isinstance(inputs, list):                                   # [{name, type, ref, required}] → {name: "{{ref}}"}
            data["inputs"] = {i["name"]: ("{{" + i["ref"] + "}}" if i.get("ref") else i.get("value")) for i in inputs}
        args = config.pop("args", None)
        if isinstance(args, dict):                                     # config.args 并入 inputs；{"ref": "a.b"} → "{{a.b}}"
            merged = dict(data.get("inputs") or {})
            for key, value in args.items():
                merged.setdefault(key, "{{" + value["ref"] + "}}" if isinstance(value, dict) and "ref" in value else value)
            data["inputs"] = merged
        data["config"] = config
        on_error = data.get("on_error")
        if isinstance(on_error, dict):                                 # {mode, retry:{max, backoff_ms, jitter}}
            mode = {"stop": "fail", "default": "fallback"}.get(on_error.get("mode", "stop"), on_error.get("mode", "stop"))
            retry = on_error.get("retry") or {}
            data["on_error"] = mode
            if retry and "retry" not in data:
                data["retry"] = {"max": retry.get("max", 0), "backoff_s": retry.get("backoff_ms", 500) / 1000}
        elif on_error in ("stop",):
            data["on_error"] = "fail"
        elif on_error == "default":
            data["on_error"] = "fallback"
        return data


class Edge(Strict):
    id: str = Field(pattern=r"^e[a-z0-9_]{0,39}$")
    source: str
    target: str
    source_handle: str = DEFAULT_HANDLE         # condition 的分支名 / else、on_error=branch 时为 error、审批超时为 timeout
    target_handle: str = "in"
    condition: str | None = None                # 保留：v1 必须为空，分支用 condition 节点表达

    @model_validator(mode="before")
    @classmethod
    def _legacy(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = dict(data)
            if "handle" in data:
                data.setdefault("source_handle", data.pop("handle"))
            if data.get("source_handle") in (None, "", "default"):
                data["source_handle"] = DEFAULT_HANDLE
        return data


class Workflow(Strict):
    schema_version: Literal["1"] = SCHEMA_VERSION
    workflow_id: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_\-]{2,63}$")
    name: str = Field(min_length=1, max_length=60)
    version: int | None = None                  # 配置台存储形态带的元信息，运行以版本仓库为准
    status: str | None = None
    content_hash: str | None = None
    meta: dict[str, Any] | None = None
    settings: Settings = Settings()
    variables: list[Variable] = []              # 运行输入（也可由开始节点的 outputs 声明）
    env: list[EnvVar] = []
    conversation: list[ConversationVar] = []
    nodes: list[Node] = Field(min_length=2)
    edges: list[Edge] = []

    @model_validator(mode="before")
    @classmethod
    def _console_form(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data = dict(data)
        variables = data.get("variables")
        if isinstance(variables, dict):                                # {env: [...], conversation: [...]}
            data["env"] = data.get("env") or variables.get("env", [])
            data["conversation"] = data.get("conversation") or variables.get("conversation", [])
            data["variables"] = []
        if not data.get("variables"):                                  # 开始节点的 outputs 即流程输入声明
            start = next((n for n in data.get("nodes", []) if isinstance(n, dict) and n.get("type") == "start"), None)
            if start and start.get("outputs"):
                data["variables"] = [{"name": o["name"], "type": o.get("type", "string")} for o in start["outputs"] if isinstance(o, dict)]
        return data


# 各节点类型的必填配置与可调参数（校验器与前端表单共用）。key → (必填, 允许的全部键)
NODE_CONFIG: dict[str, tuple[set[str], set[str]]] = {
    "start": (set(), set()),
    "end": (set(), {"result"}),
    "llm": ({"model_alias", "prompt"}, {"model_alias", "prompt", "temperature", "max_tokens", "response_schema"}),
    "knowledge": ({"kb_id"}, {"kb_id", "top_k", "min_score", "query"}),
    "tool": ({"tool"}, {"tool"}),
    "code": ({"expression"}, {"expression"}),
    "condition": ({"cases"}, {"cases"}),
    "loop": ({"items", "max_iterations", "body"}, {"items", "max_iterations", "body", "collect"}),
    "parallel": (set(), {"max_concurrency"}),
    "join": (set(), {"mode"}),
    "approval": ({"action", "ttl_s"}, {"action", "ttl_s", "summary_template", "approvers"}),
    "schedule": ({"schedule_id"}, {"schedule_id"}),
    "sub_workflow": ({"workflow_id", "version"}, {"workflow_id", "version", "version_policy"}),
    "rules": ({"rule_set", "operation"}, {"rule_set", "operation", "version_policy"}),
    "notify": ({"channel", "template"}, {"channel", "template", "severity"}),
    "assign": ({"target"}, {"target", "value"}),
    "http": ({"url", "method"}, {"url", "method", "credential_ref"}),
    "agent": ({"target"}, {"target", "budget_share", "fields"}),
}
# 程序注入、流程不能出现在 inputs 里的身份字段（来自令牌，不由配置或模型决定）
IDENTITY_FIELDS = frozenset({"user_id", "tenant_id", "store_ids", "role", "run_as", "permissions"})


def export_schema() -> dict[str, Any]:
    """导出 JSON Schema，写到 agent/contracts/workflow.json 供前端画布与评测使用。"""
    return Workflow.model_json_schema()
