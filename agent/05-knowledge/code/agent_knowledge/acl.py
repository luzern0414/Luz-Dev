"""检索权限（knowledge-base.md §5）：门店、角色、有效期、审核与下线都在选候选的阶段过滤，先于打分。

身份来自令牌，由调用方注入 `Principal`；没有 principal 的检索只能看到不限门店、不限角色的内容（最严的默认）。
BM25 的词频与文档数只在可见集合上统计，避免通过分数反推不可见文档的内容。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .chunking import Chunk


@dataclass(frozen=True)
class Principal:
    tenant_id: str
    store_ids: frozenset[str] = frozenset()
    roles: frozenset[str] = frozenset()

    def signature(self) -> str:
        """缓存键的一部分：权限不同的人不能共用缓存。"""
        raw = "|".join([self.tenant_id, ",".join(sorted(self.store_ids)), ",".join(sorted(self.roles))])
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


PUBLIC = None   # 检索时不传 principal = 只看不限门店、不限角色的内容


def visible(chunk: Chunk, principal: Principal | None, now: str | None, *, require_review: bool = True) -> bool:
    if chunk.status != "published":
        return False
    if require_review and not chunk.reviewed_by:
        return False
    if now and ((chunk.valid_from and now < chunk.valid_from) or (chunk.valid_to and now > chunk.valid_to)):
        return False
    if chunk.store_ids and not (principal and set(chunk.store_ids) & principal.store_ids):
        return False
    if chunk.acl_roles and not (principal and set(chunk.acl_roles) & principal.roles):
        return False
    return True
