"""Real native retention contracts for a calling skill's external stage.

The fixtures are explicitly offline. Native conclude, finalization, checksum,
stage and receipt validation run on isolated files without live research.
"""
from copy import deepcopy
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT.parent / "Luz-Crawl" / "scripts"))

import crawl_preflight as native
import crawl_retention as retention
from test_crawl_preflight import complete_fixture


@pytest.fixture
def external_retained(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("external_retained_gate_under_test", ROOT / "scripts/crawl_gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    session = tmp_path / "external-dev"
    record = complete_fixture(session, "luz-dev", "technical-plan")
    original = native.read(record)
    task = Path(original["task_root"])
    retention.register(task, session, "luz-dev", "technical-plan")
    retention.finalize(task)
    marker = native.task_marker(task)
    entry = marker["retention"]["stages"][0]
    conclusion = task / entry["conclusion"]
    compact = native.read(conclusion)
    descriptor = compact["sources"][0]
    quote = next(f["quote"] for f in compact["findings"] if f["source_id"] == descriptor["id"] and f["adopted"])
    source = {"id": "S1", "url": descriptor["url"], "read": True, "caller": "luz-dev",
              "stage": "technical-plan", "evidence": str(record), "excerpt": quote,
              "retainedEvidence": {"session": str(session), "caller": "luz-dev", "stage": "technical-plan",
                                   "source_id": descriptor["id"]},
              "evidenceManifestSha256": descriptor["manifest_sha256"],
              "evidenceConclusionSha256": native.digest(conclusion),
              "evidenceOriginalRecordSha256": native.digest(record)}
    monkeypatch.setattr(gate, "_preflight", lambda: native)
    assert record.is_file() and not (task / "raw").exists()
    assert native.record_path(session, "luz-dev", "technical-plan") == record
    assert native.validate_preflight(session, "luz-dev", "technical-plan") == []
    return gate, source, session, record, task, marker, conclusion


def test_external_stage_maps_to_its_native_sealed_conclusion(external_retained):
    gate, source, _, record, _, _, conclusion = external_retained
    assert gate.research_evidence_errors(source) == []
    bound = deepcopy(source)
    for name in ("evidenceManifestSha256", "evidenceConclusionSha256", "evidenceOriginalRecordSha256"):
        bound.pop(name)
    gate.bind_research_evidence(bound)
    assert bound["evidenceOriginalRecordSha256"] == native.digest(record)
    assert bound["evidenceConclusionSha256"] == native.digest(conclusion)
    assert bound["evidenceManifestSha256"] == source["evidenceManifestSha256"]
    assert gate.research_evidence_errors(bound) == []


@pytest.mark.parametrize("change", ["session", "caller", "stage", "record", "record_hash", "conclusion_hash",
                                  "duplicate", "unfinalized", "conclusion_path"])
def test_external_stage_rejects_wrong_or_ambiguous_seal_registration(external_retained, change):
    gate, source, _, record, task, marker, _ = external_retained
    entry = marker["retention"]["stages"][0]
    if change in {"session", "record"}:
        entry[change] = str(task / "another-external-stage")
    elif change in {"caller", "stage"}:
        entry[change] = "another-caller-or-stage"
    elif change == "record_hash":
        entry["record_sha256"] = "0" * 64
    elif change == "conclusion_hash":
        marker["retention"]["files"][entry["conclusion"]] = "0" * 64
    elif change == "duplicate":
        marker["retention"]["stages"].append(deepcopy(entry))
    elif change == "unfinalized":
        marker["retention"]["status"] = "finalizing"
    else:
        entry["conclusion"] = "../outside.json"
    native.write(task / "luz-task.json", marker)
    if change in {"session", "conclusion_path"}:
        # Native old-record validation alone does not enforce these external
        # mappings. The source gate must add them rather than trust the label.
        assert native.validate_preflight(Path(source["retainedEvidence"]["session"]), "luz-dev", "technical-plan") == []
    assert gate.research_evidence_errors(source)


def test_external_binding_detects_original_change_even_if_the_seal_is_rewritten(external_retained):
    gate, source, session, record, task, marker, _ = external_retained
    gate.bind_research_evidence(source)
    original = native.read(record)
    original["scope"] = "Different scope after the plan bound its original record."
    native.write(record, original)
    marker["retention"]["stages"][0]["record_sha256"] = native.digest(record)
    native.write(task / "luz-task.json", marker)
    assert native.validate_preflight(session, "luz-dev", "technical-plan") == []
    assert gate.research_evidence_errors(source)


def test_external_binding_detects_conclusion_change_even_if_the_seal_is_rewritten(external_retained):
    gate, source, session, _, task, marker, conclusion = external_retained
    gate.bind_research_evidence(source)
    compact = native.read(conclusion)
    compact["scope"] = "Different retained scope after source binding."
    native.write(conclusion, compact)
    marker["retention"]["files"][marker["retention"]["stages"][0]["conclusion"]] = native.digest(conclusion)
    native.write(task / "luz-task.json", marker)
    assert native.validate_preflight(session, "luz-dev", "technical-plan") == []
    assert gate.research_evidence_errors(source)


def test_external_source_descriptor_must_match_the_original_record(external_retained):
    gate, source, session, _, task, marker, conclusion = external_retained
    compact = native.read(conclusion)
    compact["sources"][0]["manifest_sha256"] = "b" * 64
    native.write(conclusion, compact)
    marker["retention"]["files"][marker["retention"]["stages"][0]["conclusion"]] = native.digest(conclusion)
    native.write(task / "luz-task.json", marker)
    source["evidenceManifestSha256"] = "b" * 64
    source["evidenceConclusionSha256"] = native.digest(conclusion)
    assert native.validate_preflight(session, "luz-dev", "technical-plan") == []
    assert gate.research_evidence_errors(source)


def test_native_sealed_validation_failure_is_never_ignored(external_retained, monkeypatch):
    gate, source, _, _, _, _, _ = external_retained
    loader = native._retention
    calls = []
    def with_failure():
        module = loader()
        original = module.sealed_errors
        def fail(path, value):
            calls.append(str(path))
            return (original(path, value) or []) + ["native retained contract failure"]
        module.sealed_errors = fail
        return module
    monkeypatch.setattr(native, "_retention", with_failure)
    assert gate.research_evidence_errors(source)
    assert calls
