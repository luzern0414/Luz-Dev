"""Luz System 会话接入：批准与哈希、ID 提取、绑定表、前端覆盖与原型数据残留检查。"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import design_intake  # noqa: E402

ARCHITECTURE = """<main data-artifact="system-architecture"><h1>健身房</h1>
<tr data-function-id="F-001"><td>购卡支付</td></tr>
<tr data-page-id="P-001" data-function-id="F-001"><td>会员卡列表</td></tr>
<tr data-page-id="P-002"><td>支付结果</td></tr>
<tr data-entity-id="D-001"><td>会员卡订单</td></tr>
<tr data-integration-id="I-001"><td>微信支付</td></tr>
<tr data-flow-id="FL-001"><td>购卡</td></tr></main>"""
PROTOTYPE = """<main data-artifact="interactive-prototype">
<div data-page-id="P-001" data-fixture-id="DEMO-001">年卡 ¥1999</div>
<button data-action-id="A-001" data-page-id="P-001">立即购买</button>
<button data-action-id="A-001" data-page-id="P-001" data-state-kind="加载">加载</button>
<button data-action-id="A-002" data-page-id="P-002">查看订单</button></main>"""


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_session(base: Path, approve: bool = True, layout: str = "legacy") -> Path:
    """A Luz System session. layout: "legacy" = no raw/ (99-delivery/ at the root), "raw" = raw/ plus other files at the root,
    "new" = the root holds only the summary page and raw/ (the system design page is the summary page itself)."""
    session = base / "001-健身房"
    work = session if layout == "legacy" else session / "raw"
    (work / "01-system").mkdir(parents=True)
    (work / "03-prototype").mkdir()
    (work / "99-delivery").mkdir()
    (work / "01-system" / "03-system-architecture.html").write_text(ARCHITECTURE, encoding="utf-8")
    (work / "01-system" / "04-system-design.html").write_text(ARCHITECTURE, encoding="utf-8")
    (work / "03-prototype" / "interactive-prototype.html").write_text(PROTOTYPE, encoding="utf-8")
    (work / "03-prototype" / "acceptance.png").write_bytes(b"png")
    paths = {"architecture": "01-system/03-system-architecture.html", "system_design": "01-system/04-system-design.html",
             "prototype": "03-prototype/interactive-prototype.html"}
    if layout == "raw":
        (session / "BRIEF.md").write_text("会话简报", encoding="utf-8")
    if layout == "new":
        (session / "001-健身房.html").write_text(ARCHITECTURE, encoding="utf-8")
        paths["system_design"] = "001-健身房.html"  # published at the session root, not under raw/
        (work / "01-system" / "04-system-design.html").unlink()
    manifest = {"session_id": "SES-001", "title": "健身房", "status": "draft", "approvals_file": "99-delivery/APPROVALS.json",
                "stages": {name: {"path": path} for name, path in paths.items()}}
    (work / "99-delivery" / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")

    def artifact(path: str) -> Path:
        return session / path if layout == "new" and path == "001-健身房.html" else work / path

    approvals = {"schema_version": "2.0", "module_scope": {"status": "approved", "artifact_path": paths["architecture"],
                                                           "artifact_sha256": sha(artifact(paths["architecture"])),
                                                           "selected_modules": ["购卡支付"]}}
    for name, path in paths.items():
        approvals[name] = {"status": "approved" if approve else "pending", "artifact_path": path,
                           "artifact_sha256": sha(artifact(path)) if approve else None, "approved_by": "用户"}
    approvals["prototype"].update({"browser_acceptance_path": "03-prototype/acceptance.png",
                                   "browser_acceptance_sha256": sha(work / "03-prototype/acceptance.png")})
    (work / "99-delivery" / "APPROVALS.json").write_text(json.dumps(approvals, ensure_ascii=False), encoding="utf-8")
    return session


def run(*argv: str) -> tuple[int, dict]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = design_intake.main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else {})


class DesignIntakeTests(unittest.TestCase):
    def test_authorized_demo_sessions_are_not_taken_into_development(self) -> None:
        # A platform demo signed once before generation (Luz System approval_mode authorization) is for sales only.
        with tempfile.TemporaryDirectory() as temporary:
            session = make_session(Path(temporary))
            manifest_path = session / "99-delivery" / "MANIFEST.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["approval_mode"] = "authorization"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(design_intake.DesignError) as caught:
                design_intake.inspect_session(session)
            self.assertIn("只用于销售演示", str(caught.exception))
            manifest["approval_mode"] = "per_stage"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(design_intake.inspect_session(session)["counts"]["actions"], 2)

    def test_all_three_session_layouts_give_the_same_report(self) -> None:
        reports = {}
        for layout in ("legacy", "raw", "new"):
            with tempfile.TemporaryDirectory() as temporary:
                session = make_session(Path(temporary), layout=layout)
                report = design_intake.inspect_session(session)
                self.assertEqual(report["counts"]["actions"], 2, layout)
                self.assertTrue(all(state["hash_ok"] for state in report["stages"].values()), layout)
                self.assertEqual(report["selectedModules"], ["购卡支付"], layout)
                self.assertEqual(design_intake.readiness_errors(report, ["architecture", "system_design", "prototype"]), [], layout)
                code, _ = run("inspect", str(session), "--require", "architecture,system_design,prototype")
                self.assertEqual(code, 0, layout)
                reports[layout] = (report["counts"], sorted(report["ids"]["actions"]))
        self.assertEqual(reports["legacy"], reports["raw"])
        self.assertEqual(reports["legacy"], reports["new"])

    def test_new_session_publishes_its_summary_page_and_accepts_raw_as_the_argument(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            session = make_session(Path(temporary), layout="new")
            self.assertEqual(sorted(p.name for p in session.iterdir()), ["001-健身房.html", "raw"])
            report = design_intake.inspect_session(session)
            self.assertEqual(Path(report["published"]), session.resolve() / "001-健身房.html")
            self.assertIn("001-健身房.html", report["artifacts"])  # a stage file at the session root is found there
            from_raw = design_intake.inspect_session(session / "raw")
            self.assertEqual((from_raw["session"], from_raw["counts"]), (report["session"], report["counts"]))
            # a change to the published page after approval invalidates the approval, wherever the file sits
            (session / "001-健身房.html").write_text(ARCHITECTURE + "<p>改动</p>", encoding="utf-8")
            code, result = run("inspect", str(session), "--require", "system_design")
            self.assertEqual(code, 1)
            self.assertTrue(any("批准失效" in error for error in result["errors"]))

    def test_older_session_with_raw_and_files_at_the_root_still_works(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            session = make_session(Path(temporary), layout="raw")
            report = design_intake.inspect_session(session)
            self.assertEqual(report["counts"]["pages"], 2)
            self.assertIsNone(report["published"])  # no summary page was ever published there
            out = Path(temporary) / "contracts" / "design-bindings.json"
            self.assertEqual(run("bind", str(session), "--out", str(out))[0], 0)
            self.assertEqual(len(json.loads(out.read_text(encoding="utf-8"))["actions"]), 2)

    def test_folder_without_a_manifest_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / "raw").mkdir()
            with self.assertRaises(design_intake.DesignError):
                design_intake.inspect_session(Path(temporary))

    def test_inspect_extracts_ids_and_verifies_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            session = make_session(Path(temporary))
            report = design_intake.inspect_session(session)
            self.assertEqual(report["counts"]["actions"], 2)
            self.assertEqual(report["ids"]["actions"]["A-001"]["label"], "立即购买")
            self.assertEqual(report["ids"]["actions"]["A-001"]["context"]["data-page-id"], ["P-001"])
            self.assertIn("加载", report["ids"]["actions"]["A-001"]["context"]["data-state-kind"])
            self.assertIn("I-001", report["ids"]["integrations"])
            self.assertTrue(all(state["hash_ok"] for state in report["stages"].values()))
            code, _ = run("inspect", str(session), "--require", "architecture,system_design,prototype")
            self.assertEqual(code, 0)

    def test_changed_artifact_invalidates_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            session = make_session(Path(temporary))
            (session / "03-prototype" / "interactive-prototype.html").write_text(PROTOTYPE + "<p>改动</p>", encoding="utf-8")
            code, result = run("inspect", str(session), "--require", "prototype")
            self.assertEqual(code, 1)
            self.assertTrue(any("批准失效" in error for error in result["errors"]))

    def test_unapproved_design_cannot_be_bound(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            session = make_session(Path(temporary), approve=False)
            code, result = run("bind", str(session), "--out", str(Path(temporary) / "b.json"))
            self.assertEqual(code, 1)
            self.assertTrue(any("尚未批准" in error for error in result["errors"]))

    def test_bindings_and_frontend_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            session = make_session(base)
            out = base / "contracts" / "design-bindings.json"
            self.assertEqual(run("bind", str(session), "--out", str(out))[0], 0)
            bindings = json.loads(out.read_text(encoding="utf-8"))
            code, result = run("check", str(out))
            self.assertEqual(code, 1)  # 尚未填写
            self.assertTrue(any("A-001" in error for error in result["errors"]))

            for row in bindings["actions"]:
                row.update({"A-001": {"kind": "api", "api": "POST /api/v1/app/orders/{id}/pay"},
                            "A-002": {"kind": "navigate", "api": ""}}[row["id"]])
            bindings["entities"][0]["table"] = "orders"
            bindings["integrations"][0]["adapter"] = "wechat_pay.apiv3"
            for row in bindings["pages"]:
                row["route"] = "/pages/x"
            out.write_text(json.dumps(bindings, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(run("check", str(out))[0], 0)

            app = base / "miniprogram"
            (app / "pages" / "card").mkdir(parents=True)
            (app / "pages" / "card" / "index.wxml").write_text(
                '<view data-page-id="P-001"><button data-action-id="A-001">立即购买</button></view>', encoding="utf-8")
            code, result = run("check", str(out), "--frontend", str(app))
            self.assertEqual(code, 1)
            self.assertTrue(any("A-002" in e for e in result["errors"]))
            self.assertTrue(any("P-002" in e for e in result["errors"]))

            (app / "pages" / "result").mkdir()
            (app / "pages" / "result" / "index.wxml").write_text(
                '<view data-page-id="P-002"><button data-action-id="A-002">查看订单</button></view>', encoding="utf-8")
            code, result = run("check", str(out), "--frontend", str(app))
            self.assertEqual(code, 0, result)
            self.assertEqual(result["coverage"][str(app)]["actions"], "2/2")

            (app / "pages" / "card" / "data.js").write_text("import cards from './mock/cards'\n", encoding="utf-8")
            (app / "pages" / "card" / "extra.wxml").write_text('<button data-action-id="A-099">彩蛋</button>', encoding="utf-8")
            code, result = run("check", str(out), "--frontend", str(app))
            self.assertEqual(code, 1)
            self.assertTrue(any("mock" in e for e in result["errors"]))
            self.assertTrue(any("A-099" in e and "回到 Luz System" in e for e in result["errors"]))

    def test_rebinding_keeps_filled_rows_and_flags_removed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            session = make_session(base)
            report = design_intake.inspect_session(session)
            bindings = design_intake.build_bindings(report)
            bindings["actions"][0]["api"] = "POST /x"
            report["ids"]["actions"].pop("A-002")
            again = design_intake.build_bindings(report, bindings)
            rows = {row["id"]: row for row in again["actions"]}
            self.assertEqual(rows["A-001"]["api"], "POST /x")
            self.assertTrue(rows["A-002"]["removedFromDesign"])


if __name__ == "__main__":
    unittest.main()
