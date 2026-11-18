from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NOW = 1_800_000_000.0
DAY = 86400


def cleanup_module():
    path = ROOT / "scripts" / "log_cleanup.py"
    assert path.is_file(), "缺少按统一配置执行的日志自动清理器"
    spec = importlib.util.spec_from_file_location("log_cleanup", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def settings(tmp_path):
    root = tmp_path / "archives"
    (root / "tools").mkdir(parents=True)
    return {
        "root": str(root), "state_dir": str(tmp_path / "state"), "textfile_dir": str(tmp_path / "metrics"),
        "interval_seconds": 3600, "max_files": 100, "max_bytes": 1_000_000, "max_scan_files": 1000,
        "max_duration_seconds": 30, "stale_after_seconds": 9000, "backlog_after_seconds": 7200,
        "failure_after_seconds": 60, "missing_after_seconds": 300, "start_delay_seconds": 60, "exporter_job": "node",
        "owner": "ops", "runbook": "RUNBOOK.md#日志自动清理", "python": "/usr/bin/python3",
        "script": "/opt/luz/deploy/log_cleanup.py", "installed_config": "/opt/luz/config/config.toml",
        "policies": {"tools": {"directory": "tools", "category": "tool", "retention_days": 30,
                                "minimum_days": 30, "legal_hold": False}},
    }


def archive(config, name, age_days, data=b"log\n"):
    path = Path(config["root"]) / "tools" / name
    path.write_bytes(data)
    os.utime(path, (NOW - age_days * DAY, NOW - age_days * DAY))
    return path


def test_dry_run_never_deletes_or_advances_success(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    old = archive(config, "task.log.closed", 31)
    result = cleaner.cleanup(config, now=NOW)
    assert old.exists()
    assert result["dry_run"]
    assert result["policies"]["tools"]["eligible_files"] == 1
    assert not Path(config["state_dir"]).exists()
    assert not Path(config["textfile_dir"]).exists()


def test_expiry_boundary_active_files_and_idempotence(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    due = archive(config, "due.jsonl.gz.closed", 30)
    young = archive(config, "young.log.closed", 29.999)
    active = archive(config, "active.log", 300)
    result = cleaner.cleanup(config, apply=True, now=NOW)
    assert result["status"] == "ok", result
    assert not due.exists()
    assert young.exists() and active.exists()
    again = cleaner.cleanup(config, apply=True, now=NOW)
    assert again["policies"]["tools"]["deleted_files"] == 0
    state = json.loads((Path(config["state_dir"]) / "cleanup-state.json").read_text(encoding="utf-8"))
    assert state["tools"]["last_success"] == NOW


def test_hold_markers_and_whole_policy_hold_are_preserved(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    protected = archive(config, "evidence.log.closed", 100)
    protected.with_name(protected.name + ".hold").touch()
    cleaner.cleanup(config, apply=True, now=NOW)
    assert protected.exists()
    protected.with_name(protected.name + ".hold").unlink()
    config["policies"]["tools"]["legal_hold"] = True
    cleaner.cleanup(config, apply=True, now=NOW)
    assert protected.exists()


@pytest.mark.parametrize("mutation", ["below_floor", "zero_interval", "escape", "unknown_key", "root_path", "state_in_archive"])
def test_invalid_config_is_rejected_before_any_delete(tmp_path, mutation):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    old = archive(config, "protected.log.closed", 1000)
    if mutation == "below_floor":
        config["policies"]["tools"].update(category="security", retention_days=2, minimum_days=1)
    elif mutation == "zero_interval":
        config["interval_seconds"] = 0
    elif mutation == "escape":
        config["policies"]["tools"]["directory"] = "../outside"
    elif mutation == "unknown_key":
        config["retension_days"] = 1
    elif mutation == "root_path":
        config["root"] = Path(config["root"]).anchor
    elif mutation == "state_in_archive":
        config["state_dir"] = config["root"]
    with pytest.raises(ValueError):
        cleaner.cleanup(config, apply=True, now=NOW)
    assert old.exists()


def test_batch_limit_leaves_backlog_and_exports_it(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    config["max_files"] = 1
    older = archive(config, "older.log.closed", 90)
    newer = archive(config, "newer.log.closed", 60)
    result = cleaner.cleanup(config, apply=True, now=NOW)
    assert not older.exists() and newer.exists()
    assert result["policies"]["tools"]["backlog_files"] == 1
    metrics = (Path(config["textfile_dir"]) / "luz_log_cleanup.prom").read_text(encoding="utf-8")
    assert 'luz_log_cleanup_backlog_files{policy="tools"} 1' in metrics
    assert 'luz_log_cleanup_last_status{policy="tools"} 1' in metrics


def test_single_file_over_byte_limit_is_not_deleted(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    config["max_bytes"] = 4
    old = archive(config, "big.log.closed", 60, b"0123456789")
    result = cleaner.cleanup(config, apply=True, now=NOW)
    assert old.exists()
    assert result["policies"]["tools"]["backlog_files"] == 1


def test_failed_delete_does_not_replace_last_success(tmp_path, monkeypatch):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    cleaner.cleanup(config, apply=True, now=NOW - DAY)
    old = archive(config, "old.log.closed", 60)
    def denied(*args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(cleaner, "unlink_archive", denied)
    result = cleaner.cleanup(config, apply=True, now=NOW)
    assert result["status"] == "failed"
    assert old.exists()
    state = json.loads((Path(config["state_dir"]) / "cleanup-state.json").read_text(encoding="utf-8"))
    assert state["tools"]["last_success"] == NOW - DAY
    assert state["tools"]["failures_total"] == 1
    metrics = (Path(config["textfile_dir"]) / "luz_log_cleanup.prom").read_text(encoding="utf-8")
    assert 'luz_log_cleanup_last_status{policy="tools"} 0' in metrics


def test_no_recursive_delete_or_following_links(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    outside = tmp_path / "outside.log.closed"
    outside.write_text("external", encoding="utf-8")
    os.utime(outside, (NOW - 500 * DAY,) * 2)
    nested = Path(config["root"]) / "tools" / "nested"
    nested.mkdir()
    child = nested / "old.log.closed"
    child.write_text("nested", encoding="utf-8")
    os.utime(child, (NOW - 500 * DAY,) * 2)
    linked = Path(config["root"]) / "tools" / "linked.log.closed"
    os.link(outside, linked)
    cleaner.cleanup(config, apply=True, now=NOW)
    assert outside.exists() and child.exists() and linked.exists()


def test_directory_symlink_cannot_escape_root(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    victim = outside / "old.log.closed"
    victim.write_text("keep", encoding="utf-8")
    os.utime(victim, (NOW - 500 * DAY,) * 2)
    directory = Path(config["root"]) / "tools"
    directory.rmdir()
    try:
        directory.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("This account cannot create directory symlinks")
    with pytest.raises(ValueError):
        cleaner.cleanup(config, apply=True, now=NOW)
    assert victim.exists()


def test_overlapping_runs_cannot_both_delete(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    old = archive(config, "old.log.closed", 60)
    with cleaner.exclusive_lock(Path(config["state_dir"])):
        result = cleaner.cleanup(config, apply=True, now=NOW)
    assert result["status"] == "locked"
    assert old.exists()


def test_deadline_does_not_delete_or_report_success(tmp_path, monkeypatch):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    config["max_duration_seconds"] = 1
    old = archive(config, "old.log.closed", 60)
    moments = iter([0.0, 2.0])
    monkeypatch.setattr(cleaner.time, "monotonic", lambda: next(moments, 2.0))
    result = cleaner.cleanup(config, apply=True, now=NOW)
    assert old.exists()
    assert result["status"] == "failed"
    assert result["policies"]["tools"]["scan_truncated"]
    state = json.loads((Path(config["state_dir"]) / "cleanup-state.json").read_text(encoding="utf-8"))
    assert state["tools"]["last_success"] == 0


def test_deadline_reached_inside_delete_preserves_last_success(tmp_path, monkeypatch):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    cleaner.cleanup(config, apply=True, now=NOW - DAY)
    config["max_duration_seconds"] = 1
    oldest = archive(config, "first.log.closed", 90)
    later = archive(config, "later.log.closed", 60)
    elapsed = [0.0]
    original = cleaner.unlink_archive

    def slow_delete(*args):
        result = original(*args)
        elapsed[0] = 1.1
        return result

    monkeypatch.setattr(cleaner.time, "monotonic", lambda: elapsed[0])
    monkeypatch.setattr(cleaner, "unlink_archive", slow_delete)
    result = cleaner.cleanup(config, apply=True, now=NOW)
    assert not oldest.exists() and later.exists()
    assert result["status"] == "failed"
    state = json.loads((Path(config["state_dir"]) / "cleanup-state.json").read_text(encoding="utf-8"))
    assert state["tools"]["last_success"] == NOW - DAY
    assert state["tools"]["last_status"] == 0
    assert state["tools"]["failures_total"] == 1


@pytest.mark.parametrize("contents", ['{"tools": []}', '{"tools": {"last_success": "yesterday"}}', '[]', '{'])
def test_corrupt_state_fails_before_deletion_with_json_and_metrics(tmp_path, capsys, contents):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    old = archive(config, "old.log.closed", 1000)
    state_dir = Path(config["state_dir"])
    state_dir.mkdir()
    state_path = state_dir / "cleanup-state.json"
    state_path.write_text(contents, encoding="utf-8")
    entry = tmp_path / "config.toml"
    text = "[log_cleanup]\n" + "\n".join(f"{key} = {json.dumps(value)}" for key, value in config.items() if key != "policies")
    for name, policy in config["policies"].items():
        text += f"\n[log_cleanup.policies.{name}]\n" + "\n".join(f"{key} = {json.dumps(value)}" for key, value in policy.items())
    entry.write_text(text, encoding="utf-8")
    assert cleaner.main(["--config", str(entry), "--apply"]) != 0
    output = capsys.readouterr()
    events = [json.loads(line) for line in output.out.splitlines()]
    assert events[-1]["event"] == "log.cleanup_failed"
    assert not output.err
    assert old.exists(), "损坏状态必须在删除前拦截"
    assert state_path.read_text(encoding="utf-8") == contents, "保留损坏状态以便恢复，不能伪造一次成功"
    metrics = (Path(config["textfile_dir"]) / "luz_log_cleanup.prom").read_text(encoding="utf-8")
    assert 'luz_log_cleanup_last_status{policy="tools"} 0' in metrics
    assert 'luz_log_cleanup_last_success_timestamp_seconds{policy="tools"} 0' in metrics


@pytest.mark.parametrize("character", ["$", "`", "#", "%", "\t"])
def test_paths_cannot_expand_in_generated_service_or_environment(tmp_path, character):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    config["textfile_dir"] += character + "suffix"
    with pytest.raises(ValueError):
        cleaner.validate_settings(config)


@pytest.mark.skipif(os.name == "nt", reason="POSIX permissions")
def test_metric_directory_is_readable_under_restrictive_service_umask(tmp_path):
    cleaner = cleanup_module()
    config = settings(tmp_path)
    mask = os.umask(0o077)
    try:
        cleaner.cleanup(config, apply=True, now=NOW)
    finally:
        os.umask(mask)
    assert Path(config["textfile_dir"]).stat().st_mode & 0o005 == 0o005
    assert (Path(config["textfile_dir"]) / "luz_log_cleanup.prom").stat().st_mode & 0o004
