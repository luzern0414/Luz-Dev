"""草稿 / 发布 / 版本 / 回滚，以及编辑、发布、运行三种权限分离（workflow-engine.md §7）。

生产实现放 Postgres（`wf_definition` / `wf_version`）；这里的内存实现定义行为：
- 草稿可随时改；发布时必须校验通过（可再加评测门禁），发布后的版本不可变，内容哈希入库；
- 回滚 = 把旧版本内容复制成一个新的更高版本并发布，版本号只增不减，在途运行继续绑定它开始时的版本；
- 编辑 / 发布 / 运行是三个独立权限，身份来自令牌，不来自请求体。
"""
from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .engine import definition_hash
from .validate import Catalog, Issue, validate

PERMISSIONS = {"edit": "workflow:edit", "publish": "workflow:publish", "run": "workflow:run"}


class Forbidden(Exception):
    pass


class PublishRefused(Exception):
    def __init__(self, issues: list[Issue] | list[str]):
        super().__init__("; ".join(str(i) for i in issues))
        self.issues = issues


@dataclass
class VersionRecord:
    version: int
    definition: dict[str, Any]
    sha: str
    published_by: str
    published_at: str
    note: str = ""
    rolled_back_from: int | None = None


@dataclass
class _Entry:
    draft: dict[str, Any] | None = None
    draft_by: str = ""
    versions: list[VersionRecord] = field(default_factory=list)


class WorkflowRepository:
    def __init__(self, catalog: Catalog | None = None, clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                 publish_gate: Callable[[dict[str, Any]], list[str]] | None = None, separate_duties: bool = True):
        self.catalog, self.clock, self.publish_gate, self.separate_duties = catalog, clock, publish_gate, separate_duties
        self._items: dict[tuple[str, str], _Entry] = {}      # (tenant_id, workflow_id)
        self.audit: list[dict[str, Any]] = []

    @staticmethod
    def _need(permissions: set[str] | frozenset[str], action: str) -> None:
        if PERMISSIONS[action] not in permissions:
            raise Forbidden(f"缺少权限 {PERMISSIONS[action]}")

    def _log(self, tenant_id: str, workflow_id: str, actor: str, action: str, **extra: Any) -> None:
        self.audit.append({"at": self.clock().isoformat(), "tenant_id": tenant_id, "workflow_id": workflow_id, "actor": actor, "action": action, **extra})

    def save_draft(self, tenant_id: str, actor: str, permissions: set[str], definition: dict[str, Any]) -> list[Issue]:
        """保存草稿：允许带问题保存，问题原样返回给编辑器；发布才拒绝。"""
        self._need(permissions, "edit")
        entry = self._items.setdefault((tenant_id, definition["workflow_id"]), _Entry())
        entry.draft, entry.draft_by = copy.deepcopy(definition), actor
        self._log(tenant_id, definition["workflow_id"], actor, "save_draft")
        return validate(definition, self.catalog)

    def publish(self, tenant_id: str, workflow_id: str, actor: str, permissions: set[str], note: str = "") -> VersionRecord:
        self._need(permissions, "publish")
        entry = self._items.get((tenant_id, workflow_id))
        if entry is None or entry.draft is None:
            raise PublishRefused(["没有可发布的草稿"])
        if self.separate_duties and entry.draft_by == actor:
            raise Forbidden("发布者不能是草稿的最后编辑者")
        issues = validate(entry.draft, self.catalog)
        if issues:
            raise PublishRefused(issues)
        if self.publish_gate:
            failed = self.publish_gate(entry.draft)
            if failed:
                raise PublishRefused(failed)
        return self._append(tenant_id, workflow_id, entry, entry.draft, actor, note)

    def rollback(self, tenant_id: str, workflow_id: str, to_version: int, actor: str, permissions: set[str], note: str = "") -> VersionRecord:
        self._need(permissions, "publish")
        entry = self._items.get((tenant_id, workflow_id))
        old = next((v for v in (entry.versions if entry else []) if v.version == to_version), None)
        if old is None:
            raise PublishRefused([f"没有版本 {to_version}"])
        return self._append(tenant_id, workflow_id, entry, old.definition, actor, note or f"回滚到 v{to_version}", rolled_back_from=to_version)  # type: ignore[arg-type]

    def _append(self, tenant_id: str, workflow_id: str, entry: _Entry, definition: dict[str, Any], actor: str, note: str,
                rolled_back_from: int | None = None) -> VersionRecord:
        record = VersionRecord(len(entry.versions) + 1, copy.deepcopy(definition), definition_hash(definition), actor,
                               self.clock().isoformat(), note, rolled_back_from)
        entry.versions.append(record)
        self._log(tenant_id, workflow_id, actor, "rollback" if rolled_back_from else "publish", version=record.version, sha=record.sha)
        return record

    def get_published(self, tenant_id: str, workflow_id: str, permissions: set[str], version: int | None = None) -> VersionRecord:
        """运行只能取已发布版本；返回副本，调用方改不到库里的内容。"""
        self._need(permissions, "run")
        entry = self._items.get((tenant_id, workflow_id))
        if not entry or not entry.versions:
            raise PublishRefused(["没有已发布版本"])
        record = entry.versions[-1] if version is None else next((v for v in entry.versions if v.version == version), None)
        if record is None:
            raise PublishRefused([f"没有版本 {version}"])
        return VersionRecord(**{**record.__dict__, "definition": copy.deepcopy(record.definition)})

    def versions(self, tenant_id: str, workflow_id: str) -> list[int]:
        entry = self._items.get((tenant_id, workflow_id))
        return [v.version for v in entry.versions] if entry else []
