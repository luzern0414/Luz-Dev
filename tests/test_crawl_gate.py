"""The project-mode expiry waiver of crawl_gate.py: in a Luz-Project project, a Crawl record of a stage the project has completed no longer has to be younger than seven days
(Luz-Project references/runbook.md, section 12). The waiver block is the same text in Luz-Ops, Luz-System, Luz-Dev and Luz-Writing; test_the_four_skills_carry_the_same_block
is the sync check (no script copies crawl_gate.py)."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.append(str(SKILLS / "Luz-Crawl" / "scripts"))

import crawl_gate  # noqa: E402
import formal_doc  # noqa: E402
from test_crawl_preflight import complete_fixture  # noqa: E402

GATES = {"Luz-Ops": "scripts/crawl_gate.py", "Luz-System": "scripts/crawl_gate.py", "Luz-Dev": "scripts/crawl_gate.py", "Luz-Writing": "scripts/08-crawl_gate.py"}
BEGIN, END = "# ---- project-mode expiry waiver", "# ---- end of project-mode expiry waiver ----"
EXPIRED = "Crawl 前置检索 luz-dev/implementation: 检索记录超过七天，请按当前需求复核"
OTHER = "Crawl 前置检索 luz-dev/implementation: 缺少补充信息"


def fake_api(waived: bool, calls: list | None = None) -> types.ModuleType:
    module = types.ModuleType("approval_docs")

    def crawl_expiry_waived(project, stage):
        if calls is not None:
            calls.append((str(project), stage))
        return waived

    module.crawl_expiry_waived = crawl_expiry_waived  # type: ignore[attr-defined]
    return module


def test_the_four_skills_carry_the_same_block():
    blocks = {}
    for skill, rel in GATES.items():
        path = SKILLS / skill / rel
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert BEGIN in text, skill
            blocks[skill] = text[text.index(BEGIN):text.index(END) + len(END)]
    assert "Luz-Dev" in blocks
    assert {skill: block == blocks["Luz-Dev"] for skill, block in blocks.items()} == {skill: True for skill in blocks}, "edit the block in one skill and copy it into the others"


def test_the_phrase_is_the_one_luz_crawl_writes():
    assert crawl_gate.EXPIRY_MARK == "检索记录超过七天"
    crawl = SKILLS / "Luz-Crawl" / "scripts" / "crawl_preflight.py"
    if crawl.is_file():
        assert "检索记录超过七天" in crawl.read_text(encoding="utf-8")


def test_only_the_age_finding_goes_and_only_when_luz_project_waives_the_stage():
    calls: list = []
    with mock.patch.dict(sys.modules, {"approval_docs": fake_api(True, calls)}):
        assert crawl_gate.drop_expired([EXPIRED, OTHER], "state", "implementation") == [OTHER]
    assert calls == [("state", "implementation")]
    with mock.patch.dict(sys.modules, {"approval_docs": fake_api(False)}):
        assert crawl_gate.drop_expired([EXPIRED, OTHER], "state", "implementation") == [EXPIRED, OTHER]


def test_a_standalone_call_or_a_record_without_the_age_finding_never_asks():
    calls: list = []
    with mock.patch.dict(sys.modules, {"approval_docs": fake_api(True, calls)}):
        assert crawl_gate.drop_expired([EXPIRED, OTHER], "session", None) == [EXPIRED, OTHER]  # standalone: no project stage, no waiver
        assert crawl_gate.drop_expired([OTHER], "state", "implementation") == [OTHER]
    assert calls == []


def test_without_luz_project_or_when_it_cannot_answer_nothing_is_waived(tmp_path):
    errors = [EXPIRED, OTHER]
    with mock.patch.dict(os.environ, {"LUZ_PROJECT_SCRIPTS": str(tmp_path)}), mock.patch.dict(sys.modules, {"approval_docs": fake_api(True)}):
        assert crawl_gate.drop_expired(errors, "state", "implementation") == errors
    broken = types.ModuleType("approval_docs")
    broken.crawl_expiry_waived = mock.Mock(side_effect=RuntimeError("interface changed"))  # type: ignore[attr-defined]
    with mock.patch.dict(sys.modules, {"approval_docs": broken}):
        assert crawl_gate.drop_expired(errors, "state", "implementation") == errors
    with mock.patch.dict(sys.modules, {"approval_docs": types.ModuleType("approval_docs")}):
        assert crawl_gate.drop_expired(errors, "state", "implementation") == errors


def test_the_import_appends_and_sys_path_is_left_as_it_was(tmp_path):
    without_project = [p for p in sys.path if "Luz-Project" not in p]
    (tmp_path / "approval_docs.py").write_text("def crawl_expiry_waived(project, stage):\n    return True\n", encoding="utf-8")
    with mock.patch.dict(os.environ, {"LUZ_PROJECT_SCRIPTS": str(tmp_path)}), mock.patch.dict(sys.modules), mock.patch.object(sys, "path", list(without_project)):
        sys.modules.pop("approval_docs", None)
        assert crawl_gate.expiry_waived("state", "implementation")
        assert sys.path == without_project
        sys.modules.pop("approval_docs", None)


def test_crawl_errors_takes_the_project_stage_and_state_root_of_a_skill_session(tmp_path):
    """A plan session is not the project: it passes ``state_root``; a call without a stage keeps the plain result; a session outside any project
    never asks the waiver; a Crawl root that is not there is still reported."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    scripts.joinpath("crawl_preflight.py").write_text(f"def validate_preflight(session, caller, stage=None):\n    return [{EXPIRED!r}, {OTHER!r}]\n", encoding="utf-8")
    state, session, standalone = tmp_path / "state-root", tmp_path / "session-folder", str(tmp_path / "standalone")
    state.mkdir()
    (state / "project.json").write_text("{}", encoding="utf-8")
    (session / "raw").mkdir(parents=True)                                        # a Luz-Project session keeps its state in raw
    (session / "raw" / "project.json").write_text("{}", encoding="utf-8")
    asked: list = []
    with mock.patch.dict(os.environ, {"LUZ_CRAWL_ROOT": str(tmp_path)}), mock.patch.dict(sys.modules, {"approval_docs": fake_api(True, asked)}):
        assert crawl_gate.crawl_errors(str(session), "implementation", "luz-dev", state_root=str(state)) == [OTHER]
        assert crawl_gate.crawl_errors(str(session), "implementation", "luz-dev") == [OTHER]
        assert crawl_gate.crawl_errors(str(session), None, "luz-dev", state_root=str(state)) == [EXPIRED, OTHER]
        assert crawl_gate.crawl_errors(standalone, "implementation", "luz-dev") == [EXPIRED, OTHER]
    assert asked == [(str(state), "implementation"), (str(session), "implementation")]
    with mock.patch.dict(os.environ, {"LUZ_CRAWL_ROOT": str(tmp_path / "nowhere")}):
        assert "校验器不存在" in crawl_gate.crawl_errors(standalone, "implementation", "luz-dev")[0]


@pytest.mark.parametrize("skill,relative", list(GATES.items()))
def test_environment_stage_also_controls_the_expiry_waiver(tmp_path, monkeypatch, skill, relative):
    """An environment-bound stage must retain exactly the explicit stage's waiver."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    scripts.joinpath("crawl_preflight.py").write_text(
        f"def validate_preflight(session, caller, stage=None):\n    return [{EXPIRED!r}, {OTHER!r}]\n", encoding="utf-8")
    monkeypatch.setenv("LUZ_CRAWL_ROOT", str(tmp_path))
    monkeypatch.setenv("LUZ_CRAWL_STAGE", "implementation")
    spec = importlib.util.spec_from_file_location("_environment_gate_" + skill.replace("-", "_"), SKILLS / skill / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    calls = []
    state = tmp_path / "state-root"
    state.mkdir()
    (state / "project.json").write_text("{}", encoding="utf-8")
    with mock.patch.dict(sys.modules, {"approval_docs": fake_api(True, calls)}):
        assert module.crawl_errors("session-folder", caller="luz-dev", state_root=str(state)) == [OTHER]
    assert calls == [(str(state), "implementation")]


# ---- the real Luz-Project, and the one project-mode caller that has a stage: the agreements' PDFs (formal_doc.require_crawl)


def make_project(tmp_path: Path) -> Path:
    """A project made by Luz-Project itself. Its code imports ``crawl_gate`` by name and means its own module (the one that takes ``waive_expiry``), so that one is in
    sys.modules while the project is made; afterwards the name is this skill's again, as in a real run."""
    scripts = SKILLS / "Luz-Project" / "scripts"
    spec = importlib.util.spec_from_file_location("project_crawl_gate", scripts / "project_crawl_gate.py")
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {"project_crawl_gate": module}):
        sys.path.append(str(scripts))
        spec.loader.exec_module(module)
        from project_core import create_project  # type: ignore[import-not-found]

        return create_project("豁免", tmp_path / "项目" / "001-豁免", tmp_path / "luz-project", workflow="legacy")


def age(session: Path, caller: str, stage: str, days: int = 8) -> None:
    import crawl_preflight  # type: ignore[import-not-found]

    path = crawl_preflight.record_path(session, caller, stage)
    value = json.loads(path.read_text(encoding="utf-8"))
    old = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="microseconds").replace("+00:00", "Z")
    value["started_at"] = value["finished_at"] = old
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.fixture()
def real_project(tmp_path, monkeypatch):
    if not (SKILLS / "Luz-Project" / "scripts" / "approval_docs.py").is_file():
        pytest.skip("Luz-Project is not here")
    monkeypatch.setenv("LUZ_PROJECT_OUTPUT", str(tmp_path / "luz-project"))
    monkeypatch.setattr(sys, "path", list(sys.path))
    known = set(sys.modules)
    state = make_project(tmp_path)
    import project_link  # this skill's own, which finds the state root of a file in the project directory

    monkeypatch.setattr(project_link, "PROJECT_OUTPUT", tmp_path / "luz-project")
    yield state
    for name in set(sys.modules) - known:  # Luz-Project's modules go again: they are not this skill's
        del sys.modules[name]


def test_the_real_interface_answers_a_bool_for_a_real_project_and_for_a_missing_one(real_project, tmp_path):
    assert crawl_gate.expiry_waived(real_project, "implementation") is False  # a stage that is being worked on keeps the seven days
    assert crawl_gate.expiry_waived(real_project, "no-such-stage") is False
    assert crawl_gate.expiry_waived(tmp_path / "没有的项目", "implementation") is False
    import approval_docs  # type: ignore[import-not-found]

    with mock.patch.object(approval_docs, "stage_complete", return_value=True):
        assert crawl_gate.expiry_waived(real_project, "implementation") is True
        assert crawl_gate.expiry_waived(real_project.parent, "implementation") is True  # the Luz-Project session folder names the project as well
        assert crawl_gate.drop_expired([EXPIRED, OTHER], real_project, "implementation") == [OTHER]


def test_an_agreement_pdf_in_a_completed_stage_is_not_refused_for_the_age_of_the_record(real_project):
    session = real_project.parent  # raw/00-crawl of the Luz-Project session, as formal_doc.require_crawl asks
    complete_fixture(session, "luz-dev", "implementation")
    age(session, "luz-dev", "implementation")
    pdf = Path(json.loads((real_project / "project.json").read_text(encoding="utf-8"))["deliver_root"]) / "docs" / "03-验收交付" / "隐私政策.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)
    import approval_docs  # type: ignore[import-not-found]

    with mock.patch.object(approval_docs, "stage_complete", return_value=False), pytest.raises(formal_doc.DocError) as running:
        formal_doc.require_crawl(pdf, None)
    assert "检索记录超过七天" in str(running.value)
    with mock.patch.object(approval_docs, "stage_complete", return_value=True), pytest.raises(formal_doc.DocError) as done:
        formal_doc.require_crawl(pdf, None)
    assert "检索记录超过七天" not in str(done.value)
    assert "来源不是本次调用读取的内容" in str(done.value), "the forged timestamp breaks the record in another way: that finding stays"
