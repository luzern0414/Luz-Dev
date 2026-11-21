from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Research imports write to the knowledge base; keep tests away from the real knowledge/.
os.environ["LUZ_DEV_KNOWLEDGE"] = tempfile.mkdtemp(prefix="luz-knowledge-")
PLAN_SCRIPT = ROOT / "scripts" / "create_tech_plan.py"
EXPERIENCE_SCRIPT = ROOT / "scripts" / "record_experience.py"


def run_cli(script: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, "-X", "utf8", str(script), *args],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    if check and result.returncode != 0:
        raise AssertionError(
            f"command failed ({result.returncode})\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


class TechPlanGeneratorTests(unittest.TestCase):
    REQUIRED_SECTIONS = {
        "overview",
        "solution",
        "architecture",
        "routes",
        "data",
        "modules",
        "security",
        "testing-delivery",
        "reusable",
    }

    def test_creates_numbered_plan_and_required_sections(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            result = run_cli(
                PLAN_SCRIPT,
                "花店小程序后端技术方案",
                "--mode",
                "implementation",
                "--output-root",
                str(output),
            )
            payload = json.loads(result.stdout)
            plan = Path(payload["path"])
            self.assertEqual(payload["sequence"], "001")
            self.assertEqual(plan.name, "001-花店小程序后端技术方案.html")
            html = plan.read_text(encoding="utf-8")
            raw = json.loads(Path(payload["data"]).read_text(encoding="utf-8"))
            self.assertTrue(self.REQUIRED_SECTIONS <= {section["id"] for section in raw["sections"]})
            self.assertIn('id="research-pending"', html)
            self.assertNotIn('id="security"', html)
            self.assertIn("花店小程序后端技术方案", html)
            self.assertIn("implementation", html)
            self.assertNotIn('id="revisions"', html)  # 审批与修订只在 plan.json

    def test_rendered_plan_uses_luz_admin_layout_contract(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import tech_plan
        template = tech_plan.TEMPLATE.read_text(encoding="utf-8")
        self.assertIn("{{SECTIONS}}", template)
        self.assertIn("{{SHELL_CSS}}", template)
        with tempfile.TemporaryDirectory() as temporary:
            result = run_cli(PLAN_SCRIPT, "布局契约", "--mode", "analysis", "--output-root", temporary)
            html = Path(json.loads(result.stdout)["path"]).read_text(encoding="utf-8")
        # Luz Design reading page: centered container, no application shell, Markdown text hierarchy
        # (body 18 on desktop and 16 on phone, six heading levels from the shared luz-md-type block)
        self.assertIn(".doc{width:min(1120px,100%);margin:0 auto", html)
        for shell in ("<nav", "<aside", "<footer", "sidebar"):
            self.assertNotIn(shell, html)
        import re as _re
        self.assertIn("luz-md-type:start", html)
        self.assertIn("luz-md-type:end", html)
        # phone sizes are the :root defaults, desktop sizes the (min-width: 768px) override
        phone_root, desktop_root = _re.search(r":root \{\s*(--md-body.*?)\}", html, _re.S), _re.search(r"@media \(min-width: 768px\) \{\s*:root \{(.*?)\}", html, _re.S)
        self.assertIsNotNone(phone_root)
        self.assertIsNotNone(desktop_root)
        phone, desktop = phone_root.group(1), desktop_root.group(1)
        self.assertRegex(phone, r"--md-body:\s*16px")
        self.assertRegex(desktop, r"--md-body:\s*18px")
        for level, small, large in (("h1", 28, 36), ("h2", 24, 28)):
            self.assertRegex(phone, rf"--md-{level}:\s*{small}px")
            self.assertRegex(desktop, rf"--md-{level}:\s*{large}px")
        # components take var(--md-aux/table/code); a literal pixel size may only be one of the Markdown levels
        sizes = {int(x) for x in _re.findall(r"font-size:\s*(\d+)px", html)}
        self.assertTrue(sizes <= {14, 16, 18, 20, 22, 24, 28, 36}, sizes)
        for token in ("var(--md-body)", "var(--md-aux)", "var(--md-table)"):
            self.assertIn(f"font-size:{token}", html.replace("font-size: ", "font-size:"))
        self.assertIn("--action:#4A5BD6", html)

    def test_allocates_sequential_numbers_concurrently(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)

            def create(index: int) -> str:
                result = run_cli(
                    PLAN_SCRIPT,
                    f"并发方案{index}",
                    "--mode",
                    "analysis",
                    "--output-root",
                    str(output),
                )
                return json.loads(result.stdout)["path"]

            with ThreadPoolExecutor(max_workers=5) as executor:
                paths = list(executor.map(create, range(5)))

            names = sorted(Path(item).name for item in paths)
            sequences = [name.split("-", 1)[0] for name in names]
            self.assertEqual(sequences, ["001", "002", "003", "004", "005"])
            self.assertEqual(len(set(paths)), 5)
            self.assertTrue(all(name.endswith(".html") for name in names))

    def test_sanitizes_unsafe_topic(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            result = run_cli(
                PLAN_SCRIPT,
                "../花店:支付/回调",
                "--mode",
                "diagnosis",
                "--output-root",
                str(output),
            )
            plan = Path(json.loads(result.stdout)["path"])
            self.assertEqual(plan.parent.parent.resolve(), output.resolve())
            self.assertEqual(plan.parent.name, plan.stem)
            self.assertTrue((plan.parent / "raw" / "plan.json").is_file())
            self.assertNotIn("..", plan.name)
            self.assertNotIn(":", plan.name)
            self.assertNotIn("/", plan.name)

    def test_rejects_blank_topic(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            result = run_cli(
                PLAN_SCRIPT,
                "   ",
                "--mode",
                "review",
                "--output-root",
                temporary,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("主题", result.stderr)


class ExperienceLifecycleTests(unittest.TestCase):
    def make_plan(self, temporary: Path) -> Path:
        plan = temporary / "01-测试任务技术方案.html"
        plan.write_text("<html><body>test plan</body></html>", encoding="utf-8")
        return plan

    def test_records_candidate_and_updates_index(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            experience = base / "experience"
            plan = self.make_plan(base)
            result = run_cli(
                EXPERIENCE_SCRIPT,
                "record",
                "--title",
                "支付回调幂等处理",
                "--task-mode",
                "implementation",
                "--plan",
                str(plan),
                "--summary",
                "使用持久化事件标识过滤重复回调。",
                "--tag",
                "payment",
                "--tag",
                "idempotency",
                "--experience-root",
                str(experience),
            )
            payload = json.loads(result.stdout)
            record = Path(payload["path"])
            self.assertTrue(record.exists())
            self.assertTrue(record.name.startswith("EXP-0001-"))
            body = record.read_text(encoding="utf-8")
            self.assertIn("status: candidate", body)
            self.assertIn("支付回调幂等处理", body)
            self.assertIn("payment", body)
            index = (experience / "INDEX.md").read_text(encoding="utf-8")
            self.assertIn("EXP-0001", index)
            self.assertIn(record.name, index)

    def test_promotion_requires_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            experience = base / "experience"
            plan = self.make_plan(base)
            run_cli(
                EXPERIENCE_SCRIPT,
                "record",
                "--title",
                "优惠券核销",
                "--task-mode",
                "implementation",
                "--plan",
                str(plan),
                "--summary",
                "测试条件更新与并发。",
                "--experience-root",
                str(experience),
            )
            result = run_cli(
                EXPERIENCE_SCRIPT,
                "promote",
                "EXP-0001",
                "--experience-root",
                str(experience),
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("证据", result.stderr)

    def test_promotes_and_deprecates_with_audit_reason(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            experience = base / "experience"
            plan = self.make_plan(base)
            run_cli(
                EXPERIENCE_SCRIPT,
                "record",
                "--title",
                "抽奖概率校验",
                "--task-mode",
                "analysis",
                "--plan",
                str(plan),
                "--summary",
                "校验奖项概率边界和随机源。",
                "--experience-root",
                str(experience),
            )
            promoted = run_cli(
                EXPERIENCE_SCRIPT,
                "promote",
                "EXP-0001",
                "--evidence",
                "test:test_draw_probability_bounds",
                "--experience-root",
                str(experience),
            )
            self.assertEqual(json.loads(promoted.stdout)["status"], "verified")
            body = next((experience / "records").glob("EXP-0001-*.md")).read_text(encoding="utf-8")
            self.assertIn("status: verified", body)
            self.assertIn("test:test_draw_probability_bounds", body)

            missing_reason = run_cli(
                EXPERIENCE_SCRIPT,
                "deprecate",
                "EXP-0001",
                "--experience-root",
                str(experience),
                check=False,
            )
            self.assertNotEqual(missing_reason.returncode, 0)
            self.assertIn("原因", missing_reason.stderr)

            deprecated = run_cli(
                EXPERIENCE_SCRIPT,
                "deprecate",
                "EXP-0001",
                "--reason",
                "平台随机接口已升级",
                "--experience-root",
                str(experience),
            )
            self.assertEqual(json.loads(deprecated.stdout)["status"], "deprecated")
            body = next((experience / "records").glob("EXP-0001-*.md")).read_text(encoding="utf-8")
            self.assertIn("status: deprecated", body)
            self.assertIn("平台随机接口已升级", body)


class PackageValidationTests(unittest.TestCase):
    def test_validator_rejects_verified_record_without_evidence(self) -> None:
        from scripts.validate_skill_package import validate_experience_root

        with tempfile.TemporaryDirectory() as temporary:
            experience = Path(temporary) / "experience"
            for relative in (
                "records",
                "playbooks",
                "reusable/backend",
                "reusable/frontend",
                "reusable/scripts",
            ):
                (experience / relative).mkdir(parents=True, exist_ok=True)
            (experience / "README.md").write_text("# Experience\n", encoding="utf-8")
            (experience / "reusable" / "README.md").write_text("# Reusable\n", encoding="utf-8")
            (experience / "INDEX.md").write_text(
                "<!-- EXPERIENCE_ROWS_START -->\n<!-- EXPERIENCE_ROWS_END -->\n",
                encoding="utf-8",
            )
            (experience / "records" / "EXP-0001-invalid.md").write_text(
                '---\nid: "EXP-0001"\ntitle: "Invalid"\nstatus: verified\n'
                'created: "2026-10-26"\nupdated: "2026-10-26"\n'
                'task_mode: "implementation"\nplan: "01-plan.html"\n'
                "tags: []\nevidence: []\nreusable_assets: []\n---\n",
                encoding="utf-8",
            )
            errors = validate_experience_root(experience)
            self.assertTrue(any("证据" in error and "EXP-0001" in error for error in errors))

    def test_validator_rejects_missing_reusable_asset(self) -> None:
        from scripts.validate_skill_package import validate_experience_root

        with tempfile.TemporaryDirectory() as temporary:
            experience = Path(temporary) / "experience"
            for relative in (
                "records",
                "playbooks",
                "reusable/backend",
                "reusable/frontend",
                "reusable/scripts",
            ):
                (experience / relative).mkdir(parents=True, exist_ok=True)
            (experience / "README.md").write_text("# Experience\n", encoding="utf-8")
            (experience / "reusable" / "README.md").write_text("# Reusable\n", encoding="utf-8")
            (experience / "INDEX.md").write_text(
                "<!-- EXPERIENCE_ROWS_START -->\n<!-- EXPERIENCE_ROWS_END -->\n",
                encoding="utf-8",
            )
            record = experience / "records" / "EXP-0001-missing-asset.md"
            record.write_text(
                '---\nid: "EXP-0001"\ntitle: "Missing asset"\nstatus: verified\n'
                'created: "2026-10-26"\nupdated: "2026-10-26"\n'
                'task_mode: "implementation"\nplan: "01-plan.html"\n'
                'tags: []\nevidence: ["test:pass"]\n'
                'reusable_assets: ["missing-asset.py"]\n---\n',
                encoding="utf-8",
            )
            errors = validate_experience_root(experience)
            self.assertTrue(any("missing-asset.py" in error for error in errors))


class RegisterSkillsTemplateTests(unittest.TestCase):
    """The routing block register_skills.py writes into the agents' global instructions states the output layout."""

    @staticmethod
    def module():
        sys.path.insert(0, str(ROOT / "scripts"))
        import register_skills

        return register_skills

    def test_item_four_states_the_session_raw_summary_and_project_rules(self) -> None:
        block = self.module().ROUTING_BLOCK
        item = next(line for line in block.splitlines() if line.startswith("4. "))
        for needle in ("E:\\Skill输出", "NNN-主题", "`raw\\` 存制作源稿与过程记录",
                       "汇总页 `NNN-主题.html`", "项目目录存产品实现和正式交付物",
                       "制作源稿与过程记录在状态根", "不写进技能目录", "begin --new"):
            self.assertIn(needle, item)
        for old in ("NNN_主题", "NNN-名称", "<输出根>", "总结 html"):
            self.assertNotIn(old, block)

    def test_the_rest_of_the_block_is_unchanged(self) -> None:
        block = self.module().ROUTING_BLOCK
        numbered = [line[:2] for line in block.splitlines() if line[:2] in {"1.", "2.", "3.", "4.", "5."}]
        self.assertEqual(numbered, ["1.", "2.", "3.", "4.", "5."])
        for needle in ("七个 Luz 技能", "luz-project、luz-system、luz-design、luz-dev、luz-ops、luz-writing、luz-crawl", "crawl_preflight.py run --caller",
                       "先读规则卡", "结束前沉淀经验", "LUZ_PROJECT_ROOT"):
            self.assertIn(needle, block)

    def test_shared_contract_paths_have_no_control_character_escapes(self) -> None:
        block = self.module().ROUTING_BLOCK
        self.assertNotIn('\r', block)
        self.assertNotIn('\t', block)
        self.assertIn(r'D:\Codes\Luz-Crawl\references\evidence-policy.md', block)
        self.assertIn(r'D:\Codes\Luz-Design\scripts\template_library.py', block)

    def test_writing_the_block_is_idempotent(self) -> None:
        register_skills = self.module()
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "CLAUDE.md"
            target.write_text("# 个人说明\n\n保留这一段。\n", encoding="utf-8")
            original = register_skills.INSTRUCTION_FILES
            register_skills.INSTRUCTION_FILES = (target,)
            try:
                self.assertEqual([current for _, current in register_skills.instruction_status()], [False])
                register_skills.write_instructions()
                register_skills.write_instructions()
                text = target.read_text(encoding="utf-8")
                self.assertEqual(text.count(register_skills.BEGIN_MARK), 1)
                self.assertTrue(text.startswith("# 个人说明"))
                self.assertIn("保留这一段。", text)
                self.assertIn("NNN-主题", text)
                self.assertEqual([current for _, current in register_skills.instruction_status()], [True])
            finally:
                register_skills.INSTRUCTION_FILES = original

    def test_registration_rejects_an_old_copy_instead_of_the_skill_root(self) -> None:
        register_skills = self.module()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            src = root / "sources" / "Luz-System"
            copy = root / "installed" / "luz-system"
            for folder in (src, copy):
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text("same bytes", encoding="utf-8")
            from unittest.mock import patch
            with patch.multiple(register_skills, CODES=src.parent, SKILLS_HOME=copy.parent,
                                LUZ_SKILLS={"luz-system": "Luz-System"}):
                self.assertEqual(register_skills.status(), [("luz-system", src, False)])


if __name__ == "__main__":
    unittest.main()
