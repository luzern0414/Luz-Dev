"""Load the shared Crawl evidence gate without creating a project."""
from __future__ import annotations
import importlib.util
import os
from pathlib import Path

def _preflight():
    root = Path(os.environ.get("LUZ_CRAWL_ROOT") or Path(__file__).resolve().parents[2] / "Luz-Crawl")
    source = root / "scripts" / "crawl_preflight.py"
    if not source.is_file():
        raise ValueError(f"Crawl 前置检索校验器不存在: {source}")
    spec = importlib.util.spec_from_file_location("_luz_crawl_preflight", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def crawl_errors(session, stage=None, caller=None):
    caller = caller or Path(__file__).resolve().parents[1].name.lower()
    try:
        return _preflight().validate_preflight(Path(session), caller, stage)
    except (OSError, ValueError) as exc:
        return [str(exc)]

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

def bind_research_evidence(source):
    source["evidenceManifestSha256"] = _preflight().digest(archive_file(_evidence_archive(source), "manifest.json"))

def research_evidence_errors(source):
    """Every source counted as read must have its own verified Crawl body archive."""
    if not source.get("read"):
        return []
    try:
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

