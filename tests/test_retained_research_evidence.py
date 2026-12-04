"""A verified sealed conclusion replaces deleted raw archives, not provenance."""
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def retained(tmp_path, monkeypatch):
    path = Path(__file__).parents[1] / "scripts/crawl_gate.py"
    spec = importlib.util.spec_from_file_location("retained_gate_under_test", path)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    proof = tmp_path / "sealed.json"
    payload = {"kind": "retained_conclusion", "status": "complete", "source_state": "deleted_after_verification",
        "caller": "luz-dev", "stage": "technical-plan",
        "sources": [{"id": "SRC-001", "url": "https://docs.example/contract", "manifest_sha256": "a" * 64}],
        "findings": [{"source_id": "SRC-001", "adopted": True, "quote": "Responses must eventually close their streaming connections."}]}
    proof.write_text(json.dumps(payload), encoding="utf-8")
    errors = []
    called = []

    def validate(session, caller, stage):
        called.append((str(session), caller, stage))
        return list(errors)

    preflight = SimpleNamespace(record_path=lambda *_: proof, validate_preflight=validate,
        read=lambda file: json.loads(Path(file).read_text(encoding="utf-8")),
        digest=lambda file: hashlib.sha256(Path(file).read_bytes()).hexdigest())
    monkeypatch.setattr(gate, "_preflight", lambda: preflight)
    source = {"id": "S1", "url": payload["sources"][0]["url"], "read": True,
        "caller": "luz-dev", "stage": "technical-plan", "evidence": str(proof),
        "evidenceManifestSha256": "a" * 64, "evidenceConclusionSha256": preflight.digest(proof),
        "excerpt": payload["findings"][0]["quote"],
        "retainedEvidence": {"session": str(tmp_path), "caller": "luz-dev", "stage": "technical-plan", "source_id": "SRC-001"}}
    return gate, source, proof, payload, errors, called


def test_retained_evidence_accepts_only_the_source_bound_to_the_validated_stage(retained):
    gate, source, _, _, _, called = retained
    assert gate.research_evidence_errors(source) == []
    assert called and called[-1][1:] == ("luz-dev", "technical-plan")


@pytest.mark.parametrize("change", ["url", "manifest", "excerpt", "caller", "stage", "source_id"])
def test_retained_evidence_rejects_mismatched_source_or_stage(retained, change):
    gate, source, _, _, _, _ = retained
    if change == "url":
        source["url"] = "https://docs.example/another-contract"
    elif change == "manifest":
        source["evidenceManifestSha256"] = "b" * 64
    elif change == "excerpt":
        source["excerpt"] = "Invented promise that is absent from the verified conclusion."
    else:
        source["retainedEvidence"][change] = "another-stage-or-source"
    assert gate.research_evidence_errors(source)


def test_retained_evidence_never_ignores_native_crawl_validation_errors(retained):
    gate, source, _, _, errors, called = retained
    errors.append("sealed conclusion digest mismatch")
    assert gate.research_evidence_errors(source)
    assert called


def test_retained_evidence_rejects_tampering_after_binding(retained):
    gate, source, proof, payload, _, _ = retained
    payload["findings"][0]["quote"] = "Changed text after the source was bound to the plan."
    proof.write_text(json.dumps(payload), encoding="utf-8")
    assert gate.research_evidence_errors(source)


def test_retained_evidence_requires_an_adopted_original_quote(retained):
    gate, source, proof, payload, _, _ = retained
    payload["findings"][0]["adopted"] = False
    proof.write_text(json.dumps(payload), encoding="utf-8")
    source["evidenceConclusionSha256"] = hashlib.sha256(proof.read_bytes()).hexdigest()
    assert gate.research_evidence_errors(source)
