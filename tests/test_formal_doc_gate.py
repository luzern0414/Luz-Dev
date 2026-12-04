"""Public document writers must enforce evidence and exact final templates."""
from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import formal_doc
from test_formal_doc import GOOD


def test_direct_build_blocks_before_word_or_any_output(tmp_path, monkeypatch):
    called = []
    monkeypatch.setattr(formal_doc, "design_modules", lambda root: None)
    monkeypatch.setitem(sys.modules, "make_docx_paginated", types.SimpleNamespace(build=lambda *a, **k: called.append(a)))
    monkeypatch.setitem(sys.modules, "check_document", types.SimpleNamespace(main=lambda a: 0))
    with pytest.raises(formal_doc.DocError, match="Crawl"):
        formal_doc.build(GOOD, tmp_path / "missing" / "delivery.pdf")
    assert not called
    assert not (tmp_path / "missing").exists()


def test_markdown_crawl_gate_uses_explicit_stage(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(formal_doc._CRAWL_GATE, "crawl_errors", lambda root, stage=None, caller=None: asked.append((Path(root), stage, caller)) or [])
    formal_doc.require_crawl(tmp_path / "raw/spec.json", tmp_path, stage="operations")
    assert asked == [(tmp_path, "operations", "luz-dev")]
