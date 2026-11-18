from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def bundle_module():
    path = ROOT / "scripts" / "config_bundle.py"
    assert path.is_file(), "缺少统一配置的初始化、校验与生成入口"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("config_bundle", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_init_registers_native_configs_and_checks_every_environment(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    result = bundle.check_bundle(entry)
    assert result["ok"], result
    assert set(result["components"]) >= {"runtime", "deployment", "nginx", "redis", "monitoring", "system", "tools"}
    assert result["environments"] == ["dev", "staging", "prod"]
    assert result["native_checks"] == "not_run"
    assert (entry.parent / "runtime" / "prod.toml").is_file()
    assert result["version"]
    with pytest.raises(ValueError, match="exists|存在"):
        bundle.init_bundle(entry.parent)


def test_unregistered_configuration_is_rejected(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    (entry.parent / "forgotten.env").write_text("UNTRACKED_TIMEOUT=5\n", encoding="utf-8")
    result = bundle.check_bundle(entry)
    assert not result["ok"]
    assert any("forgotten.env" in error for error in result["errors"])


def test_entry_rejects_path_escape_and_missing_metadata(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    text = entry.read_text(encoding="utf-8")
    entry.write_text(text.replace('paths = ["nginx/nginx.conf"]', 'paths = ["../outside.conf"]')
                    .replace('owner = "gateway"', 'owner = ""'), encoding="utf-8")
    result = bundle.check_bundle(entry)
    assert not result["ok"]
    assert any("outside.conf" in error for error in result["errors"])
    assert any("owner" in error for error in result["errors"])


def test_config_changes_require_regeneration_and_drive_docker_and_timer(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    original = bundle.check_bundle(entry)["version"]
    entry.write_text(entry.read_text(encoding="utf-8").replace("max_files = 5", "max_files = 7")
                    .replace("interval_seconds = 3600", "interval_seconds = 1800"), encoding="utf-8")
    assert not bundle.check_bundle(entry)["ok"], "变化的源配置不能继续把旧生成物视为有效"
    bundle.render_bundle(entry)
    result = bundle.check_bundle(entry)
    assert result["ok"], result
    assert result["version"] != original
    env = (entry.parent / "generated" / "logging.env").read_text(encoding="utf-8")
    timer = (entry.parent / "generated" / "luz-log-cleanup.timer").read_text(encoding="utf-8")
    assert "LUZ_LOG_MAX_FILES=7" in env
    assert "OnUnitInactiveSec=1800s" in timer


def test_invalid_retention_and_unknown_keys_rejected_before_render(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    generated = entry.parent / "generated" / "logging.env"
    before = generated.read_bytes()
    entry.write_text(entry.read_text(encoding="utf-8").replace("retention_days = 184", "retention_days = 2")
                    .replace("schema_version = 1", "schema_version = 1\nunknown_option = true"), encoding="utf-8")
    result = bundle.check_bundle(entry)
    assert not result["ok"]
    with pytest.raises(ValueError):
        bundle.render_bundle(entry)
    assert generated.read_bytes() == before


def test_cleanup_alerts_cover_never_ran_and_include_ownership(tmp_path):
    import yaml

    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    alerts = yaml.safe_load((entry.parent / "generated" / "luz-log-cleanup-alerts.yml").read_text(encoding="utf-8"))
    rules = alerts["groups"][0]["rules"]
    by_name = {rule["alert"]: rule for rule in rules}
    assert {"LogCleanupFailed", "LogCleanupStale", "LogCleanupBacklog", "LogCleanupMetricsMissing"} <= set(by_name)
    assert "unless" in by_name["LogCleanupStale"]["expr"]
    for rule in rules:
        assert rule["labels"]["owner"]
        assert rule["annotations"]["runbook"]
    expected = (entry.parent / "generated" / "luz-log-cleanup-expected.prom").read_text(encoding="utf-8")
    assert "luz_log_cleanup_expected" in expected


def test_manifest_cannot_claim_the_same_file_twice(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    entry.write_text(entry.read_text(encoding="utf-8") + '\n[components.duplicate]\npaths = ["nginx/nginx.conf"]\nowner = "ops"\napply = "reload"\ncheck = "nginx -t"\n', encoding="utf-8")
    result = bundle.check_bundle(entry)
    assert not result["ok"]
    assert any("nginx/nginx.conf" in error for error in result["errors"])


def test_bad_environment_toml_is_not_hidden_by_valid_base(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    (entry.parent / "runtime" / "staging.toml").write_text("[logging\n", encoding="utf-8")
    result = bundle.check_bundle(entry)
    assert not result["ok"]
    assert any("staging.toml" in error for error in result["errors"])


def test_required_config_and_cleanup_rules_cannot_be_omitted_from_delivery():
    sys.path.insert(0, str(ROOT / "scripts"))
    import tech_plan

    plan = {"mode": "implementation", "projectTypes": ["backend"], "modules": [], "sections": []}
    tech_plan.derive_checklist(plan)
    required = {"CONF-004", "OBS-009"}
    assert required <= {row["id"] for row in plan["checklist"]["rules"]}
    plan["checklist"]["rules"] = [row for row in plan["checklist"]["rules"] if row["id"] not in required]
    errors, _ = tech_plan.check_plan(plan, stage="delivery")
    for rule in required:
        assert any(rule in error for error in errors), f"删除 {rule} 后交付门禁必须提示缺失"


def test_shared_paths_reach_the_collector_database_and_tools(tmp_path):
    import yaml

    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "selected-config")
    entry.write_text(entry.read_text(encoding="utf-8").replace(
        'textfile_dir = "/var/lib/node_exporter/textfile"', 'textfile_dir = "/srv/luz/metrics"'), encoding="utf-8")
    backup = entry.parent / "tools" / "backup.env"
    backup.write_text(backup.read_text(encoding="utf-8").replace(
        "WAL_DIR=/var/backups/luz/wal", "WAL_DIR=/srv/luz/wal"), encoding="utf-8")
    bundle.render_bundle(entry)
    assert bundle.check_bundle(entry)["ok"]
    env = bundle.environment_values((entry.parent / "generated" / "logging.env").read_text(encoding="utf-8"))
    compose = yaml.safe_load((entry.parent / "deploy" / "docker-compose.prod.yml").read_text(encoding="utf-8"))
    for service, target, expected in (("node-exporter", "/textfile", "/srv/luz/metrics"),
                                      ("postgres", "/wal-archive", "/srv/luz/wal")):
        volume = next(v for v in compose["services"][service]["volumes"] if isinstance(v, dict) and v["target"] == target)
        variable = re.fullmatch(r"\$\{([A-Z_]+):\?.+\}", volume["source"])[1]
        assert env[variable] == expected
    assert "TEXTFILE_DIR" not in bundle.environment_values(backup.read_text(encoding="utf-8"))
    assert "COMPOSE_FILE" not in bundle.environment_values(backup.read_text(encoding="utf-8"))


@pytest.mark.parametrize("consumer", ["textfile", "wal", "docker_rotation", "prometheus_rules", "exporter_job", "duplicate_tool_path"])
def test_disconnected_configuration_bindings_are_rejected(tmp_path, consumer):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    path = entry.parent / "deploy" / "docker-compose.prod.yml"
    original = path.read_text(encoding="utf-8")
    if consumer in {"textfile", "wal", "docker_rotation"}:
        variable = {"textfile": "LUZ_TEXTFILE_DIR", "wal": "LUZ_WAL_DIR", "docker_rotation": "LUZ_LOG_MAX_FILES"}[consumer]
        changed = re.sub(r"\$\{" + variable + r":\?[^}]+\}", "/stale/path" if consumer != "docker_rotation" else "8", original)
        assert changed != original, f"{consumer} 没有接入统一配置"
    elif consumer == "prometheus_rules":
        path = entry.parent / "monitoring" / "prometheus.yml"
        changed = path.read_text(encoding="utf-8").replace("  - /etc/prometheus/generated/luz-log-cleanup-alerts.yml\n", "")
    elif consumer == "exporter_job":
        path = entry
        changed = entry.read_text(encoding="utf-8").replace('exporter_job = "node"', 'exporter_job = "nonexistent"')
    else:
        path = entry.parent / "tools" / "release.env"
        changed = path.read_text(encoding="utf-8") + "\nTEXTFILE_DIR=/stale/path\n"
    path.write_text(changed, encoding="utf-8")
    result = bundle.check_bundle(entry, check_generated=False)
    assert not result["ok"], result
    with pytest.raises(ValueError):
        bundle.render_bundle(entry)


def test_tool_environment_is_data_and_cannot_redirect_a_shell(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    path = entry.parent / "tools" / "backup.env"
    path.write_text(path.read_text(encoding="utf-8") + "\nEXTRA=1 > /tmp/not-a-parameter\n", encoding="utf-8")
    assert not bundle.check_bundle(entry)["ok"]


def test_loki_retention_interval_must_be_a_multiple_of_compaction(tmp_path):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "config")
    central = bundle.read_document(entry)["central_logs"]
    assert central["apply_retention_interval_minutes"] % central["compaction_interval_minutes"] == 0
    entry.write_text(entry.read_text(encoding="utf-8").replace(
        f"apply_retention_interval_minutes = {central['apply_retention_interval_minutes']}",
        "apply_retention_interval_minutes = 15"), encoding="utf-8")
    result = bundle.check_bundle(entry)
    assert not result["ok"]
    assert any("multiple" in error for error in result["errors"])


@pytest.mark.parametrize("tool", ["release", "backup"])
def test_tool_loader_uses_selected_root_and_overrides_stale_environment(tmp_path, tool):
    bundle = bundle_module()
    entry = bundle.init_bundle(tmp_path / "chosen config")
    loader = ROOT / "assets" / "deploy" / "config-env.sh"
    assert loader.is_file()
    bash = (Path(shutil.which("git")).parents[1] / "bin" / "bash.exe") if os.name == "nt" and shutil.which("git") else shutil.which("bash")
    if not bash or not Path(bash).is_file():
        pytest.skip("Bash is unavailable")
    result = subprocess.run([str(bash), "-c", '''set -euo pipefail
source "$1"
export LUZ_CONFIG_ROOT="$2" COMPOSE_FILE=/stale/compose.yml TEXTFILE_DIR=/stale/metrics LUZ_TEXTFILE_DIR=/stale/metrics
luz_load_config "$3"
printf '%s\\n' "$COMPOSE_FILE" "$TEXTFILE_DIR" "$WAL_DIR"
''', "check-config", loader.as_posix(), entry.parent.as_posix(), tool], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [entry.parent.as_posix() + "/deploy/docker-compose.prod.yml",
                                          "/var/lib/node_exporter/textfile", "/var/backups/luz/wal"]
