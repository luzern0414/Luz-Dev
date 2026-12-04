"""流程检查点：每个节点完成后写一次，崩溃或中断后从最近的检查点续跑（workflow-engine.md §6）。

生产实现放 Postgres（`wf_run` / `wf_node_run`，一次运行一行加追加的节点记录）；这里的内存实现只用于测试。
状态里含 Decimal，序列化时用带标记的文本，读回来还是 Decimal，不经过 float。
"""
from __future__ import annotations

import json
from copy import deepcopy
from decimal import Decimal
from typing import Any, Protocol


def _encode(value: Any) -> Any:
    if isinstance(value, Decimal):
        return {"__decimal__": str(value)}
    raise TypeError(f"不能序列化 {type(value).__name__}")


def _decode(obj: dict[str, Any]) -> Any:
    return Decimal(obj["__decimal__"]) if "__decimal__" in obj else obj


def dumps(state: dict[str, Any]) -> str:
    return json.dumps(state, default=_encode, ensure_ascii=False, sort_keys=True)


def loads(text: str) -> dict[str, Any]:
    return json.loads(text, object_hook=_decode)


class CheckpointStore(Protocol):
    def save(self, run_id: str, state: dict[str, Any]) -> None: ...
    def load(self, run_id: str) -> dict[str, Any] | None: ...


class InMemoryCheckpointStore:
    def __init__(self) -> None:
        self._data: dict[str, str] = {}
        self.writes = 0

    def save(self, run_id: str, state: dict[str, Any]) -> None:
        self._data[run_id] = dumps(state)      # 序列化即校验：不能写进检查点的状态在这里就报错
        self.writes += 1

    def load(self, run_id: str) -> dict[str, Any] | None:
        raw = self._data.get(run_id)
        return deepcopy(loads(raw)) if raw is not None else None
