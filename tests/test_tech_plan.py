"""Technical-plan engine: lifecycle gates, research ingest, checklist, rendering safety, standards."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
# Research imports write to the knowledge base; keep tests away from the real knowledge/.
os.environ["LUZ_DEV_KNOWLEDGE"] = tempfile.mkdtemp(prefix="luz-knowledge-")
sys.path.insert(0, str(ROOT / "scripts"))

import build_standards  # noqa: E402
import tech_plan  # noqa: E402
sys.path.append(str(ROOT.parent / "Luz-Crawl/scripts"))
from test_crawl_preflight import complete_fixture, fixture  # noqa: E402

TEST_NOTE = "test-plan-note"


def use_test_notes(folder: Path, last_confirmed: str | None = None) -> Path:
    """Point the 本次沉淀 check at a temporary experience store holding one note confirmed today (or on the given date)."""
    import datetime

    notes = Path(folder) / "notes.json"
    day = last_confirmed or datetime.date.today().isoformat()
    notes.write_text(json.dumps({"schema_version": "1.0", "notes": [
        {"key": TEST_NOTE, "kind": "lesson", "text": "测试方案写入的经验", "uses": 1, "first_seen": day, "last_confirmed": day}]},
        ensure_ascii=False), encoding="utf-8")
    tech_plan.NOTES_FILE = notes
    return notes


_NOTES_DIR = tempfile.TemporaryDirectory(prefix="luz-notes-")
_REAL_NOTES = tech_plan.NOTES_FILE


def setUpModule() -> None:  # noqa: N802 - unittest hook
    use_test_notes(Path(_NOTES_DIR.name))


def tearDownModule() -> None:  # noqa: N802 - unittest hook
    tech_plan.NOTES_FILE = _REAL_NOTES
    _NOTES_DIR.cleanup()


def run(output: Path, *argv: str) -> int:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return tech_plan.main(["--output-root", str(output), *argv])


def load(output: Path, number: str = "01") -> dict:
    _, data_path = tech_plan.find_plan(number, output)
    return json.loads(data_path.read_text(encoding="utf-8"))


def save(output: Path, plan: dict, number: str = "01") -> None:
    html_path, data_path = tech_plan.find_plan(number, output)
    tech_plan.save_plan(plan, html_path, data_path)


def complete(plan: dict) -> dict:
    """Fill every section and checklist item the way an agent would before submitting."""
    for section in plan["sections"]:
        section["blocks"] = [block for block in section["blocks"] if block["type"] != "todo"]
        if not tech_plan.SECTION_LIBRARY[section["id"]].get("generated") and not section["blocks"]:
            section["blocks"] = [{"type": "p", "text": f"{section['title']}的做法已确定 [S1]。"}]
    for kind in ("rules", "baselines"):
        for item in plan["checklist"][kind]:
            item["status"] = "planned"
            item["note"] = "方案中已写明做法。"
    plan["research"]["sources"] = [
        {"id": f"S{i}", "title": f"来源{i}", "url": f"https://pay.weixin.qq.com/doc/v3/merchant/{i}", "tier": "official",
         "read": True, "status": "captured", "modules": ["payment", "face", "refund"], "evidence": "x", "excerpt": ""}
        for i in range(1, 8)
    ] + [{"id": "S8", "title": "开源同类系统", "url": "https://github.com/example/mall", "tier": "opensource",
          "read": True, "status": "captured", "modules": ["system"], "evidence": "x", "excerpt": ""},
         {"id": "S9", "title": "OWASP Cheat Sheet", "url": "https://cheatsheetseries.owasp.org/cheatsheets/x.html", "tier": "standard",
          "read": True, "status": "captured", "modules": list(tech_plan.research_tracks(plan)), "evidence": "x", "excerpt": ""}]
    plan["research"]["collections"] = [{"path": "x", "title": "x"}]
    try:
        _, data_path = tech_plan.find_plan(plan["number"], Path(plan["outputRoot"]))
        session = data_path.parent.parent
    except tech_plan.PlanError:
        session = Path(_NOTES_DIR.name) / "in-memory-plan"
    if plan.get("project"):
        complete_fixture(Path(plan["project"]["stateRoot"]), "luz-dev", "technical-plan")
        complete_fixture(Path(plan["project"]["stateRoot"]), "luz-dev", "implementation")
    else:
        complete_fixture(session, "luz-dev", "technical-plan")
        complete_fixture(session, "luz-dev", plan["mode"])
    for source in plan["research"]["sources"]:
        _, proof, _ = fixture(session / "raw/test-research" / source["id"], "luz-dev", source_url=source["url"])
        source["evidence"] = proof["sources"][0]["archive"]
    plan["design"] = plan.get("design") or {"skip": "测试夹具：设计接入在专门的测试中覆盖"}
    if not plan.get("customFeatures"):
        plan["customFeatures"] = [{"id": "CF-01", "name": "人脸入场", "description": "会员刷脸入场，可用会员码替代",
                                   "priority": "P0", "modules": ["face"], "source": "用户需求"}]
    # 采用的规则 and 本次沉淀, written after reading the rule cards and recording a note.
    plan["adoptedRules"] = plan.get("adoptedRules") or [
        {"rule": "engineering-rules.md › 工程规则", "how": "金额用分，状态只经状态机改变"},
        {"rule": "references/project-engineering.html#backend-layering", "how": "按用例管理事务，并测试失败回滚"},
    ]
    plan["sediment"] = plan.get("sediment") or [{"key": TEST_NOTE, "kind": "lesson", "text": "测试方案写入的经验"}]
    return plan


class LifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.output = Path(self.temp.name)
        self.assertEqual(run(self.output, "new", "健身房下单小程序", "--mode", "implementation",
                             "--project-type", "miniprogram,admin,backend", "--modules", "payment,refund,coupon,order,face"), 0)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_new_plan_has_data_file_and_derived_checklist(self) -> None:
        plan = load(self.output)
        rules = {item["id"] for item in plan["checklist"]["rules"]}
        self.assertIn("PAY-005", rules)
        self.assertIn("FACE-002", rules)
        self.assertIn("MKT-002", rules)
        self.assertNotIn("AGENT-001", rules)
        baselines = {item["id"] for item in plan["checklist"]["baselines"]}
        self.assertIn("BL-MP-07", baselines)
        self.assertIn("BL-AD-03", baselines)
        self.assertEqual(plan["status"], "draft")
        html = (self.output / "001-健身房下单小程序" / "001-健身房下单小程序.html").read_text(encoding="utf-8")
        self.assertIn('id="research-pending"', html)
        self.assertIn("尚未形成技术方案", html)
        self.assertNotIn("回调先验签", html)  # 初始化不把本地规范当成本阶段已调研的业务内容
        self.assertNotIn("PAY-005", html)  # 内部编号只在 plan.json
        self.assertTrue(html.split("<body>", 1)[1].lstrip().startswith('<main class="doc">\n<h1>'))

    def test_draft_cannot_be_submitted_or_pass_gate(self) -> None:
        self.assertEqual(run(self.output, "submit", "01"), 1)
        self.assertEqual(run(self.output, "gate", "01"), 1)
        errors, _ = tech_plan.check_plan(load(self.output), "review")
        self.assertTrue(any("待补全" in error for error in errors))
        self.assertTrue(any("Luz-Crawl" in error for error in errors))
        self.assertTrue(any("PAY-005" in error for error in errors))

    def test_full_lifecycle_and_hash_guard(self) -> None:
        save(self.output, complete(load(self.output)))
        self.assertEqual(run(self.output, "approve", "01", "--note", "用户：可以"), 2)  # not in review yet
        self.assertEqual(run(self.output, "submit", "01"), 0)
        self.assertEqual(run(self.output, "gate", "01"), 1)
        self.assertEqual(run(self.output, "approve", "01", "--note", "用户在对话中回复：方案通过"), 0)
        self.assertEqual(run(self.output, "gate", "01"), 0)

        # Editing the approved content without a revision breaks the gate.
        plan = load(self.output)
        plan["sections"][0]["blocks"].append({"type": "p", "text": "悄悄扩大范围"})
        save(self.output, plan)
        self.assertEqual(run(self.output, "gate", "01"), 1)

        # A recorded revision moves the plan back to review.
        self.assertEqual(run(self.output, "revise", "01", "--note", "增加团课预约"), 0)
        self.assertEqual(load(self.output)["status"], "revising")
        code, out, _ = run_out(self.output, "submit", "01")
        self.assertEqual(code, 1, out)
        self.assertTrue(any("工程规范" in e for e in json.loads(out)["errors"]))
        self.assertEqual(run(self.output, "rule", "01", "--rule", "references/project-engineering.html#backend-layering",
                             "--how", "复核预约用例的事务边界和超额拒绝"), 0)
        self.assertEqual(run(self.output, "submit", "01"), 0)
        self.assertEqual(run(self.output, "approve", "01", "--note", "用户：修订通过"), 0)
        self.assertEqual(run(self.output, "gate", "01"), 0)

    def test_delivery_evidence_does_not_break_approval(self) -> None:
        save(self.output, complete(load(self.output)))
        run(self.output, "submit", "01")
        run(self.output, "approve", "01", "--note", "用户：通过")
        self.assertEqual(run(self.output, "check", "01", "--stage", "delivery"), 1)
        self.assertEqual(run(self.output, "mark", "01", "PAY-005", "--status", "done"), 2)  # evidence required
        ids = [item["id"] for item in load(self.output)["checklist"]["rules"]]
        ids += [item["id"] for item in load(self.output)["checklist"]["baselines"]]
        self.assertEqual(run(self.output, "mark", "01", ",".join(ids), "--status", "done", "--evidence", "pytest 101 passed"), 0)
        self.assertEqual(run(self.output, "gate", "01"), 0)
        self.assertEqual(run(self.output, "check", "01", "--stage", "delivery"), 0)

    def test_blocking_decision_must_be_decided_before_approval(self) -> None:
        save(self.output, complete(load(self.output)))
        run(self.output, "decide", "01", "D1", "--question", "人脸用哪种方式？", "--option", "门禁厂商", "--option", "云人员库", "--blocking")
        self.assertEqual(run(self.output, "submit", "01"), 0)
        self.assertEqual(run(self.output, "approve", "01", "--note", "用户：通过"), 1)
        # Recording the user's decision changes reviewed content, so it goes back through submit.
        run(self.output, "decide", "01", "D1", "--choice", "门禁厂商人员库")
        self.assertEqual(run(self.output, "approve", "01", "--note", "用户：通过，人脸用门禁厂商"), 0)

    def test_legacy_research_skip_cannot_waive_source_requirements(self) -> None:
        plan = complete(load(self.output))
        plan["research"]["sources"] = []
        plan["research"]["collections"] = []
        for section in plan["sections"]:
            for block in section["blocks"]:
                if block.get("type") == "p":
                    block["text"] = block["text"].replace(" [S1]", "")
        save(self.output, plan)
        plan["research"]["skip"] = {"reason": "离线环境", "userConsent": True}
        before = load(self.output)
        self.assertEqual(run(self.output, "research", "01", "--skip", "离线环境", "--user-consent"), 2)
        self.assertEqual(load(self.output), before)
        errors, _ = tech_plan.check_plan(plan)
        self.assertTrue(any("跳过调研" in error for error in errors))
        self.assertTrue(any("已阅读来源" in error for error in errors))
        plan["research"]["skip"]["userConsent"] = False
        errors, _ = tech_plan.check_plan(plan)
        self.assertTrue(any("已阅读来源" in error for error in errors))

    def test_missing_source_reference_is_reported(self) -> None:
        plan = complete(load(self.output))
        plan["sections"][0]["blocks"] = [{"type": "p", "text": "结论 [S99]"}]
        errors, _ = tech_plan.check_plan(plan)
        self.assertIn("引用了不存在的来源 [S99]", errors)


def run_out(output: Path, *argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = tech_plan.main(["--output-root", str(output), *argv])
    return code, out.getvalue(), err.getvalue()


class RuleCardGateTests(unittest.TestCase):
    """Plans work from rule cards (raw/00-rules/), record 采用的规则 and 本次沉淀; submit and delivery refuse otherwise."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.output = Path(self.temp.name)
        use_test_notes(self.output)

    def tearDown(self) -> None:
        use_test_notes(Path(_NOTES_DIR.name))
        self.temp.cleanup()

    def new(self, *argv: str) -> dict:
        code, out, err = run_out(self.output, "new", *argv)
        self.assertEqual(code, 0, err)
        self.assertIn("规则卡", err)  # the agent is told to read the cards before anything else
        return json.loads(out)

    def rules_dir(self, number: str = "01") -> Path:
        _, data_path = tech_plan.find_plan(number, self.output)
        return data_path.parent / tech_plan.RULES_DIRNAME

    def test_new_plan_saves_the_cards_of_its_mode_and_project_types(self) -> None:
        payload = self.new("小程序商城", "--mode", "implementation", "--project-type", "miniprogram,backend", "--modules", "payment")
        expected = ["tech-plan", "backend-module", "api-data", "frontend-integration", "config-logging", "launch-compliance", "client-documents", "config-entry"]
        self.assertEqual(load(self.output)["ruleCards"], expected)
        self.assertEqual([Path(p).stem for p in payload["ruleCards"]], expected)
        self.assertEqual(sorted(p.stem for p in self.rules_dir().glob("*.md")), sorted(expected))
        for card in self.rules_dir().glob("*.md"):
            self.assertTrue(tech_plan.rule_cards.card_is_current(card))
        plan = load(self.output)
        self.assertEqual((plan["adoptedRules"], plan["sediment"]), ([], []))
        self.new("巡检", "--mode", "review", "--project-type", "backend")
        self.assertEqual(load(self.output, "02")["ruleCards"], ["tech-plan", "review-diagnose"])
        self.new("智能体", "--mode", "implementation", "--card", "agent-service")
        self.assertEqual(load(self.output, "03")["ruleCards"], ["tech-plan", "agent-service"])
        # An unknown kind fails before a folder is reserved.
        self.assertEqual(run(self.output, "new", "未知卡", "--mode", "analysis", "--card", "nope"), 2)
        self.assertEqual(sorted(p.name[:3] for p in self.output.iterdir() if p.is_dir()), ["001", "002", "003"])  # nothing was reserved for the unknown card
        # Agent-platform modules named in --modules bring their own cards (queue, scheduler, rules, workflow, ...).
        self.new("智能体平台", "--mode", "implementation", "--project-type", "agent", "--modules", "agent-queue,scheduler,rules,workflow,knowledge-base")
        platform = load(self.output, "04")["ruleCards"]
        self.assertEqual(platform[:3], ["tech-plan", "agent-service", "agent-runtime"])
        for kind in ("agent-queue", "agent-scheduler", "agent-rules", "agent-workflow", "agent-knowledge"):
            self.assertIn(kind, platform)

    def test_rendered_page_keeps_template_notes_and_process_records_off(self) -> None:
        self.new("页面", "--mode", "analysis")
        save(self.output, complete(load(self.output)))
        html = (self.output / "001-页面" / "001-页面.html").read_text(encoding="utf-8")
        self.assertNotIn("context.py", html)
        self.assertNotIn("<!--", html)
        self.assertNotIn("工程规则", html)  # 采用的规则 stay in plan.json
        self.assertNotIn(TEST_NOTE, html)  # so does 本次沉淀

    def test_new_plan_requires_a_real_engineering_section_at_gates(self) -> None:
        payload = self.new("队列处理", "--mode", "implementation", "--project-type", "backend", "--modules", "payment")
        reference = "references/project-engineering.html"
        self.assertEqual(Path(payload["engineeringReference"]), ROOT / reference)
        plan = complete(load(self.output))
        plan["adoptedRules"] = [{"rule": "engineering-rules.md › 工程规则", "how": "按用例管理事务"}]
        save(self.output, plan)

        for command in (("submit", "01"), ("gate", "01"), ("check", "01", "--stage", "delivery")):
            code, out, _ = run_out(self.output, *command)
            self.assertEqual(code, 1)
            self.assertTrue(any(reference in e for e in json.loads(out)["errors"]), out)
        code, _, err = run_out(self.output, "rule", "01", "--rule", f"{reference}#missing", "--how", "示例")
        self.assertEqual(code, 2, err)
        code, out, _ = run_out(self.output, "rule", "01", "--rule", f"{reference}#section-2", "--how", "受理后返回 202，按任务 ID 回查状态")
        self.assertEqual(code, 0)
        self.assertNotIn("warning", json.loads(out))
        code, out, _ = run_out(self.output, "submit", "01")
        self.assertEqual(code, 0, out)

    def test_submit_refuses_without_current_cards_adopted_rules_or_sediment(self) -> None:
        self.new("健身房", "--mode", "implementation", "--project-type", "backend", "--modules", "payment")
        plan = complete(load(self.output))
        plan["adoptedRules"], plan["sediment"] = [], []
        save(self.output, plan)
        code, out, _ = run_out(self.output, "submit", "01")
        errors = json.loads(out)["errors"]
        self.assertEqual(code, 1)
        self.assertTrue(any("采用的规则为空" in e and "tech_plan.py rule 001" in e for e in errors), errors)
        self.assertTrue(any("本次沉淀为空" in e and "record_experience.py note" in e for e in errors), errors)

        # 采用的规则: a label copied from a card is accepted silently; anything else gets a warning.
        code, out, _ = run_out(self.output, "rule", "01", "--rule", "engineering-rules.md › 工程规则", "--how", "金额用分")
        self.assertEqual(code, 0)
        self.assertNotIn("warning", json.loads(out))
        code, out, _ = run_out(self.output, "rule", "01", "--rule", "随便写的规则", "--how", "x")
        self.assertIn("warning", json.loads(out))
        self.assertEqual(run(self.output, "rule", "01", "--remove", "随便写的规则"), 0)
        self.assertEqual(run(self.output, "rule", "01", "--rule", "只有规则"), 2)
        self.assertEqual(load(self.output)["adoptedRules"], [{"rule": "engineering-rules.md › 工程规则", "how": "金额用分"}])

        # 本次沉淀: only keys that exist in the experience store.
        self.assertEqual(run(self.output, "sediment", "01", "--key", "never-written"), 2)
        self.assertEqual(run(self.output, "sediment", "01", "--key", TEST_NOTE), 0)
        self.assertEqual(load(self.output)["sediment"][0]["kind"], "lesson")

        # A missing or out-of-date card blocks submission and names the command to regenerate it.
        card = self.rules_dir() / "backend-module.md"
        card.unlink()
        code, out, _ = run_out(self.output, "submit", "01")
        self.assertEqual(code, 1)
        self.assertTrue(any("backend-module.md" in e and "context.py backend-module --session" in e for e in json.loads(out)["errors"]))
        tech_plan.rule_cards.save_card(self.rules_dir().parent, "backend-module")
        first, rest = card.read_text(encoding="utf-8").split("\n", 1)
        card.write_text(first.replace(first[19:31], "000000000000") + "\n" + rest, encoding="utf-8")
        code, out, _ = run_out(self.output, "submit", "01")
        self.assertTrue(any("已过期" in e for e in json.loads(out)["errors"]))
        tech_plan.rule_cards.save_card(self.rules_dir().parent, "backend-module")
        self.assertEqual(run(self.output, "rule", "01", "--rule", "references/project-engineering.html#backend-layering",
                             "--how", "由 Service 管理事务并验证失败回滚"), 0)
        self.assertEqual(run(self.output, "submit", "01"), 0)

    def test_sediment_must_be_dated_this_plan_and_delivery_needs_a_fresh_note(self) -> None:
        self.new("对账", "--mode", "implementation", "--project-type", "backend", "--modules", "payment")
        save(self.output, complete(load(self.output)))
        use_test_notes(self.output, last_confirmed="2020-01-01")  # a note last confirmed before the plan began
        code, out, _ = run_out(self.output, "submit", "01")
        self.assertEqual(code, 1)
        self.assertTrue(any("早于本方案创建日" in e for e in json.loads(out)["errors"]))
        use_test_notes(self.output)
        self.assertEqual(run(self.output, "submit", "01"), 0)
        self.assertEqual(run(self.output, "approve", "01", "--note", "用户：通过"), 0)
        self.assertEqual(run(self.output, "gate", "01"), 0)
        ids = [item["id"] for kind in ("rules", "baselines") for item in load(self.output)["checklist"][kind]]
        self.assertEqual(run(self.output, "mark", "01", ",".join(ids), "--status", "done", "--evidence", "pytest 全绿"), 0)
        self.assertEqual(run(self.output, "check", "01", "--stage", "delivery"), 0)
        # Building and launching is a later call: delivery wants a note confirmed on or after the approval day.
        plan = load(self.output)
        plan["approval"]["at"] = "2999-01-01T00:00:00+08:00"
        save(self.output, plan)
        code, out, _ = run_out(self.output, "check", "01", "--stage", "delivery")
        self.assertEqual(code, 1)
        self.assertTrue(any("交付前还要沉淀" in e for e in json.loads(out)["errors"]))
        use_test_notes(self.output, last_confirmed="2999-01-01")
        self.assertEqual(run(self.output, "check", "01", "--stage", "delivery"), 0)
        self.assertEqual(run(self.output, "gate", "01"), 0)  # process records are outside the approval hash

    def test_plans_from_before_rule_cards_are_only_reminded_at_delivery(self) -> None:
        self.new("旧方案", "--mode", "implementation", "--project-type", "backend", "--modules", "payment")
        save(self.output, complete(load(self.output)))
        run(self.output, "submit", "01")
        run(self.output, "approve", "01", "--note", "用户：通过")
        ids = [item["id"] for kind in ("rules", "baselines") for item in load(self.output)["checklist"][kind]]
        run(self.output, "mark", "01", ",".join(ids), "--status", "done", "--evidence", "pytest 全绿")
        plan = load(self.output)
        for key in ("ruleCards", "engineeringReference", "adoptedRules", "sediment"):
            plan.pop(key)
        save(self.output, plan)
        for card in self.rules_dir().glob("*.md"):
            card.unlink()
        code, out, _ = run_out(self.output, "check", "01", "--stage", "delivery")
        result = json.loads(out)
        self.assertEqual(code, 0, result["errors"])
        self.assertTrue(any("规则卡" in w for w in result["warnings"]))
        self.assertTrue(any("本次沉淀" in w for w in result["warnings"]))
        self.assertEqual(run(self.output, "gate", "01"), 0)


class ArchetypeTests(unittest.TestCase):
    def test_archetype_adds_modules_queries_and_requires_open_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            self.assertEqual(run(base, "new", "健身房系统", "--mode", "implementation", "--project-type", "backend",
                                 "--archetype", "booking", "--modules", "face"), 0)
            plan = load(base)
            self.assertEqual(plan["archetypes"], ["booking"])
            for module in ("face", "reservation", "recharge", "order", "payment"):
                self.assertIn(module, plan["modules"])
            self.assertEqual(plan["modules"][0], "face")  # explicit modules first
            queries = tech_plan.build_research_queries(plan)
            self.assertTrue(any(q["reason"].startswith("system:") for q in queries))
            self.assertTrue(any(q["reason"].startswith("reservation:") for q in queries))
            complete(plan)
            plan["research"]["sources"] = [s for s in plan["research"]["sources"] if s["tier"] != "opensource"]
            errors, _ = tech_plan.check_plan(plan)
            self.assertTrue(any("开源参考" in error for error in errors))

    def test_unknown_archetype_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(run(Path(temporary), "new", "x", "--mode", "implementation", "--archetype", "spaceship"), 2)


class DesignAndLaunchTests(unittest.TestCase):
    def test_frontend_plan_needs_design_session_and_has_launch_section(self) -> None:
        sys.path.insert(0, str(ROOT / "tests"))
        from test_design_intake import make_session  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "健身房", "--mode", "implementation", "--project-type", "miniprogram,backend", "--modules", "deploy,legal,compliance")
            plan = load(base)
            self.assertIn("launch", [section["id"] for section in plan["sections"]])
            rules = {item["id"] for item in plan["checklist"]["rules"]}
            for rule in ("INT-001", "INT-002", "OPS-003", "LEGAL-001", "COMP-001", "LIC-001"):
                self.assertIn(rule, rules)
            plan = complete(plan)
            plan["design"] = {}
            # 前端地址在方案批准后才给：审核时只提醒，开发门禁才拒绝
            errors, warnings = tech_plan.check_plan(plan)
            self.assertFalse(any("前端地址" in error for error in errors))
            self.assertTrue(any("前端地址" in warning for warning in warnings))
            errors, _ = tech_plan.check_plan(plan, "development")
            self.assertTrue(any("前端地址" in error for error in errors))

            session = make_session(base / "design")
            self.assertEqual(run(base, "design", "01", "--session", str(session)), 0)
            plan = load(base)
            self.assertEqual(plan["design"]["counts"]["actions"], 2)
            self.assertEqual(plan["design"]["errors"], [])
            html = (base / "001-健身房" / "001-健身房.html").read_text(encoding="utf-8")
            self.assertNotIn("哈希", html)  # 设计批准状态留在 plan.json，不写进页面
            _, data_path = tech_plan.find_plan("01", base)
            self.assertTrue((data_path.parent / "design-intake.json").is_file())

            frontend = base / "apps" / "miniprogram"
            frontend.mkdir(parents=True)
            self.assertEqual(run(base, "design", "01", "--session", str(session), "--frontend", str(frontend)), 0)
            self.assertEqual(load(base)["design"]["frontend"], [{"path": str(frontend), "exists": True}])
            run(base, "design", "01", "--frontend", str(base / "missing"))
            errors, _ = tech_plan.check_plan(load(base), "development")
            self.assertTrue(any("前端目录不存在" in error for error in errors))

    def test_backend_only_plan_has_no_design_requirement(self) -> None:
        plan = tech_plan.new_plan_data(number="01", topic="t", mode="implementation", summary="s",
                                       project_types=["backend"], modules=[], output_root=Path("."))
        plan = complete(plan)
        plan.pop("design")
        errors, _ = tech_plan.check_plan(plan)
        self.assertFalse(any("前端地址" in error for error in errors))


class FeatureTests(unittest.TestCase):
    def test_features_section_lists_base_and_custom(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "健身房管理系统", "--mode", "implementation", "--project-type", "miniprogram,admin,backend")
            plan = load(base)
            self.assertEqual([s["id"] for s in plan["sections"]][:2], ["overview", "features"])
            errors, _ = tech_plan.check_plan(plan)
            self.assertTrue(any("定制功能" in e for e in errors))
            complete_fixture(base / "001-健身房管理系统", "luz-dev", "technical-plan")
            self.assertEqual(run(base, "feature", "01", "--name", "人脸入场", "--desc", "会员刷脸入场，可用会员码替代",
                                 "--priority", "P0", "--module", "face"), 0)
            self.assertEqual(run(base, "feature", "01", "--name", "抽奖", "--desc", "消费后抽奖", "--module", "lottery"), 0)
            plan = load(base)
            self.assertEqual([f["id"] for f in plan["customFeatures"]], ["CF-01", "CF-02"])
            self.assertIn("face", plan["modules"])
            self.assertIn("FACE-002", {r["id"] for r in plan["checklist"]["rules"]})  # 模块带出相应规范
            html = (base / "001-健身房管理系统" / "001-健身房管理系统.html").read_text(encoding="utf-8")
            for text in ("基础功能", "定制功能", "微信登录与会话保持", "个人中心：资料查看与修改", "用户管理", "订单列表", "人脸入场"):
                self.assertIn(text, html)
            self.assertEqual(run(base, "feature", "01", "--remove", "CF-02"), 0)
            self.assertEqual(len(load(base)["customFeatures"]), 1)


class LayoutTests(unittest.TestCase):
    def test_session_folder_holds_html_and_raw(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "03-旧方案.html").write_text("<html></html>", encoding="utf-8")
            run(base, "new", "健身房管理系统", "--mode", "implementation", "--project-type", "backend")
            folder = base / "004-健身房管理系统"
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["004-健身房管理系统.html", "raw"])
            self.assertTrue((folder / "raw" / "plan.json").is_file())
            self.assertEqual(run(base, "research", "04", "--build"), 0)  # 04 and 004 both find it
            self.assertTrue((folder / "raw" / "research-plan.json").is_file())
            self.assertEqual(run(base, "check", str(folder / "004-健身房管理系统.html")), 1)  # resolves by HTML path
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["004-健身房管理系统.html", "raw"])  # logs and inputs stay in raw/

    def test_new_sessions_use_three_digit_numbers_that_count_earlier_two_digit_ones(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            self.assertEqual(tech_plan.next_sequence(base), 1)
            (base / "06-旧会话" / "raw").mkdir(parents=True)  # earlier format NN-主题
            (base / "12-更旧的平铺页.html").write_text("<html></html>", encoding="utf-8")
            (base / "readme.txt").write_text("not a session", encoding="utf-8")
            self.assertEqual(tech_plan.next_sequence(base), 13)
            run(base, "new", "第一个", "--mode", "analysis")
            run(base, "new", "第二个", "--mode", "analysis")
            self.assertEqual(sorted(p.name for p in base.iterdir() if p.is_dir()), ["013-第一个", "014-第二个", "06-旧会话"])
            (base / "013-第一个").rename(base / "020-第一个")  # numbers are never reused and gaps are not filled
            self.assertEqual(tech_plan.next_sequence(base), 21)
            self.assertEqual(tech_plan.sequence_of("06-旧会话"), tech_plan.sequence_of("006-旧会话"))

    def test_plan_numbers_find_two_and_three_digit_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "老方案", "--mode", "analysis")
            folder = base / "001-老方案"
            old = base / "06-老方案"  # a session made before the three-digit format
            folder.rename(old)
            (old / "001-老方案.html").rename(old / "06-老方案.html")
            for reference in ("06", "6", "006", "06-老方案", str(old), str(old / "06-老方案.html"), str(old / "raw" / "plan.json")):
                html_path, data_path = tech_plan.find_plan(reference, base)
                self.assertEqual((html_path, data_path), (old / "06-老方案.html", old / "raw" / "plan.json"), reference)
            self.assertEqual(run(base, "check", "006"), 1)  # commands accept either width; the draft only fails its content checks
            self.assertEqual(run(base, "revise", "6", "--note", "旧序号会话仍可修订"), 0)
            run(base, "new", "新方案", "--mode", "analysis")
            self.assertEqual(tech_plan.find_plan("7", base)[1], base / "007-新方案" / "raw" / "plan.json")
            self.assertEqual(tech_plan.find_plan("007", base)[1], base / "007-新方案" / "raw" / "plan.json")
            with self.assertRaises(tech_plan.PlanError):
                tech_plan.find_plan("8", base)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(tech_plan.main(["--output-root", str(base), "list"]), 0)
            self.assertEqual([item["topic"] for item in json.loads(out.getvalue())["plans"]], ["老方案", "新方案"])  # numeric, not alphabetic, order

    def test_new_session_and_its_plan_page_pass_the_output_layout_check(self) -> None:
        import check_output_layout

        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "健身房下单小程序", "--mode", "implementation", "--project-type", "miniprogram,admin,backend")
            folder = base / "001-健身房下单小程序"
            self.assertEqual(check_output_layout.check_session(folder, False), ([], []))
            self.assertEqual(check_output_layout.main(["session", str(folder)]), 0)
            page = (folder / "001-健身房下单小程序.html").read_text(encoding="utf-8")
            self.assertIn('<html lang="zh-CN">', page)
            self.assertIn('rel="icon"', page)
            self.assertEqual(page.count("<h1>"), 1)
            self.assertNotIn("user-scalable", page)
            self.assertIn("luz-md-type:start", page)  # text hierarchy of the shared md-type block (body 18 desktop, 16 phone)
            # submit and delivery refuse a session whose root carries more than raw/ and the page
            (folder / "run.log").write_text("过程文件放错了位置", encoding="utf-8")
            plan = load(base, "1")
            _, data_path = tech_plan.find_plan("1", base)
            self.assertTrue(any("run.log" in e for e in tech_plan.layout_problems(plan, data_path)))
            self.assertTrue(any("run.log" in e for e in tech_plan.process_problems(plan, data_path, "review")[0]))
            self.assertTrue(any("run.log" in e for e in tech_plan.process_problems(plan, data_path, "delivery")[0]))
            # a session in the earlier format keeps its layout and is not held to the new one
            (folder / "run.log").rename(base / "run.log")
            older = base / "09-旧方案"
            folder.rename(older)
            (older / "001-健身房下单小程序.html").rename(older / "09-旧方案.html")
            (older / "run.log").write_text("旧版会话根目录里的日志", encoding="utf-8")
            self.assertEqual(tech_plan.layout_problems(plan, older / "raw" / "plan.json"), [])

    def test_crawl_collection_names_with_either_number_separator_match(self) -> None:
        for name in ("001-Luz-Dev 013 官方原文", "001_Luz-Dev 013 官方原文", "Luz-Dev 013 官方原文"):
            self.assertEqual(tech_plan.LEADING_NUMBER.sub("", name), "Luz-Dev 013 官方原文")

    def test_migrate_layout_moves_old_plans(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "迁移示例", "--mode", "analysis")
            folder = base / "001-迁移示例"
            # 构造旧结构：平铺 HTML + _data/
            (base / "_data" / "001-迁移示例").mkdir(parents=True)
            for item in (folder / "raw").iterdir():
                item.replace(base / "_data" / "001-迁移示例" / item.name)
            (folder / "001-迁移示例.html").replace(base / "001-迁移示例.html")
            (folder / "raw").rmdir()
            folder.rmdir()
            (base / "02-只有页面.html").write_text("<html></html>", encoding="utf-8")
            self.assertEqual(run(base, "migrate-layout"), 0)
            self.assertTrue((folder / "raw" / "plan.json").is_file())
            self.assertTrue((folder / "001-迁移示例.html").is_file())
            self.assertFalse((base / "_data").exists())
            self.assertTrue((base / "02-只有页面" / "02-只有页面.html").is_file())
            self.assertEqual(run(base, "adopt", "02", "--mode", "analysis"), 0)
            self.assertTrue((base / "02-只有页面" / "raw" / "legacy.html").is_file())
            self.assertTrue((base / "02-只有页面" / "raw" / "plan.json").is_file())
            self.assertEqual(load(base, "2")["number"], "02")  # an adopted earlier plan keeps its two-digit number


class ProjectPlanTests(unittest.TestCase):
    """A plan made for a Luz-Project project is a working plan: its page and raw/ stay in the session, nothing is written into the project's docs (those files are
    Luz-Project's, made by project.py document) and no plan-level approval is asked for or recorded."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.out, self.codes = root / "out", root / "codes"
        self.project = self.codes / "014-示例项目"
        self.docs = self.project / "docs" / "02-产品开发"
        self.docs.mkdir(parents=True)
        (self.docs / "05-后端设计规范.html").write_text("<html></html>", encoding="utf-8")
        self.lp = root / "lp"  # the Luz-Project output root
        self.state = self.lp / "014-示例项目" / "raw"  # the state root: the Luz-Project session's raw/
        self.state.mkdir(parents=True)
        (self.state / "project.json").write_text(json.dumps({"name": "示例项目", "deliver_root": str(self.project)}, ensure_ascii=False), encoding="utf-8")
        complete_fixture(self.state, "luz-dev", "technical-plan")
        patches = [mock.patch.object(tech_plan.project_link, "PROJECT_OUTPUT", self.lp), mock.patch.dict(os.environ)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("LUZ_PROJECT_ROOT", None)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def new(self, *argv: str) -> dict:
        code, out, err = run_out(self.out, "new", *argv)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def docs_snapshot(self) -> dict[str, str]:
        return {str(p.relative_to(self.project)): p.read_text(encoding="utf-8") for p in sorted(self.project.rglob("*")) if p.is_file()}

    def test_commercial_plan_reads_joint_design_evidence_and_checks_project_gate(self) -> None:
        manifest_file = self.state / "project.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        manifest.update(workflow="commercial-v1", stages=[{"id": "design", "owner": "luz-system",
                                                          "contributors": ["luz-dev", "luz-design"]}])
        manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
        import crawl_preflight
        crawl_preflight.run(self.state, "luz-system", "已确认范围", research="local", stage="design")
        self.new("联合技术方案", "--mode", "implementation", "--project-type", "backend", "--project", str(self.state))
        plan = load(self.out)
        self.assertTrue(any("技术实现需要真实搜索" in e for e in tech_plan.plan_crawl_errors(plan, self.out)))
        complete_fixture(self.state, "luz-system", "design")
        crawl_preflight.run(self.state, "luz-dev", "本地工作记录", research="local", reason="内部草稿", stage="design")
        self.assertEqual(tech_plan.plan_crawl_errors(plan, self.out), [])
        self.assertIn("第二批", tech_plan.project_note(plan))
        errors, _ = tech_plan.check_plan(plan, "development")
        self.assertTrue(errors, "A missing project baseline must block implementation")

    def test_a_project_plan_writes_nothing_into_the_project_and_keeps_its_page_in_the_session(self) -> None:
        import check_output_layout

        before = self.docs_snapshot()
        code, out, err = run_out(self.out, "new", "项目方案", "--mode", "analysis", "--project", str(self.state))
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        session = self.out / "001-项目方案"
        self.assertEqual(Path(payload["path"]), session / "001-项目方案.html")
        self.assertEqual(sorted(p.name for p in session.iterdir()), ["001-项目方案.html", "raw"])
        self.assertEqual(self.docs_snapshot(), before, "no file in the project changed or appeared: no docs page, no reserved number")
        self.assertEqual([p.name for p in self.project.iterdir()], ["docs"])
        link = load(self.out)["project"]
        self.assertEqual(link, {"stateRoot": str(self.state.resolve()), "deliverRoot": str(self.project)})
        self.assertEqual(payload["project"], link)
        self.assertNotIn("summaryPage", payload)
        # the note names the Luz-Project command that makes the docs files, on stdout (JSON) and on stderr
        for note in (payload["projectNote"], err):
            self.assertIn("project.py document", note)
            self.assertIn(str(self.state.resolve()), note)
            self.assertIn("technical-plan|implementation --file <spec.json>", note)
            self.assertIn("references/dev-documents.md", note)
            self.assertIn("approve --doc", note)
        page = (session / "001-项目方案.html").read_text(encoding="utf-8")
        self.assertEqual(page.count("<h1>"), 1)
        self.assertIn("<h1>项目方案</h1>", page)
        self.assertEqual(check_output_layout.check_session(session, False), ([], []))
        self.assertEqual(check_output_layout.check_project(self.project), ([], []))
        # every later save rewrites the session page only
        self.assertEqual(run(self.out, "revise", "1", "--note", "补充范围"), 0)
        self.assertEqual(run(self.out, "render", "1", "--sync"), 0)
        self.assertEqual(self.docs_snapshot(), before)
        self.assertEqual(tech_plan.find_plan("001", self.out)[0], session / "001-项目方案.html")

    def test_project_is_found_from_the_session_the_project_folder_or_the_environment(self) -> None:
        before = self.docs_snapshot()
        self.new("一", "--mode", "analysis", "--project", str(self.lp / "014-示例项目"))  # the Luz-Project session folder
        self.new("二", "--mode", "analysis", "--project", str(self.project))  # the project folder → <Luz-Project output>/<name>/raw
        os.environ["LUZ_PROJECT_ROOT"] = str(self.state)
        self.new("三", "--mode", "analysis")  # LUZ_PROJECT_ROOT is the state root
        for number in ("1", "2", "3"):
            self.assertEqual(load(self.out, number)["project"]["stateRoot"], str(self.state.resolve()))
        self.assertEqual(self.docs_snapshot(), before)
        del os.environ["LUZ_PROJECT_ROOT"]
        self.new("四", "--mode", "analysis")  # nothing given: a standalone plan
        self.assertTrue((self.out / "004-四" / "004-四.html").is_file())
        self.assertNotIn("project", load(self.out, "4"))
        self.assertNotIn("projectNote", self.new("五", "--mode", "analysis"))

    def test_older_project_without_deliver_root_gets_nothing_written_either(self) -> None:
        older = self.codes / "007-旧项目"
        (older / "docs").mkdir(parents=True)
        (older / "project.json").write_text("{}", encoding="utf-8")  # state and results in one folder
        self.new("旧项目方案", "--mode", "analysis", "--project", str(older))
        self.assertEqual(sorted(p.name for p in older.rglob("*")), ["docs", "project.json"])
        self.assertEqual(load(self.out)["project"], {"stateRoot": str(older.resolve()), "deliverRoot": str(older.resolve())})

    def test_unknown_project_fails_before_a_session_is_reserved(self) -> None:
        code, _, err = run_out(self.out, "new", "没有项目", "--mode", "analysis", "--project", str(self.codes / "099-不存在"))
        self.assertEqual(code, 2)
        self.assertIn("project.json", err)
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_project_link_resolves_every_way_of_naming_a_project(self) -> None:
        link = tech_plan.project_link
        for reference in (self.state, self.lp / "014-示例项目", self.project):
            self.assertEqual(link.state_root_of(reference), self.state.resolve())
        found = link.locate(self.state)
        self.assertEqual((found["deliverRoot"], found["name"]), (self.project, "014-示例项目"))
        self.assertEqual(link.crawl_session_of(self.state.resolve()), (self.lp / "014-示例项目").resolve())  # raw/00-crawl of the Luz-Project session
        older = self.codes / "007-旧项目"
        older.mkdir()
        (older / "project.json").write_text("{}", encoding="utf-8")
        self.assertEqual(link.crawl_session_of(link.state_root_of(older)), older.resolve())  # an older project root is its own state root
        self.assertEqual(link.deliver_root_of(older.resolve(), {}), older.resolve())
        self.assertEqual(link.project_of_file(self.project / "docs" / "03-验收交付" / "x.pdf"), self.state.resolve())
        self.assertIsNone(link.project_of_file(self.codes / "elsewhere" / "x.pdf"))
        with self.assertRaises(link.ProjectError):
            link.state_root_of(self.codes / "099-不存在")

    def test_a_failed_creation_leaves_no_session_and_the_project_untouched(self) -> None:
        before = self.docs_snapshot()
        code, _, err = run_out(self.out, "new", "失败", "--mode", "implementation", "--archetype", "不存在", "--project", str(self.state))
        self.assertEqual(code, 2, err)
        self.assertEqual([p for p in self.out.iterdir() if p.is_dir()], [])
        self.assertEqual(self.docs_snapshot(), before)
        self.new("成功", "--mode", "analysis", "--project", str(self.state))  # the number is free again
        self.assertTrue((self.out / "001-成功").is_dir())
        self.assertEqual(self.docs_snapshot(), before)

    def test_project_plan_goes_through_review_without_a_plan_approval_and_the_user_approves_in_luz_project(self) -> None:
        self.new("项目评审", "--mode", "implementation", "--project-type", "backend", "--modules", "payment", "--project", str(self.state))
        save(self.out, complete(load(self.out)))
        before = self.docs_snapshot()
        code, out, err = run_out(self.out, "submit", "1")
        self.assertEqual(code, 0, out + err)
        result = json.loads(out)
        self.assertEqual(Path(result["path"]), self.out / "001-项目评审" / "001-项目评审.html")
        self.assertIn("project.py document", result["projectNote"])
        # the plan-level approval is not recorded here: the user's approval is Luz-Project's, file by file
        code, out, err = run_out(self.out, "approve", "1", "--note", "用户说通过")
        self.assertEqual(code, 2)
        self.assertIn("项目任务不在这里记录批准", err)
        self.assertIn("approve <项目> <阶段> --doc", err)
        plan = load(self.out)
        self.assertEqual((plan["status"], plan["approval"]), ("in-review", None))
        # ... and not demanded either: the development gate and the delivery check do not ask for it, they say whose job it is
        for argv in (("gate", "1"), ("check", "1", "--stage", "delivery")):
            code, out, err = run_out(self.out, *argv)
            payload = json.loads(out)
            self.assertFalse([e for e in payload["errors"] if "批准" in e], payload["errors"])
            self.assertTrue(any("本命令不核对方案批准" in w and "project.py gate <项目> implementation" in w for w in payload["warnings"]), payload["warnings"])
        self.assertEqual(self.docs_snapshot(), before)
        # a stray file in the session root still blocks the next submit
        (self.out / "001-项目评审" / "stray.txt").write_text("x", encoding="utf-8")
        errors = tech_plan.process_problems(load(self.out), self.out / "001-项目评审" / "raw" / "plan.json", "review")[0]
        self.assertTrue(any("stray.txt" in e for e in errors))

    def test_a_standalone_plan_keeps_its_own_approval_gate(self) -> None:
        self.new("独立评审", "--mode", "implementation", "--project-type", "backend", "--modules", "payment")
        code, out, _ = run_out(self.out, "gate", "1")
        errors = json.loads(out)["errors"]
        self.assertEqual(code, 1)
        self.assertTrue(any("用户批准前不得开始开发" in e for e in errors), errors)
        save(self.out, complete(load(self.out)))
        self.assertEqual(run(self.out, "submit", "1"), 0)
        code, out, err = run_out(self.out, "approve", "1", "--note", "用户说通过")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(load(self.out)["status"], "approved")

    def test_a_plan_made_before_the_change_is_still_found_by_its_docs_page_but_that_page_is_no_longer_written(self) -> None:
        self.new("早先方案", "--mode", "analysis")
        page = self.docs / "06-早先方案.html"
        page.write_text("<html>OLD PAGE</html>", encoding="utf-8")
        plan = load(self.out)
        plan["project"] = {"stateRoot": str(self.state.resolve()), "deliverRoot": str(self.project), "page": "docs/02-产品开发/06-早先方案.html"}
        save(self.out, plan)
        self.assertEqual(tech_plan.find_plan(str(page), self.out)[1], self.out / "001-早先方案" / "raw" / "plan.json")  # still found by that path
        self.assertEqual(run(self.out, "revise", "1", "--note", "再改一次"), 0)
        self.assertEqual(page.read_text(encoding="utf-8"), "<html>OLD PAGE</html>", "never rewritten")
        self.assertEqual(load(self.out)["revisions"][-1]["change"], "再改一次")
        self.assertIn("<h1>早先方案</h1>", (self.out / "001-早先方案" / "001-早先方案.html").read_text(encoding="utf-8"), "the session page is the plan page")


class ResearchRunnerTests(unittest.TestCase):
    def test_queries_are_interleaved_by_site(self) -> None:
        queries = [{"platform": p, "query": f"{p}{i}", "reason": "x:y"} for p in ("csdn", "bing") for i in range(3)]
        ordered = tech_plan.interleave_by_platform(queries)
        self.assertEqual([q["platform"] for q in ordered], ["csdn", "bing"] * 3)

    def test_cooled_searches_are_retried_and_done_ones_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "库存调研", "--mode", "implementation", "--project-type", "backend", "--modules", "inventory")
            plan = load(base)
            queries = tech_plan.build_research_queries(plan)
            done, cooled = queries[0], queries[1]
            collection = base / "crawl" / "001_x"
            (collection / "raw").mkdir(parents=True)
            index = {"title": "x", "results": [
                {**done, "status": "captured", "candidates": [{"url": "https://blog.csdn.net/a"}], "sources": []},
                {**cooled, "status": "failed", "limitations": ["Platform is cooling down; no browser or download request was sent."]},
            ]}
            (collection / "raw" / "collection.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(run(base, "research", "01", "--ingest", str(collection)), 0)
            plan = load(base)
            self.assertEqual(len(plan["research"]["retryQueries"]), 1)
            remaining = [(q["platform"], q["query"]) for q in tech_plan.build_research_queries(plan)]
            self.assertNotIn((done["platform"], done["query"]), remaining)
            self.assertIn((cooled["platform"], cooled["query"]), remaining)

    def test_build_splits_searches_into_batches(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "商城", "--mode", "implementation", "--project-type", "backend", "--archetype", "mall")
            self.assertEqual(run(base, "research", "01", "--build", "--batch", "10"), 0)
            _, data_path = tech_plan.find_plan("01", base)
            batches = sorted(data_path.parent.glob("research-plan*.json"))
            self.assertGreater(len(batches), 1)
            sizes = [len(json.loads(b.read_text(encoding="utf-8"))) for b in batches]
            self.assertTrue(all(size <= 10 for size in sizes))
            self.assertEqual(sum(sizes), len(tech_plan.build_research_queries(load(base))))


class ResearchIngestTests(unittest.TestCase):
    def test_manual_read_source_requires_its_own_real_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "来源验证", "--mode", "analysis", "--project-type", "backend")
            self.assertEqual(run(base, "research", "01", "--source-url", "https://docs.python.org/3/",
                                 "--source-evidence", str(base / "missing-proof")), 2)
            self.assertEqual(load(base)["research"]["sources"], [])

    def make_collection(self, root: Path, v2: bool = False) -> Path:
        """A Luz-Crawl collection; v2 keeps each page archive's files directly in the archive (task_folder_v2), older ones nest them in raw/."""
        collection = root / "001_调研"
        if v2:
            official = collection / "raw" / "0001_官方"
            blog = collection / "raw" / "0002_博客"
        else:
            official = collection / "raw" / "sources" / "links" / "001_官方"
            blog = collection / "raw" / "sources" / "csdn" / "002_博客"
        for folder, title, text, url in ((official, "支付成功回调通知", "OFFLINE 测试正文：模拟支付回调原文及可定位的正文段落，不代表真实平台规则。", "https://pay.weixin.qq.com/doc/v3/merchant/4012791902.md"), (blog, "回调幂等实践", "OFFLINE 测试正文：模拟社区案例中的业务条件与失败边界，不作为实际调研证据。", "https://blog.csdn.net/x/article/1")):
            body = folder if v2 else folder / "raw"
            body.mkdir(parents=True)
            from crawl_preflight import digest, now
            content = body / "content.json"
            content.write_text(json.dumps({"title": title, "text": text, "captured_at": now(), "resolved_url": url, "status": "captured", "url_check": {"valid_content": True}}, ensure_ascii=False), encoding="utf-8")
            snapshot = body / "snapshots/0.json"
            snapshot.parent.mkdir()
            snapshot.write_text('{"text":"offline test snapshot"}', encoding="utf-8")
            (body / "manifest.json").write_text(json.dumps({"files": [{"path": p.relative_to(folder).as_posix(), "sha256": digest(p)} for p in (content, snapshot)]}), encoding="utf-8")
        index = {
            "title": "调研",
            "results": [
                {"url": "https://pay.weixin.qq.com/doc/v3/merchant/4012791902.md", "status": "captured",
                 "resolved_url": "https://pay.weixin.qq.com/doc/v3/merchant/4012791902.md", "folder": str(official),
                 "url_check": {"requested": "https://pay.weixin.qq.com/doc/v3/merchant/4012791902.md", "valid_content": True, "target_confirmed": True}},
                {"platform": "csdn", "query": "支付 幂等", "reason": "payment:实践", "status": "partial",
                 "sources": [{"resolved_url": "https://blog.csdn.net/x/article/1", "status": "captured", "folder": str(blog),
                              "url_check": {"valid_content": True, "target_confirmed": True}},
                             {"resolved_url": "https://blog.csdn.net/x/article/2", "status": "failed",
                              "url_check": {"valid_content": False, "target_confirmed": False}}]},
            ],
        }
        (collection / "raw" / "collection.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
        return collection

    def test_ingest_classifies_tiers_and_read_state(self) -> None:
        self.check_ingest(v2=False)

    def test_ingest_reads_task_folder_v2_archives(self) -> None:
        """Files directly in the page archive (no raw/ inside it); needs a Luz-Crawl validator that reads that layout."""
        self.check_ingest(v2=True)

    def check_ingest(self, v2: bool) -> None:
        # A knowledge store of its own: sources an earlier test filed there would otherwise count as already read.
        with tempfile.TemporaryDirectory() as temporary, mock.patch.dict(os.environ, {"LUZ_DEV_KNOWLEDGE": str(Path(temporary) / "knowledge")}):
            base = Path(temporary)
            run(base, "new", "支付调研", "--mode", "implementation", "--project-type", "backend", "--modules", "payment")
            collection = self.make_collection(base / "crawl", v2=v2)
            self.assertEqual(run(base, "research", "01", "--ingest", str(collection)), 0)
            sources = {s["url"]: s for s in load(base)["research"]["sources"]}
            official = sources["https://pay.weixin.qq.com/doc/v3/merchant/4012791902.md"]
            self.assertEqual(official["tier"], "official")
            self.assertTrue(official["read"])
            self.assertIn("payment", official["modules"])
            self.assertEqual(official["title"], "支付成功回调通知")
            self.assertEqual(sources["https://blog.csdn.net/x/article/1"]["tier"], "community")
            self.assertEqual(sources["https://blog.csdn.net/x/article/1"]["modules"], ["payment"])
            self.assertFalse(sources["https://blog.csdn.net/x/article/2"]["read"])
            # Re-ingesting the same collection does not duplicate sources.
            run(base, "research", "01", "--ingest", str(collection))
            self.assertEqual(len(load(base)["research"]["sources"]), 3)

    def test_build_writes_links_and_queries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "支付调研", "--mode", "implementation", "--project-type", "backend", "--modules", "payment,refund")
            self.assertEqual(run(base, "research", "01", "--add-link", "payment|https://example.com/doc", "--build"), 0)
            _, data_path = tech_plan.find_plan("01", base)
            links = (data_path.parent / "research-links.txt").read_text(encoding="utf-8").split()
            self.assertIn("https://pay.weixin.qq.com/doc/v3/merchant/4012791903.md", links)
            self.assertIn("https://example.com/doc", links)
            queries = json.loads((data_path.parent / "research-plan.json").read_text(encoding="utf-8"))
            self.assertTrue(all(":" in q["reason"] for q in queries))
            self.assertLessEqual(len(queries), 60)

    def test_tier_classification_respects_paths(self) -> None:
        self.assertEqual(tech_plan.classify_tier("https://cloud.tencent.com/document/product/867"), "official")
        self.assertEqual(tech_plan.classify_tier("https://cloud.tencent.com/developer/article/1"), "community")
        self.assertEqual(tech_plan.classify_tier("https://www.cac.gov.cn/2025-03/21/c_1744174262156096.htm"), "standard")
        self.assertEqual(tech_plan.classify_tier("https://github.com/wechatpay-apiv3/x"), "opensource")


class CrawlArchiveLayoutTests(unittest.TestCase):
    """A Luz-Crawl page archive keeps content.json, manifest.json and snapshots/ directly in the archive (task_folder_v2);
    older archives nest them in <archive>/raw. Readers try the current place first, then the older one."""

    def make_archive(self, root: Path, v2: bool) -> Path:
        from crawl_preflight import digest
        archive = root / "0001_页面标题"
        body = archive if v2 else archive / "raw"
        (body / "snapshots").mkdir(parents=True)
        content = body / "content.json"
        content.write_text(json.dumps({"title": "页面标题", "text": "正文第一段，足够长的内容。"}, ensure_ascii=False), encoding="utf-8")
        snapshot = body / "snapshots" / "0.json"
        snapshot.write_text('{"text":"snapshot"}', encoding="utf-8")
        prefix = "" if v2 else "raw/"  # manifest paths are relative to the archive folder
        (body / "manifest.json").write_text(json.dumps({"files": [
            {"path": prefix + "content.json", "sha256": digest(content)},
            {"path": prefix + "snapshots/0.json", "sha256": digest(snapshot)}]}), encoding="utf-8")
        return archive

    def test_read_source_content_in_both_layouts(self) -> None:
        for v2 in (True, False):
            with self.subTest(v2=v2), tempfile.TemporaryDirectory() as temporary:
                archive = self.make_archive(Path(temporary), v2)
                title, excerpt = tech_plan.read_source_content(str(archive))
                self.assertEqual(title, "页面标题")
                self.assertIn("正文第一段", excerpt)

    def test_missing_content_reads_as_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(tech_plan.read_source_content(temporary), ("", ""))
            self.assertEqual(tech_plan.read_source_content(""), ("", ""))

    def test_archive_file_prefers_the_current_place(self) -> None:
        import crawl_gate
        for v2 in (True, False):
            with self.subTest(v2=v2), tempfile.TemporaryDirectory() as temporary:
                archive = self.make_archive(Path(temporary), v2)
                expected = archive if v2 else archive / "raw"
                self.assertEqual(crawl_gate.archive_file(archive, "content.json"), expected / "content.json")
                self.assertEqual(crawl_gate.archive_file(archive, "manifest.json"), expected / "manifest.json")
        with tempfile.TemporaryDirectory() as temporary:  # both present: the current place wins; neither: the current place is reported
            archive = self.make_archive(Path(temporary), True)
            (archive / "raw").mkdir()
            (archive / "raw" / "content.json").write_text("{}", encoding="utf-8")
            self.assertEqual(crawl_gate.archive_file(archive, "content.json"), archive / "content.json")
            self.assertEqual(crawl_gate.archive_file(archive, "absent.json"), archive / "absent.json")

    def test_evidence_may_name_the_archive_or_one_of_its_files(self) -> None:
        import crawl_gate
        from crawl_preflight import digest
        for v2 in (True, False):
            with self.subTest(v2=v2), tempfile.TemporaryDirectory() as temporary:
                archive = self.make_archive(Path(temporary), v2)
                body = archive if v2 else archive / "raw"
                for evidence in (archive, body / "content.json", body / "manifest.json"):
                    source = {"evidence": str(evidence)}
                    self.assertEqual(crawl_gate._evidence_archive(source), archive.resolve())
                    crawl_gate.bind_research_evidence(source)
                    self.assertEqual(source["evidenceManifestSha256"], digest(body / "manifest.json"))

    def test_collection_index_may_sit_in_the_collection_folder_or_its_raw(self) -> None:
        import crawl_gate
        for place in ("", "raw"):
            with self.subTest(place=place), tempfile.TemporaryDirectory() as temporary:
                collection = Path(temporary) / "001_调研"
                (collection / place).mkdir(parents=True)
                (collection / place / "collection.json").write_text("{}", encoding="utf-8")
                self.assertTrue(crawl_gate.archive_file(collection, "collection.json").is_file())
                self.assertEqual(tech_plan._collections_under(Path(temporary)), {collection})


class RenderingSafetyTests(unittest.TestCase):
    def test_text_is_escaped_and_svg_is_sanitized(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "安全渲染", "--mode", "analysis")
            complete_fixture(base / "001-安全渲染", "luz-dev", "technical-plan")
            plan = load(base)
            plan["title"] = "<img src=x onerror=alert(1)>标题"
            plan["sections"][0]["blocks"] = [
                {"type": "p", "text": "<script>alert(1)</script> `code` **粗体** {{SECTIONS}}"},
                {"type": "svg", "svg": "<svg onload=alert(1)></svg>"},
                {"type": "svg", "svg": "<svg viewBox='0 0 10 10'><rect width='10' height='10'/></svg>", "caption": "图"},
            ]
            save(base, plan)
            html = (base / "001-安全渲染" / "001-安全渲染.html").read_text(encoding="utf-8")
            self.assertNotIn("<script", html)
            self.assertNotIn("<img src=x", html)
            self.assertIn("&lt;script&gt;", html)
            self.assertIn("<code>code</code>", html)
            self.assertIn("<strong>粗体</strong>", html)
            self.assertIn("图示含脚本或事件属性", html)
            self.assertIn("<rect width='10'", html)
            self.assertIn("{{SECTIONS}}", html)  # 正文中的字面量不会被再次展开

    def test_tokens_fall_back_to_snapshot_without_luz_design(self) -> None:
        tokens, source = tech_plan.load_tokens(Path(tempfile.gettempdir()) / "no-such-luz-design")
        self.assertIn("snapshot", source)
        self.assertEqual(tokens["action"], "#4A5BD6")

    def test_generated_plan_page_has_themed_tab_icon(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            run(base, "new", "图标检查", "--mode", "analysis")
            html = (base / "001-图标检查" / "001-图标检查.html").read_text(encoding="utf-8")
        self.assertEqual(html.count('<link rel="icon" href="data:image/svg+xml,'), 1)
        head = html.split("</head>", 1)[0]
        self.assertIn('rel="icon"', head)
        tokens, _ = tech_plan.load_tokens()
        icon = head.split('<link rel="icon" href="', 1)[1].split('"', 1)[0]
        self.assertIn(tokens["action"].replace("#", "%23"), icon)
        self.assertNotIn("%3Crect", icon)
        self.assertNotIn("stroke", icon)


class FaviconTests(unittest.TestCase):
    """Every Luz Dev page kind gets its own flat line icon on a rounded tint square."""

    def test_icon_follows_the_tab_icon_rule(self) -> None:
        import re
        from urllib.parse import unquote

        from luz_shell import FAVICON_DRAWINGS, favicon_link

        drawings = set()
        for kind in ("plan", "standards", "knowledge", "catalog"):
            link = favicon_link(kind, "#4A5BD6", "#E6E9FA")
            self.assertTrue(link.startswith('<link rel="icon" href="data:image/svg+xml,'))
            self.assertNotIn('"', link[len('<link rel="icon" href="'):-2])
            self.assertNotIn("#", link)
            svg = unquote(link.split("data:image/svg+xml,", 1)[1][:-2])
            self.assertIn("viewBox='0 0 32 32'", svg)
            self.assertIn("rx='8' fill='#E6E9FA'", svg)
            self.assertIn("stroke='#4A5BD6' stroke-width='2.5'", svg)
            self.assertNotIn("<text", svg)
            self.assertLessEqual(len(re.findall(r"<path ", svg)), 3)
            drawings.add(FAVICON_DRAWINGS[kind])
        self.assertEqual(len(drawings), 4, "不同页面类型不共用图标")
        with self.assertRaises(ValueError):
            favicon_link("plan", "blue", "#E6E9FA")

    def test_reference_pages_render_tab_icon(self) -> None:
        import knowledge as kb  # noqa: PLC0415
        import build_function_catalog as catalog_builder  # noqa: PLC0415

        data = json.loads((ROOT / "references" / "standards.json").read_text(encoding="utf-8"))
        template = build_standards.DEFAULT_TEMPLATE.read_text(encoding="utf-8")
        self.assertIn('rel="icon"', build_standards.render(data, template).split("</head>", 1)[0])
        with tempfile.TemporaryDirectory() as temporary:
            page = kb.render(kb.Knowledge(Path(temporary) / "knowledge"))
        self.assertIn('rel="icon"', page.split("</head>", 1)[0])
        catalog = catalog_builder.DEFAULT_TEMPLATE.read_text(encoding="utf-8")
        catalog_data = json.loads((ROOT / "references" / "function-catalog.json").read_text(encoding="utf-8"))
        page = catalog_builder.render(catalog_data, catalog)
        self.assertIn('rel="icon"', page.split("</head>", 1)[0])
        self.assertNotIn("{{FAVICON}}", page)


class StandardsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = json.loads((ROOT / "references" / "standards.json").read_text(encoding="utf-8"))

    def test_canonical_standards_are_valid(self) -> None:
        self.assertEqual(build_standards.validate_standards(self.data), [])

    def test_backend_checklist_registers_the_long_task_contract(self) -> None:
        scope = dict(number="01", topic="工程方案", mode="implementation", summary="", output_root=ROOT)
        backend = tech_plan.new_plan_data(project_types=["admin", "backend"], modules=["report"], **scope)
        rules = {item["id"]: item for item in backend["checklist"]["rules"]}
        self.assertIn("JOB-003", rules)
        self.assertEqual(rules["JOB-003"]["status"], "open")
        rule = next(item for item in self.data["rules"] if item["id"] == "JOB-003")
        self.assertEqual(rule["level"], "MUST")
        self.assertIn("长耗时任务持久化受理并提供状态回查", tech_plan.render_checklist(backend))

        agent = tech_plan.new_plan_data(project_types=["agent"], modules=["agent-queue"], **scope)
        agent_rules = {item["id"] for item in agent["checklist"]["rules"]}
        self.assertIn("AGENT-024", agent_rules)
        self.assertNotIn("JOB-003", agent_rules)

    def test_payment_rules_cover_official_requirements(self) -> None:
        rules = {rule["id"]: rule for rule in self.data["rules"]}
        for rule_id in ("PAY-001", "PAY-005", "PAY-006", "PAY-007", "PAY-008", "PAY-009", "PAY-010", "PAY-011", "RFD-003", "RFD-005"):
            self.assertIn(rule_id, rules)
            self.assertEqual(rules[rule_id]["level"], "MUST")
        self.assertIn("WECHATPAY/SIGNTEST/", rules["PAY-006"]["rule"])
        self.assertIn("200 或 204", rules["PAY-009"]["rule"])

    def test_validator_rejects_broken_rules(self) -> None:
        broken = json.loads(json.dumps(self.data))
        broken["rules"][0]["level"] = "MAY"
        broken["rules"].append(dict(broken["rules"][1]))
        broken["baselines"][0]["rules"] = ["NOPE-001"]
        errors = build_standards.validate_standards(broken)
        self.assertTrue(any("level" in e for e in errors))
        self.assertTrue(any("duplicate" in e for e in errors))
        self.assertTrue(any("NOPE-001" in e for e in errors))

    def test_generated_page_matches_data(self) -> None:
        template = build_standards.DEFAULT_TEMPLATE.read_text(encoding="utf-8")
        html = build_standards.render(self.data, template)
        self.assertEqual(html.count('class="rule"'), len(self.data["rules"]))
        self.assertNotIn(".innerHTML", html)
        self.assertNotIn("<script src=", html)
        built = (ROOT / "references" / "standards.html").read_text(encoding="utf-8")
        self.assertEqual(built, html, "references/standards.html is stale; run scripts/build_standards.py")


if __name__ == "__main__":
    unittest.main()
