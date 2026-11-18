#!/usr/bin/env python3
"""Unified config entry: init a config tree, check its inventory, render log lifecycle assets.

The checker validates the index, source syntax and generated-file freshness. It
reports component-native checks separately; it never starts/reloads services.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import sys
import tomllib

from log_cleanup import atomic_write, integer, no_links, portable_absolute, validate_settings

ROOT = Path(__file__).resolve().parents[1]
CONFIG_ASSETS = ROOT / "assets" / "config"
REQUIRED_COMPONENTS = {"runtime", "deployment", "nginx", "redis", "monitoring", "system", "tools"}
TOP_KEYS = {"schema_version", "environments", "components", "container_logs", "journal", "central_logs", "log_cleanup"}
APPLY_MODES = {"hot-reload", "reload", "restart", "next-run", "provision"}
DERIVED_ENV = {"COMPOSE_FILE", "TEXTFILE_DIR", "LUZ_CONFIG_ROOT", "LUZ_TEXTFILE_DIR", "LUZ_WAL_DIR",
               "LUZ_LOG_MAX_SIZE_MB", "LUZ_LOG_MAX_FILES", "LUZ_NGINX_LOG_MAX_SIZE_MB", "LUZ_NGINX_LOG_MAX_FILES"}


def environment_values(contents: str) -> dict[str, str]:
    """Parse the shared shell/dotenv subset as data, without executing it."""
    values = {}
    for line in contents.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Z][A-Z0-9_]*)=(.*)", line)
        if not match or match[1] in values or any(mark in match[2] for mark in ("`", "$", "\0")):
            raise ValueError("invalid environment source")
        lexer = shlex.shlex(match[2], posix=True, punctuation_chars=";&|()<>")
        lexer.whitespace_split = True
        lexer.commenters = ""
        parts = list(lexer)
        if len(parts) > 1 or (parts and parts[0] in {";", "&", "|", "(", ")", "<", ">"} and match[2] == parts[0]):
            raise ValueError("environment values must be literals; quote spaces, no shell expressions")
        values[match[1]] = parts[0] if parts else ""
    return values


def read_document(entry: Path) -> dict:
    no_links(entry.absolute())
    document = tomllib.loads(entry.read_text(encoding="utf-8"))
    if set(document) != TOP_KEYS:
        raise ValueError(f"config.toml: missing {sorted(TOP_KEYS - set(document))}, unknown {sorted(set(document) - TOP_KEYS)}")
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        raise ValueError("config.toml.schema_version must be 1")
    if document["environments"] != ["dev", "staging", "prod"]:
        raise ValueError("config.toml.environments must be dev, staging, prod")
    validate_settings(document["log_cleanup"])
    for section, fields in (
        ("container_logs", {"max_size_mb": (1, 10240), "max_files": (1, 100),
                            "nginx_max_size_mb": (1, 10240), "nginx_max_files": (1, 100)}),
        ("journal", {"retention_days": (1, 36500), "maximum_mb": (1, 1048576), "keep_free_mb": (1, 1048576)}),
    ):
        value = document[section]
        if not isinstance(value, dict) or set(value) != set(fields):
            raise ValueError(f"{section}: missing or unknown keys")
        for key, bounds in fields.items():
            integer(value[key], f"{section}.{key}", *bounds)
    central = document["central_logs"]
    keys = {"retention_days", "minimum_days", "security_retention_days", "audit_retention_days", "delete_delay_hours", "compaction_interval_minutes",
            "apply_retention_interval_minutes", "delete_workers", "delete_request_store", "working_directory"}
    if not isinstance(central, dict) or set(central) != keys:
        raise ValueError("central_logs: missing or unknown keys")
    integer(central["minimum_days"], "central_logs.minimum_days", 184, 36500)
    integer(central["retention_days"], "central_logs.retention_days", central["minimum_days"], 36500)
    integer(central["security_retention_days"], "central_logs.security_retention_days", central["minimum_days"], 36500)
    integer(central["audit_retention_days"], "central_logs.audit_retention_days", max(366, central["minimum_days"]), 36500)
    for key, low, high in (("delete_delay_hours", 1, 168), ("compaction_interval_minutes", 1, 1440),
                           ("apply_retention_interval_minutes", 1, 1440), ("delete_workers", 1, 1000)):
        integer(central[key], f"central_logs.{key}", low, high)
    if central["apply_retention_interval_minutes"] % central["compaction_interval_minutes"]:
        raise ValueError("central_logs.apply_retention_interval_minutes must be a multiple of compaction_interval_minutes")
    if central["delete_request_store"] not in {"s3", "gcs", "azure", "filesystem"}:
        raise ValueError("central_logs.delete_request_store is unsupported")
    portable_absolute(central["working_directory"], "central_logs.working_directory")
    return document


def source_files(entry: Path, document: dict) -> tuple[dict, list[str]]:
    root = entry.parent.absolute()
    errors = []
    registered = {}
    components = document["components"]
    if not isinstance(components, dict):
        return {}, ["components must be a table"]
    missing = REQUIRED_COMPONENTS - set(components)
    if missing:
        errors.append(f"components missing {sorted(missing)}")
    for name, component in components.items():
        if not isinstance(component, dict) or not {"paths", "owner", "apply", "check"} <= set(component) or set(component) - {"paths", "owner", "apply", "check", "secret_refs"}:
            errors.append(f"components.{name}: missing or unknown keys")
            continue
        for field in ("owner", "check"):
            if not isinstance(component[field], str) or not component[field].strip():
                errors.append(f"components.{name}.{field} is required")
        if component["apply"] not in APPLY_MODES:
            errors.append(f"components.{name}.apply: unknown activation mode")
        refs = component.get("secret_refs", [])
        if not isinstance(refs, list):
            errors.append(f"components.{name}.secret_refs must be an array")
        else:
            for reference in refs:
                try:
                    portable_absolute(reference, f"components.{name}.secret_refs")
                except ValueError as exc:
                    errors.append(str(exc))
        paths = component["paths"]
        if not isinstance(paths, list) or not paths:
            errors.append(f"components.{name}.paths must be a non-empty array")
            continue
        for relative in paths:
            if not isinstance(relative, str) or not re.fullmatch(r"[a-zA-Z0-9_./-]+", relative):
                errors.append(f"components.{name}.paths: invalid relative path")
                continue
            pure = PurePosixPath(relative)
            if pure.is_absolute() or ".." in pure.parts or relative in (".", "config.toml") or pure.parts[0] == "generated":
                errors.append(f"components.{name}: path outside source config: {relative}")
                continue
            path = root / relative
            try:
                no_links(path)
                if not path.exists():
                    raise ValueError(f"missing config file: {relative}")
                candidates = list(path.rglob("*")) if path.is_dir() else [path]
                for candidate in candidates:
                    no_links(candidate)
                    if not candidate.is_file():
                        continue
                    key = candidate.relative_to(root).as_posix()
                    if key in registered:
                        errors.append(f"duplicate config owner: {key}")
                    registered[key] = name
            except (OSError, ValueError) as exc:
                errors.append(f"components.{name}: {relative}: {exc}")
    for path in root.rglob("*"):
        key = path.relative_to(root).as_posix()
        if key.startswith("generated/") or key == "generated" or key == entry.name:
            continue
        try:
            no_links(path)
            if path.is_file() and key not in registered:
                errors.append(f"unregistered config file: {key}")
        except ValueError:
            errors.append(f"config path contains a link: {key}")
    for relative in registered:
        path = root / relative
        try:
            contents = path.read_text(encoding="utf-8")
            if path.suffix == ".toml":
                tomllib.loads(contents)
            elif path.suffix == ".json":
                json.loads(contents)
            elif path.suffix in (".yml", ".yaml"):
                import yaml
                yaml.safe_load(contents)
            elif path.suffix == ".env":
                values = environment_values(contents)
                for key in values:
                    if (re.search(r"SECRET|PASSWORD|TOKEN|FIELD_KEY|DATABASE_URL|REDIS_URL|APIV3_KEY", key)
                            and not key.endswith(("_FILE", "_PATH", "_REF"))):
                        raise ValueError("secret-bearing variable must use external secret reference")
                if relative.startswith("tools/") and (set(values) & DERIVED_ENV or
                        ("WAL_DIR" in values and relative != "tools/backup.env")):
                    raise ValueError("tool config duplicates a derived parameter")
        except Exception as exc:
            # Do not print parser context or config values: accidental secret text must not leak.
            errors.append(f"{relative}: invalid source ({type(exc).__name__})")
    return registered, errors


def binding_errors(root: Path, document: dict) -> list[str]:
    """Check the template's actual consumers, beyond an inventory of files.

    These are integration contracts for this Compose deployment. A project
    using a different orchestrator must provide equivalent validated bindings.
    Native component checks are still required after this check passes.
    """
    import yaml

    errors = []
    try:
        compose = yaml.safe_load((root / "deploy/docker-compose.prod.yml").read_text(encoding="utf-8"))
        services = compose["services"]

        def variable(value, name, suffix=""):
            return isinstance(value, str) and re.fullmatch(r"\$\{" + name + r":\?[^}]+\}" + re.escape(suffix), value)

        for name, service in services.items():
            logging = service.get("logging", {})
            prefix = "LUZ_NGINX_LOG_" if name == "nginx" else "LUZ_LOG_"
            options = logging.get("options", {})
            if (logging.get("driver") != "json-file" or not variable(options.get("max-size"), prefix + "MAX_SIZE_MB", "m")
                    or not variable(options.get("max-file"), prefix + "MAX_FILES")):
                errors.append(f"deploy/docker-compose.prod.yml: {name} log rotation is disconnected from config.toml")

        for name, target, parameter in (("node-exporter", "/textfile", "LUZ_TEXTFILE_DIR"), ("postgres", "/wal-archive", "LUZ_WAL_DIR")):
            volumes = [item for item in services[name].get("volumes", []) if isinstance(item, dict) and item.get("target") == target]
            if len(volumes) != 1 or volumes[0].get("type") != "bind" or not variable(volumes[0].get("source"), parameter):
                errors.append(f"deploy/docker-compose.prod.yml: {name} {target} must bind {parameter} from generated/logging.env")
        if "--collector.textfile.directory=/textfile" not in services["node-exporter"].get("command", []):
            errors.append("deploy/docker-compose.prod.yml: node-exporter must collect the configured /textfile mount")
        if "../generated:/etc/prometheus/generated:ro" not in services["prometheus"].get("volumes", []):
            errors.append("deploy/docker-compose.prod.yml: Prometheus must mount generated rules")

        prometheus = yaml.safe_load((root / "monitoring/prometheus.yml").read_text(encoding="utf-8"))
        if "/etc/prometheus/generated/luz-log-cleanup-alerts.yml" not in prometheus.get("rule_files", []):
            errors.append("monitoring/prometheus.yml: log cleanup alert rules are not loaded")
        jobs = [job for job in prometheus.get("scrape_configs", []) if job.get("job_name") == document["log_cleanup"]["exporter_job"]]
        if len(jobs) != 1 or not any("node-exporter:9100" in config.get("targets", []) for config in jobs[0].get("static_configs", [])):
            errors.append("log_cleanup.exporter_job must reference the Prometheus job that scrapes node-exporter:9100")
        backup = environment_values((root / "tools/backup.env").read_text(encoding="utf-8"))
        portable_absolute(backup.get("WAL_DIR"), "tools/backup.env.WAL_DIR")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, yaml.YAMLError):
        # Avoid returning source values or parser context in diagnostics.
        errors.append("invalid native configuration bindings; check Compose, Prometheus and backup.env")
    return errors


def generated_contents(document: dict, root: Path) -> dict[str, str]:
    docker = document["container_logs"]
    journal = document["journal"]
    cleanup = document["log_cleanup"]
    central = document["central_logs"]
    quote = json.dumps
    env = "# Generated from config.toml; do not edit.\n" + "\n".join(
        f"{name}={docker[key]}" for name, key in (
            ("LUZ_LOG_MAX_SIZE_MB", "max_size_mb"), ("LUZ_LOG_MAX_FILES", "max_files"),
            ("LUZ_NGINX_LOG_MAX_SIZE_MB", "nginx_max_size_mb"), ("LUZ_NGINX_LOG_MAX_FILES", "nginx_max_files"))) + "\n"
    backup = environment_values((root / "tools/backup.env").read_text(encoding="utf-8"))
    # Portable paths reject quote/expansion characters. Single quotes preserve
    # spaces for both Bash and Compose's dotenv reader.
    env += f"LUZ_TEXTFILE_DIR='{cleanup['textfile_dir']}'\nLUZ_WAL_DIR='{backup['WAL_DIR']}'\n"
    service = f'''# Generated from config.toml; install only after the archive dry run.
[Unit]
Description=Luz closed log archive cleanup
After=local-fs.target

[Service]
Type=oneshot
ExecStart="{cleanup['python']}" "{cleanup['script']}" --config "{cleanup['installed_config']}" --apply
TimeoutStartSec={cleanup['max_duration_seconds'] + 30}s
UMask=0077
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths="{cleanup['root']}" "{cleanup['state_dir']}" "{cleanup['textfile_dir']}"
StandardOutput=journal
StandardError=journal
'''
    timer = f'''# Generated from config.toml; daemon-reload and restart the timer after changing its interval.
[Unit]
Description=Periodically clean Luz closed log archives

[Timer]
OnBootSec={cleanup['start_delay_seconds']}s
OnUnitInactiveSec={cleanup['interval_seconds']}s
Unit=luz-log-cleanup.service

[Install]
WantedBy=timers.target
'''
    match = "job, instance, policy"
    alerts = f'''# Generated from config.toml. Install the expected .prom file before enabling this group.
groups:
  - name: luz-log-cleanup
    rules:
      - alert: LogCleanupFailed
        expr: luz_log_cleanup_last_status == 0
        for: {cleanup['failure_after_seconds']}s
        labels: {{severity: warning, owner: {quote(cleanup['owner'])}}}
        annotations:
          summary: "日志清理失败；检查任务 JSON 事件、目录权限及配置"
          runbook: {quote(cleanup['runbook'])}
      - alert: LogCleanupStale
        expr: |
          (time() - luz_log_cleanup_last_success_timestamp_seconds > {cleanup['stale_after_seconds']})
          or on ({match})
          (luz_log_cleanup_expected unless on ({match}) luz_log_cleanup_last_success_timestamp_seconds)
        for: {cleanup['missing_after_seconds']}s
        labels: {{severity: warning, owner: {quote(cleanup['owner'])}}}
        annotations:
          summary: "日志清理未按期成功或从未运行；检查定时器与指标采集"
          runbook: {quote(cleanup['runbook'])}
      - alert: LogCleanupMetricsMissing
        expr: up{{job="{cleanup['exporter_job']}"}} == 1 unless on (job, instance) luz_log_cleanup_expected
        for: {cleanup['missing_after_seconds']}s
        labels: {{severity: warning, owner: {quote(cleanup['owner'])}}}
        annotations:
          summary: "日志清理的预期指标未安装或采集失败；检查 textfile 目录挂载和配置发布"
          runbook: {quote(cleanup['runbook'])}
      - alert: LogCleanupBacklog
        expr: luz_log_cleanup_backlog_files > 0
        for: {cleanup['backlog_after_seconds']}s
        labels: {{severity: warning, owner: {quote(cleanup['owner'])}}}
        annotations:
          summary: "到期日志持续积压；检查清理限额、权限及扫描上限，不能降低最低留存期"
          runbook: {quote(cleanup['runbook'])}
'''
    loki = f'''# Generated FRAGMENT, not a complete Loki configuration.
# Merge into the project's native Loki config; validate with the deployed Loki version.
# Require TSDB/v13 with 24h index period and a singleton Compactor with persistent marker storage.
# Do not apply whole-bucket expiry; retention changes do not retroactively change ingested logs.
compactor:
  working_directory: {quote(central['working_directory'])}
  retention_enabled: true
  compaction_interval: {central['compaction_interval_minutes']}m
  apply_retention_interval: {central['apply_retention_interval_minutes']}m
  retention_delete_delay: {central['delete_delay_hours']}h
  retention_delete_worker_count: {central['delete_workers']}
  delete_request_store: {central['delete_request_store']}
limits_config:
  retention_period: {central['retention_days'] * 24}h
  retention_stream:
    - selector: '{{category="security"}}'
      priority: 100
      period: {central['security_retention_days'] * 24}h
    - selector: '{{category="audit"}}'
      priority: 100
      period: {central['audit_retention_days'] * 24}h
'''
    return {
        "logging.env": env,
        "journald-luz.conf": ("# Generated local buffer policy; central retention is independent.\n[Journal]\n"
                               f"SystemMaxUse={journal['maximum_mb']}M\nSystemKeepFree={journal['keep_free_mb']}M\n"
                               f"MaxRetentionSec={journal['retention_days']}day\n"),
        "luz-log-cleanup.service": service, "luz-log-cleanup.timer": timer,
        "luz-log-cleanup-alerts.yml": alerts, "loki-retention.yml": loki,
        "luz-log-cleanup-expected.prom": "# TYPE luz_log_cleanup_expected gauge\n" + "".join(
            f'luz_log_cleanup_expected{{policy="{name}"}} 1\n' for name in cleanup["policies"]),
    }


def check_bundle(entry: Path, *, check_generated: bool = True) -> dict:
    result = {"ok": False, "errors": [], "components": {}, "environments": [], "native_checks": "not_run"}
    try:
        document = read_document(entry)
        registered, errors = source_files(entry, document)
        if not errors:
            errors.extend(binding_errors(entry.parent, document))
        result.update(components=document["components"], environments=document["environments"])
        result["errors"].extend(errors)
        digest = hashlib.sha256(entry.read_bytes())
        for relative in sorted(registered):
            digest.update(relative.encode())
            digest.update((entry.parent / relative).read_bytes())
        result["version"] = digest.hexdigest()[:12]
        if check_generated:
            for name, expected in generated_contents(document, entry.parent).items():
                path = entry.parent / "generated" / name
                no_links(path.absolute())
                if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                    result["errors"].append(f"generated/{name}: missing or stale; run render")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result["errors"].append(str(exc) if isinstance(exc, ValueError) and not isinstance(exc, tomllib.TOMLDecodeError)
                                else f"invalid config entry ({type(exc).__name__})")
    result["ok"] = not result["errors"]
    return result


def render_bundle(entry: Path) -> list[str]:
    result = check_bundle(entry, check_generated=False)
    if not result["ok"]:
        raise ValueError("; ".join(result["errors"]))
    document = read_document(entry)
    paths = []
    for name, contents in generated_contents(document, entry.parent).items():
        path = entry.parent / "generated" / name
        atomic_write(path.absolute(), contents, public=True)
        paths.append(str(path))
    return paths


def init_bundle(destination: Path) -> Path:
    destination = destination.absolute()
    no_links(destination)
    if destination.exists():
        raise ValueError("config destination already exists; update it in place without reinitializing")
    destination.mkdir(parents=True)
    shutil.copytree(CONFIG_ASSETS, destination, dirs_exist_ok=True)
    shutil.copytree(ROOT / "backend" / "config" / "runtime", destination / "runtime")
    shutil.copytree(ROOT / "assets" / "monitoring", destination / "monitoring")
    for source, target in (("docker-compose.prod.yml", "deploy/docker-compose.prod.yml"),
                           ("nginx.conf", "nginx/nginx.conf"), ("redis.conf.example", "redis/redis.conf")):
        path = destination / target
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "assets" / "deploy" / source, path)
    entry = destination / "config.toml"
    render_bundle(entry)
    return entry


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init").add_argument("directory", type=Path)
    for command in ("check", "render"):
        commands.add_parser(command).add_argument("entry", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            entry = init_bundle(args.directory)
            print(json.dumps({"entry": str(entry), **check_bundle(entry)}, ensure_ascii=False))
        elif args.command == "render":
            print(json.dumps({"generated": render_bundle(args.entry), "services_changed": False}, ensure_ascii=False))
        else:
            result = check_bundle(args.entry)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["ok"] else 1
        return 0
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
