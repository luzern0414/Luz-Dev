"""智能体的“配置读取 / 计算 / 复核”工具服务（rules-engine.md §8）。

三条硬规则：
1. 模型只填业务参数：`scope`（规则集编码）、`inputs`（业务数字）、`as_of`（日期）。租户、门店、角色、run_as 来自程序注入的
   `Caller`，工具参数里没有这些字段，模型写了也进不来；
2. 权限在程序里算：规则版本的适用范围、字段可见性按 Caller 过滤；看不到公式的角色仍可“计算”，但拿不到规则内容；
3. 每次读取、计算、复核都写审计（谁、哪次运行、哪个规则版本与哈希、as_of、隐藏了哪些字段）。
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Literal, Protocol

from agent_core.safe_expr import ExprError
from pydantic import BaseModel, ConfigDict, Field

from .engine import CalcError, RuleVersion, calculate, replay

# 规则内容里按字段组控制可见性：不在 visibility 里声明的组，默认只有 rules:read_detail 权限的人可见
FIELD_GROUPS = ("inputs", "tiers", "steps", "items", "grades", "rounding", "base", "mode", "output", "kind", "schema_version")
SUMMARY_GROUPS = ("kind", "inputs", "schema_version")        # 没有明细权限时仍可见：规则类型与要提供的输入


@dataclass(frozen=True)
class Caller:
    """调用者身份与业务上下文：由网关 / 编排按令牌和会话注入，不经过模型。"""
    tenant_id: str
    user_id: str
    roles: frozenset[str] = frozenset()
    permissions: frozenset[str] = frozenset()     # rules:read / rules:read_detail / rules:calculate / rules:verify
    store_ids: frozenset[str] = frozenset()
    run_as: str | None = None
    run_id: str = ""
    business: dict[str, Any] = field(default_factory=dict)   # 例如 {"store_id": "s1", "period": "2026-10"}


INCLUDE_GROUPS = {"summary": ("kind", "inputs", "schema_version"), "tiers": ("tiers", "base", "mode"),
                  "formulas": ("steps", "output", "items", "grades", "rounding"), "variables": ("inputs",)}


class ReadConfigParams(BaseModel):
    """工具 get_rule_config：读取当前适用的规则配置（版本、有效期、规则内容）。绩效、提成、折扣、单据核算前先读，不凭记忆。"""
    model_config = ConfigDict(extra="forbid")
    rule_set_key: str = Field(pattern=r"^[a-z][a-z0-9_.]{2,63}$", description="规则集编码，如 commission")
    as_of: date = Field(description="按哪一天的规则计算，YYYY-MM-DD，例如业务发生日")
    purpose: Literal["calc", "review", "explain"] = "calc"
    include: list[Literal["summary", "tiers", "formulas", "variables"]] = Field(default_factory=lambda: ["summary"])


class CalculateParams(BaseModel):
    """工具 calculate_by_rule：按已发布规则计算，结果是整数分。输入数字原样给出，不要自己换算或心算。"""
    model_config = ConfigDict(extra="forbid")
    rule_set_key: str = Field(pattern=r"^[a-z][a-z0-9_.]{2,63}$")
    as_of: date
    inputs: dict[str, str | int] = Field(description="规则要求的输入，数字用文本或整数，不用小数点浮点")
    mode: Literal["calc", "dry_run"] = "calc"            # dry_run 不落库
    pin_version: int | None = Field(default=None, ge=1, description="续跑时固定用某个版本")


class CompareParams(BaseModel):
    """工具 compare_with_actual：把计算记录与实际值（人工、单据、历史）比对，返回差异。"""
    model_config = ConfigDict(extra="forbid")
    computation_id: str = Field(min_length=8, max_length=64)
    actual: dict[str, str | int] = Field(description="实际值，例如 {\"amount_cents\": 128000}")


class RuleRepository(Protocol):
    def versions(self, tenant_id: str, rule_set: str) -> list[RuleVersion]: ...


class DictRepository:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], list[RuleVersion]] = {}

    def add(self, tenant_id: str, version: RuleVersion) -> None:
        self._data.setdefault((tenant_id, version.rule_set), []).append(version)

    def versions(self, tenant_id: str, rule_set: str) -> list[RuleVersion]:
        return list(self._data.get((tenant_id, rule_set), []))


class ConfigError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def _in_window(version: RuleVersion, as_of: date) -> bool:
    return not (as_of < version.effective_from or (version.effective_to and as_of >= version.effective_to))


def _covers(version: RuleVersion, caller: Caller, as_of: date, check_dates: bool = True) -> bool:
    if version.status != "published" or (check_dates and not _in_window(version, as_of)):
        return False
    scope = version.scope or {}
    if scope.get("stores") and not set(scope["stores"]) & (caller.store_ids | {caller.business.get("store_id", "")}):
        return False
    if scope.get("roles") and not set(scope["roles"]) & caller.roles:
        return False
    rollout = version.rollout or {}
    return not rollout.get("stores") or caller.business.get("store_id") in rollout["stores"]


def select_version(versions: list[RuleVersion], caller: Caller, as_of: date) -> RuleVersion:
    """取适用版本：已发布、在有效期内（含起不含止）、范围与灰度覆盖调用者；多条按优先级，再按生效日，再按版本号。
    同优先级同生效日同版本号的并列视为配置错误，直接报错而不是随便选一个。"""
    hits = [v for v in versions if _covers(v, caller, as_of)]
    if not hits:
        raise ConfigError("NO_RULE", f"{as_of.isoformat()} 没有适用的已发布规则")
    hits.sort(key=lambda v: (v.priority, v.effective_from, v.version), reverse=True)
    if len(hits) > 1 and (hits[0].priority, hits[0].effective_from, hits[0].version) == (hits[1].priority, hits[1].effective_from, hits[1].version):
        raise ConfigError("RULE_AMBIGUOUS", "多条规则同优先级同生效日，需要在后台修正")
    return hits[0]


class RuleConfigService:
    def __init__(self, repo: RuleRepository, audit: Callable[[dict[str, Any]], None] | None = None,
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self.repo, self.clock = repo, clock
        self.records: list[dict[str, Any]] = []
        self._audit = audit or self.records.append
        self.snapshots: dict[tuple[str, str], dict[str, Any]] = {}     # (租户, computation_id) → 计算记录；生产落 rule_calc_snapshot

    # ---- 读取 -------------------------------------------------------------------------------------------------
    def get_rule_config(self, caller: Caller, params: ReadConfigParams) -> dict[str, Any]:
        self._need(caller, "rules:read", params.rule_set_key)
        version = self._select(caller, params.rule_set_key, params.as_of)
        visible, hidden = self._filter(version, caller)
        wanted = {key for group in params.include for key in INCLUDE_GROUPS[group]}
        visible = {k: v for k, v in visible.items() if k in wanted}
        masked = [{"field": key, "reason": "no_permission"} for key in hidden if key in wanted]
        scope = version.scope or {}
        view = {"rule_set_key": version.rule_set, "scope": version.rule_set, "version": version.version, "version_hash": version.sha,
                "content_sha256": version.sha, "effective_from": version.effective_from.isoformat(),
                "effective_to": version.effective_to.isoformat() if version.effective_to else None, "as_of": params.as_of.isoformat(),
                "scope_applied": {"tenant_id": caller.tenant_id, "stores": scope.get("stores", []), "roles": scope.get("roles", []),
                                  "gray": bool(version.rollout)},
                "context": dict(caller.business), "content": visible, "masked_fields": masked, "hidden_fields": hidden,
                "etag": f"{version.version}-{version.sha[:8]}", "ttl_s": 60}
        self._log("read_config", caller, params.rule_set_key, version, params.as_of, True, hidden=hidden, purpose=params.purpose)
        return view

    # ---- 计算 -------------------------------------------------------------------------------------------------
    def calculate(self, caller: Caller, params: CalculateParams) -> dict[str, Any]:
        self._need(caller, "rules:calculate", params.rule_set_key)
        snapshot = self._compute(caller, params, "calculate" if params.mode == "calc" else "dry_run")
        if params.mode == "calc":                       # 正式计算只追加一条计算记录，不改业务数据；dry_run 不落库
            self.snapshots[(caller.tenant_id, snapshot["computation_id"])] = snapshot
        return snapshot

    def _compute(self, caller: Caller, params: CalculateParams, action: str) -> dict[str, Any]:
        if params.pin_version is not None:
            pinned = [v for v in self.repo.versions(caller.tenant_id, params.rule_set_key)
                      if v.version == params.pin_version and _covers(v, caller, params.as_of, check_dates=False)]
            version = pinned[0] if pinned else self._missing(caller, params)       # 运行内一致性优先：固定的版本不再检查有效期
        else:
            version = self._select(caller, params.rule_set_key, params.as_of)
        try:
            snapshot = calculate(version, dict(params.inputs), params.as_of, context={"run_id": caller.run_id, **caller.business})
        except (CalcError, ExprError) as exc:
            self._log(action, caller, params.rule_set_key, version, params.as_of, False, error=str(exc))
            raise ConfigError(getattr(exc, "code", "CALC_ERROR"), str(exc)) from exc
        snapshot["computed_at"] = self.clock().isoformat()      # 时间在确定性核心之外加，不参与 calc_id
        if params.pin_version is not None:
            snapshot["pinned"] = True
            snapshot["superseded_during_run"] = not _in_window(version, params.as_of)     # 固定的版本在 as_of 当天已不是生效版本
        self._log(action, caller, params.rule_set_key, version, params.as_of, True, calc_id=snapshot["calc_id"])
        return snapshot

    def _missing(self, caller: Caller, params: CalculateParams) -> RuleVersion:
        self._log("select", caller, params.rule_set_key, None, params.as_of, False, error="NO_RULE")
        raise ConfigError("NO_RULE", f"没有版本 {params.pin_version}")

    # ---- 复核 -------------------------------------------------------------------------------------------------
    def compare_with_actual(self, caller: Caller, params: CompareParams) -> dict[str, Any]:
        """计算记录 vs 实际值：逐字段比对，差异带数值差与比例（整数分）；实际值里有而计算里没有的项列入 unexplained。
        复核需要 rules:verify，不需要另有 rules:calculate。只比对当前租户自己的计算记录。"""
        snapshot = self.snapshots.get((caller.tenant_id, params.computation_id))
        self._need(caller, "rules:verify", snapshot["rule_set"] if snapshot else params.computation_id)
        if snapshot is None:
            self._log("compare", caller, params.computation_id, None, None, False, error="NO_COMPUTATION")
            raise ConfigError("NO_COMPUTATION", "没有这条计算记录（或不属于当前租户）")
        computed, diffs, unexplained = snapshot["outputs"], [], []
        for key, actual in params.actual.items():
            if key not in computed:
                unexplained.append({"field": key, "actual": actual})
            elif str(computed[key]) != str(actual):
                numeric = isinstance(computed[key], int) and str(actual).lstrip("-").isdigit()
                diff = int(computed[key]) - int(actual) if numeric else None
                diffs.append({"field": key, "expected": computed[key], "actual": actual, "difference": diff,
                              "ratio": (round(diff / int(actual), 6) if diff is not None and int(actual) else None),
                              "basis": [step.get("tier") or step.get("step") for step in snapshot["trace"]]})
        self._log("compare", caller, snapshot["rule_set"], None, None, True, computation_id=params.computation_id, matched=not diffs and not unexplained)
        return {"match": not diffs and not unexplained, "diffs": diffs, "differences": diffs, "unexplained": unexplained,
                "computation_id": params.computation_id, "config_version": snapshot["version"], "config_hash": snapshot["content_sha256"]}

    def replay_snapshot(self, caller: Caller, snapshot: dict[str, Any]) -> dict[str, Any]:
        """按快照里的版本重算（对账、申诉、审计）。取版本不受当前有效期影响，但仍受租户与权限约束。"""
        self._need(caller, "rules:verify", snapshot["rule_set"])
        version = next((v for v in self.repo.versions(caller.tenant_id, snapshot["rule_set"]) if v.version == snapshot["version"]), None)
        if version is None:
            raise ConfigError("NO_RULE", "快照对应的规则版本不存在")
        return replay(snapshot, version)

    # ---- 内部 -------------------------------------------------------------------------------------------------
    def _need(self, caller: Caller, permission: str, scope: str) -> None:
        if permission not in caller.permissions:
            self._log("denied", caller, scope, None, None, False, error=f"缺少 {permission}")
            raise ConfigError("FORBIDDEN", f"没有 {permission} 权限")

    def _select(self, caller: Caller, scope: str, as_of: date) -> RuleVersion:
        try:
            return select_version(self.repo.versions(caller.tenant_id, scope), caller, as_of)
        except ConfigError as exc:
            self._log("select", caller, scope, None, as_of, False, error=exc.code)
            raise

    @staticmethod
    def _filter(version: RuleVersion, caller: Caller) -> tuple[dict[str, Any], list[str]]:
        detail = "rules:read_detail" in caller.permissions
        visible: dict[str, Any] = {}
        hidden: list[str] = []
        for key, value in version.content.items():
            roles = (version.visibility or {}).get(key)
            allowed = (bool(set(roles) & caller.roles) or detail) if roles is not None else (detail or key in SUMMARY_GROUPS)
            (visible.__setitem__(key, value) if allowed else hidden.append(key))
        return visible, hidden

    def _log(self, action: str, caller: Caller, scope: str, version: RuleVersion | None, as_of: date | None, ok: bool, **extra: Any) -> None:
        self._audit({"at": self.clock().isoformat(), "action": action, "tenant_id": caller.tenant_id, "user_id": caller.user_id,
                     "run_as": caller.run_as, "run_id": caller.run_id, "scope": scope, "version": version.version if version else None,
                     "content_sha256": version.sha if version else None, "as_of": as_of.isoformat() if as_of else None, "ok": ok, **extra})
