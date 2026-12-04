"""@pytest.mark.fn("FN-xxx") 进入 JUnit properties：Luz-Ops 据此把验收项映射到测试证据。"""
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def test_function_marker_is_written_to_junit(tmp_path):
    (tmp_path / "conftest.py").write_text(
        "import sys\n"
        f"sys.path.insert(0, r'{BACKEND / '00-framework' / 'code'}')\n"
        "def pytest_configure(config):\n"
        "    config.addinivalue_line('markers', 'fn(id): function id')\n"
        "def pytest_runtest_setup(item):\n"
        "    from luzback.testing import record_function_markers\n"
        "    record_function_markers(item)\n", encoding="utf-8")
    (tmp_path / "test_sample.py").write_text(
        "import pytest\n"
        "@pytest.mark.fn('FN-002')\n"
        "def test_points():\n    assert True\n"
        "@pytest.mark.fn('FN-004', 'FN-005')\n"
        "def test_booking():\n    assert True\n"
        "def test_plain():\n    assert True\n", encoding="utf-8")
    report = tmp_path / "junit.xml"
    result = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}", str(tmp_path)],
                            capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    cases = {c.get("name"): [p.get("value") for p in c.iter("property") if p.get("name") == "fn"] for c in ET.parse(report).getroot().iter("testcase")}
    assert cases == {"test_points": ["FN-002"], "test_booking": ["FN-004", "FN-005"], "test_plain": []}
