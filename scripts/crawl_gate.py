"""Load the shared Crawl evidence gate without creating a project."""
from __future__ import annotations
import importlib.util
import os
from pathlib import Path

# ---- project-mode expiry waiver (the same text in Luz-Ops, Luz-System, Luz-Dev and Luz-Writing; a test compares the four copies) ----
EXPIRY_MARK = "检索记录超过七天"  # Luz-Crawl's validator ends every record older than seven days with this sentence; do not reword it


def project_scripts():
    """Luz-Project's scripts folder: ``LUZ_PROJECT_SCRIPTS`` (tests, rehearsals) or the sibling skill."""
    return Path(os.environ.get("LUZ_PROJECT_SCRIPTS") or Path(__file__).resolve().parents[2] / "Luz-Project" / "scripts")


def expiry_waived(project, stage):
    """Project mode: does Luz-Project judge ``stage`` complete (files approved by the user, client input and action gates through)? Then its Crawl record
    only has to exist, be valid and be concluded. The one judgement is ``approval_docs.crawl_expiry_waived`` (Luz-Project references/runbook.md, section 12);
    its folder is appended to sys.path, so this skill's own modules win on a name clash. Without a stage, without Luz-Project or when it cannot answer: False."""
    if not stage:
        return False
    import sys
    folder = project_scripts()
    if not (folder / "approval_docs.py").is_file():
        return False
    saved = list(sys.path)
    try:
        if str(folder) not in sys.path:
            sys.path.append(str(folder))
        import approval_docs  # type: ignore[import-not-found]
        return bool(approval_docs.crawl_expiry_waived(project, stage))
    except Exception:  # noqa: BLE001 - any failure to ask means the age counts
        return False
    finally:
        sys.path[:] = saved


def drop_expired(errors, project, stage):
    """Only the seven-day finding leaves ``errors``, and only when Luz-Project waives it for ``stage``; every other finding stays."""
    if not any(EXPIRY_MARK in str(e) for e in errors) or not expiry_waived(project, stage):
        return errors
    return [e for e in errors if EXPIRY_MARK not in str(e)]
# ---- end of project-mode expiry waiver ----

def _preflight():
    root = Path(os.environ.get("LUZ_CRAWL_ROOT") or Path(__file__).resolve().parents[2] / "Luz-Crawl")
    source = root / "scripts" / "crawl_preflight.py"
    if not source.is_file():
        raise ValueError(f"Crawl 前置检索校验器不存在: {source}")
    spec = importlib.util.spec_from_file_location("_luz_crawl_preflight", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def crawl_errors(session, stage=None, caller=None, state_root=None, *, require_search=False):
    """Luz-Crawl's check of the preflight record of ``stage`` in ``session``. In project mode (``stage`` is a Luz-Project stage) the seven-day finding is dropped when
    Luz-Project judges the stage complete; ``state_root`` names the project when ``session`` is a skill session that is not itself the project.
    New technical plans require a search route in the validated record. Legacy records may predate the search_performed flag."""
    if stage is None:
        stage = os.environ.get("LUZ_CRAWL_STAGE") or None
    caller = caller or Path(__file__).resolve().parents[1].name.lower()
    try:
        module = _preflight()
        owner = module.stage_evidence_caller(session, caller, stage) if hasattr(module, "stage_evidence_caller") else caller
        errors = module.validate_preflight(Path(session), owner, stage)
        if require_search and not errors:
            record = module.read(module.record_path(session, owner, stage))
            mode = record.get("research_mode")
            searched = any(
                step.get("command") == "search" and step.get("exit_code") == 0
                and step.get("search_performed", mode is None) is True
                for step in record.get("steps", [])
            )
            if mode not in (None, "search", "deep") or not searched:
                errors.append(
                    f"Crawl 前置检索 {owner}/{stage}：技术实现需要真实搜索。"
                    "用本阶段的 --research search 或 deep 检索功能实现并 conclude、check。"
                )
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        return [str(exc)]
    # Standalone stages now also have explicit names. A name alone must not
    # make a standalone session ask the project's expiry-waiver interface.
    project = Path(state_root or session)
    in_project = (project / "project.json").is_file() or (project / "raw" / "project.json").is_file()
    return drop_expired(errors, state_root or session, stage) if in_project else errors

def archive_file(archive, name):
    """A file of a page archive: files sit directly in the archive (task_folder_v2); older archives nest them in raw/."""
    archive = Path(archive)
    current, legacy = archive / name, archive / "raw" / name
    return legacy if not current.exists() and legacy.exists() else current

def _evidence_archive(source):
    evidence = source.get("evidence")
    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError("缺少正文归档")
    archive = Path(evidence).resolve()
    if archive.is_file() and archive.name in {"content.json", "manifest.json"}:
        folder = archive.parent
        # An older archive keeps its files in <archive>/raw; a current one keeps them in <archive> itself.
        archive = folder.parent if folder.name == "raw" and not (folder.parent / archive.name).exists() else folder
    return archive


def _external_retained_record(binding, record, payload, module):
    """Resolve an external calling-stage record through its native seal."""
    task_root = payload.get("task_root")
    if not isinstance(task_root, str) or not task_root.strip():
        raise ValueError("原阶段没有登记 Crawl 任务")
    root = Path(task_root).resolve()
    marker = module.task_marker(root)
    receipt = marker.get("retention")
    if (not isinstance(receipt, dict) or receipt.get("status") != "finalized"
            or receipt.get("source_state") != "deleted_after_verification"
            or receipt.get("verification") != "sources_validated_before_deletion"):
        raise ValueError("原阶段的 Crawl 任务没有完成封存核验")
    entries = [row for row in receipt.get("stages", []) if isinstance(row, dict)
               and isinstance(row.get("session"), str) and isinstance(row.get("record"), str)
               and Path(row["session"]).resolve() == Path(binding["session"]).resolve()
               and row.get("caller") == binding["caller"] and row.get("stage") == binding["stage"]
               and Path(row["record"]).resolve() == Path(record).resolve()]
    if len(entries) != 1:
        raise ValueError("封存结论没有唯一绑定原会话、调用者、阶段和记录")
    entry = entries[0]
    if module.digest(record) != entry.get("record_sha256"):
        raise ValueError("封存原阶段记录摘要不匹配")
    name = entry.get("conclusion")
    if not isinstance(name, str) or not name.strip() or Path(name).is_absolute():
        raise ValueError("封存结论路径无效")
    conclusion = (root / name).resolve()
    if conclusion.parent != root / "conclusions" or conclusion.suffix != ".json":
        raise ValueError("封存结论路径越界")
    if module.digest(conclusion) != receipt.get("files", {}).get(name):
        raise ValueError("封存结论摘要不匹配")
    compact = module.read(conclusion)
    validator = module._retention()
    errors = (validator.sealed_errors(record, payload) or []) + (validator.sealed_errors(conclusion, compact) or [])
    if errors:
        raise ValueError("; ".join(errors))
    if (compact.get("caller") != binding["caller"] or compact.get("stage") != binding["stage"]
            or Path(compact.get("task_root", "")).resolve() != root):
        raise ValueError("封存结论与原阶段身份不匹配")
    return conclusion, compact


def _adopted_quote(payload, source_id, excerpt):
    return any(row.get("source_id") == source_id and row.get("adopted") is True
               and isinstance(row.get("quote"), str) and excerpt in row["quote"]
               for row in payload.get("findings", []))


def _retained_source(source, module):
    binding = source.get("retainedEvidence")
    required = ("session", "caller", "stage", "source_id")
    if not isinstance(binding, dict) or any(not isinstance(binding.get(key), str) or not binding[key].strip() for key in required):
        raise ValueError("封存来源缺少原会话、调用者、阶段或来源编号")
    if source.get("caller") != binding["caller"] or source.get("stage") != binding["stage"]:
        raise ValueError("封存来源与声明的调用者或阶段不匹配")
    record = module.record_path(Path(binding["session"]), binding["caller"], binding["stage"])
    if Path(source.get("evidence", "")).resolve() != Path(record).resolve():
        raise ValueError("封存来源不是原阶段登记的结论文件")
    errors = module.validate_preflight(Path(binding["session"]), binding["caller"], binding["stage"])
    if errors:
        raise ValueError("; ".join(errors))
    payload = module.read(record)
    external = None
    if payload.get("kind") != "retained_conclusion":
        external = payload
        record, payload = _external_retained_record(binding, record, external, module)
    if (payload.get("kind") != "retained_conclusion" or payload.get("status") != "complete"
            or payload.get("source_state") != "deleted_after_verification"):
        raise ValueError("来源没有完成 Crawl 封存核验")
    originals = [row for row in payload.get("sources", []) if row.get("id") == binding["source_id"]]
    if len(originals) != 1 or originals[0].get("url", "").rstrip("/") != source.get("url", "").rstrip("/"):
        raise ValueError("封存来源编号或网址不匹配")
    original = originals[0]
    if external is not None:
        descriptors = [row for row in external.get("sources", []) if row.get("id") == binding["source_id"]]
        if len(descriptors) != 1 or any(descriptors[0].get(key) != original.get(key) for key in ("url", "manifest_sha256")):
            raise ValueError("封存来源与原阶段来源描述不匹配")
    excerpt = source.get("excerpt", "")
    if (not isinstance(excerpt, str) or len(excerpt.strip()) < 12
            or not _adopted_quote(payload, binding["source_id"], excerpt)
            or (external is not None and not _adopted_quote(external, binding["source_id"], excerpt))):
        raise ValueError("封存来源没有对应已采用的原文摘录")
    return original, record


def bind_research_evidence(source):
    module = _preflight()
    if source.get("retainedEvidence") is not None:
        original, record = _retained_source(source, module)
        source["evidenceManifestSha256"] = original["manifest_sha256"]
        source["evidenceConclusionSha256"] = module.digest(record)
        binding = source["retainedEvidence"]
        original_record = module.record_path(Path(binding["session"]), binding["caller"], binding["stage"])
        if Path(original_record).resolve() != Path(record).resolve():
            source["evidenceOriginalRecordSha256"] = module.digest(original_record)
    else:
        source["evidenceManifestSha256"] = module.digest(archive_file(_evidence_archive(source), "manifest.json"))

def research_evidence_errors(source):
    """Read sources require verified raw evidence or the native sealed chain."""
    if not source.get("read"):
        return []
    try:
        if source.get("retainedEvidence") is not None:
            module = _preflight()
            original, record = _retained_source(source, module)
            if source.get("evidenceManifestSha256") != original.get("manifest_sha256"):
                raise ValueError("封存来源原始清单摘要不匹配")
            if source.get("evidenceConclusionSha256") != module.digest(record):
                raise ValueError("封存结论在来源绑定后发生变化")
            binding = source["retainedEvidence"]
            original_record = module.record_path(Path(binding["session"]), binding["caller"], binding["stage"])
            if (Path(original_record).resolve() != Path(record).resolve()
                    and source.get("evidenceOriginalRecordSha256") != module.digest(original_record)):
                raise ValueError("原阶段记录在来源绑定后发生变化")
            return []
        archive = _evidence_archive(source)
        module = _preflight()
        content = module.read(archive_file(archive, "content.json"))
        manifest = archive_file(archive, "manifest.json")
        descriptor = {"id": source.get("id"), "url": source.get("url"), "archive": str(archive),
                      "manifest_sha256": source.get("evidenceManifestSha256") or module.digest(manifest),
                      "captured_at": content.get("captured_at")}
        return module.source_errors(descriptor, archive)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return [f"来源 {source.get('id', '?')} 的已读证据无效: {exc}"]

