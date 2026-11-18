#!/usr/bin/env python3
"""Clean closed local log archives from config/config.toml. Preview unless --apply.

Python >= 3.11, standard library only. This does not rotate active logs, touch
Docker's log files, delete database rows, or implement an object-store lifecycle.
Producers close/compress an archive, reset its mtime, then atomically rename it to
*.log.closed / *.jsonl.closed (optionally .gz before .closed). See config-logging.md.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import sys
import time
import tomllib
import uuid

DAY = 86400
# Conservative day equivalents of the skill's existing retention policy.
# Projects can raise minimum_days; this tool never manages financial/PI databases.
MINIMUM_DAYS = {"debug": 1, "tool": 30, "runtime": 184, "security": 184, "audit": 366}
NAME = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
CLOSED = re.compile(r"^.+\.(?:log|jsonl)(?:\.gz)?\.closed$")
FIELDS = {"root", "state_dir", "textfile_dir", "interval_seconds", "max_files", "max_bytes", "max_scan_files",
          "max_duration_seconds", "stale_after_seconds", "backlog_after_seconds", "failure_after_seconds",
          "missing_after_seconds", "start_delay_seconds", "exporter_job", "owner", "runbook",
          "python", "script", "installed_config", "policies"}
POLICY_FIELDS = {"directory", "category", "retention_days", "minimum_days", "legal_hold"}
STATE_FIELDS = {"last_run", "last_success", "last_status", "backlog_files", "failures_total",
                "deleted_files_total", "deleted_bytes_total"}


def integer(value, key: str, minimum: int, maximum: int) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{key}: expected integer in {minimum}..{maximum}")


def portable_absolute(value, key: str):
    # These paths also enter systemd, Compose and a sourced .env file. Keep
    # Unicode letters/digits and spaces, but reject expansion/control syntax.
    if (not isinstance(value, str) or not value or value != value.strip()
            or not all(c.isalnum() or c in "/\\._-: " for c in value)):
        raise ValueError(f"{key}: expected a plain absolute path")
    path = PureWindowsPath(value) if PureWindowsPath(value).is_absolute() else PurePosixPath(value)
    if not path.is_absolute() or ".." in path.parts or path == path.parent:
        raise ValueError(f"{key}: expected a non-root absolute path without '..'")
    return path


def validate_settings(settings: dict) -> None:
    if not isinstance(settings, dict) or set(settings) != FIELDS:
        actual = set(settings) if isinstance(settings, dict) else set()
        raise ValueError(f"log_cleanup: missing {sorted(FIELDS - actual)}, unknown {sorted(actual - FIELDS)}")
    paths = {key: portable_absolute(settings[key], f"log_cleanup.{key}")
             for key in ("root", "state_dir", "textfile_dir", "python", "script", "installed_config")}
    for left, right in (("root", "state_dir"), ("root", "textfile_dir"), ("state_dir", "textfile_dir")):
        if paths[left].is_relative_to(paths[right]) or paths[right].is_relative_to(paths[left]):
            raise ValueError(f"log_cleanup: {left} and {right} must be separate directories")
    root = str(paths["root"]).replace("\\", "/").lower()
    if root == "/var/log" or any(root == p or root.startswith(p + "/") for p in ("/var/lib/docker", "/proc", "/sys", "/dev")):
        raise ValueError("log_cleanup.root: use a dedicated archive directory, never a managed system directory")
    for key, low, high in (("interval_seconds", 60, 604800), ("max_files", 1, 100000),
                           ("max_bytes", 1, 10**12), ("max_scan_files", 1, 1000000),
                           ("max_duration_seconds", 1, 3600), ("stale_after_seconds", 60, 1209600),
                           ("backlog_after_seconds", 60, 1209600), ("failure_after_seconds", 0, 86400),
                           ("missing_after_seconds", 0, 86400), ("start_delay_seconds", 1, 3600)):
        integer(settings[key], f"log_cleanup.{key}", low, high)
    if settings["max_scan_files"] < settings["max_files"]:
        raise ValueError("log_cleanup.max_scan_files must be >= max_files")
    if settings["max_duration_seconds"] >= settings["interval_seconds"]:
        raise ValueError("log_cleanup.max_duration_seconds must be < interval_seconds")
    if settings["stale_after_seconds"] < settings["interval_seconds"] + settings["max_duration_seconds"]:
        raise ValueError("log_cleanup.stale_after_seconds must cover interval_seconds + max_duration_seconds")
    for key in ("owner", "runbook"):
        if not isinstance(settings[key], str) or not settings[key].strip():
            raise ValueError(f"log_cleanup.{key} is required")
    if not isinstance(settings["exporter_job"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", settings["exporter_job"]):
        raise ValueError("log_cleanup.exporter_job must be a simple Prometheus job label")
    policies = settings["policies"]
    if not isinstance(policies, dict) or not 1 <= len(policies) <= 50:
        raise ValueError("log_cleanup.policies: expected 1..50 named policies")
    directories = []
    for name, policy in policies.items():
        if not NAME.fullmatch(name) or not isinstance(policy, dict) or set(policy) != POLICY_FIELDS:
            raise ValueError(f"log_cleanup.policies.{name}: invalid name or fields")
        directory = policy["directory"]
        if not isinstance(directory, str) or not re.fullmatch(r"[a-zA-Z0-9_/-]+", directory):
            raise ValueError(f"log_cleanup.policies.{name}.directory: expected relative directory")
        relative = PurePosixPath(directory)
        if relative.is_absolute() or relative == PurePosixPath(".") or ".." in relative.parts:
            raise ValueError(f"log_cleanup.policies.{name}.directory escapes root")
        if any(relative.is_relative_to(other) or other.is_relative_to(relative) for other in directories):
            raise ValueError("log_cleanup: policy directories must not overlap")
        directories.append(relative)
        category = policy["category"]
        if category not in MINIMUM_DAYS:
            raise ValueError(f"log_cleanup.policies.{name}.category is not registered")
        integer(policy["minimum_days"], f"{name}.minimum_days", MINIMUM_DAYS[category], 36500)
        integer(policy["retention_days"], f"{name}.retention_days", policy["minimum_days"], 36500)
        if type(policy["legal_hold"]) is not bool:
            raise ValueError(f"{name}.legal_hold must be boolean")


def no_links(path: Path) -> None:
    """Check existing ancestors as well as the leaf, including Windows junctions."""
    if not path.is_absolute():
        raise ValueError("cleanup paths must be absolute on the executing host")
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("cleanup paths may not contain symlinks or reparse points")


def ensure_directory(path: Path, *, public: bool = False) -> None:
    no_links(path)
    created = not path.exists()
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    no_links(path)
    if not path.is_dir():
        raise ValueError("expected directory")
    if created and public:
        # A service UMask=0077 must not hide new textfile/generated directories
        # from the unprivileged exporter. Never change existing directory modes.
        path.chmod(0o755)


@contextmanager
def exclusive_lock(state_dir: Path):
    """OS-owned lock; released on process exit, including a crash."""
    ensure_directory(state_dir)
    path = state_dir / "cleanup.lock"
    no_links(path)
    with path.open("a+b") as handle:
        if os.fstat(handle.fileno()).st_nlink != 1:
            raise ValueError("cleanup lock must not have multiple hard links")
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise BlockingIOError("another cleanup is running") from exc
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def atomic_write(path: Path, content: str, *, public: bool = False) -> None:
    public = public or path.suffix == ".prom"
    ensure_directory(path.parent, public=public)
    no_links(path)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.chmod(0o644 if public else 0o600)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def identity(info) -> tuple:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink


def unlink_archive(directory: Path, name: str, expected, directory_info) -> bool:
    """Remove exactly one unchanged closed file. Never recurse or follow a link."""
    no_links(directory)
    current_directory = directory.stat()
    if (current_directory.st_dev, current_directory.st_ino) != (directory_info.st_dev, directory_info.st_ino):
        raise ValueError("archive directory changed during cleanup")
    if os.unlink in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
        descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            opened = os.fstat(descriptor)
            if (opened.st_dev, opened.st_ino) != (directory_info.st_dev, directory_info.st_ino):
                raise ValueError("archive directory changed during cleanup")
            try:
                os.stat(name + ".hold", dir_fd=descriptor, follow_symlinks=False)
                return False
            except FileNotFoundError:
                pass
            current = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            if identity(current) != identity(expected) or not stat.S_ISREG(current.st_mode):
                return False
            os.unlink(name, dir_fd=descriptor)
        finally:
            os.close(descriptor)
    else:
        # Windows: archive directories must be writable only by the trusted
        # producer/cleaner. Recheck ancestors/identity immediately before unlink.
        path = directory / name
        if os.path.lexists(str(path) + ".hold"):
            return False
        current = path.lstat()
        if identity(current) != identity(expected) or not stat.S_ISREG(current.st_mode):
            return False
        if getattr(current, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return False
        path.unlink()
    return True


class InvalidCleanupState(ValueError):
    """State must be repaired before any destructive work can continue."""


def read_state(path: Path) -> dict:
    no_links(path)
    if not path.exists():
        return {}
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict):
        raise InvalidCleanupState()
    for name, row in state.items():
        if not NAME.fullmatch(name) or not isinstance(row, dict) or set(row) != STATE_FIELDS:
            raise InvalidCleanupState()
        for key in ("last_run", "last_success"):
            if type(row[key]) not in (int, float) or not 0 <= row[key] <= 253402300799:
                raise InvalidCleanupState()
        for key in STATE_FIELDS - {"last_run", "last_success"}:
            if type(row[key]) is not int or row[key] < 0:
                raise InvalidCleanupState()
        if row["last_status"] not in (0, 1) or row["last_success"] > row["last_run"]:
            raise InvalidCleanupState()
    return state


def _execute(settings: dict, apply: bool, now: float, version: str) -> dict:
    start = time.monotonic()
    deadline = start + settings["max_duration_seconds"]
    report = {"status": "ok", "dry_run": not apply, "config_version": version, "policies": {}}
    state_path = Path(settings["state_dir"]) / "cleanup-state.json"
    state = {}
    invalid_state = False
    if apply:
        try:
            state = read_state(state_path)
        except (OSError, ValueError):
            # Preserve the damaged input for recovery, stop before scanning or
            # deleting, and publish failure metrics using the validated config.
            state = {}
            invalid_state = True
    used_files = used_bytes = scanned = 0
    for name, policy in settings["policies"].items():
        row = {"eligible_files": 0, "deleted_files": 0, "deleted_bytes": 0, "backlog_files": 0,
               "protected_files": 0, "scan_truncated": False, "errors": []}
        report["policies"][name] = row
        directory = Path(settings["root"]) / policy["directory"]
        candidates = []
        try:
            if invalid_state:
                raise InvalidCleanupState()
            no_links(directory)
            directory_info = directory.stat()
            with os.scandir(directory) as entries:
                for entry in entries:
                    if scanned >= settings["max_scan_files"] or time.monotonic() >= deadline:
                        row["scan_truncated"] = True
                        row["errors"].append("scan_limit_or_deadline")
                        break
                    scanned += 1
                    if not CLOSED.fullmatch(entry.name):
                        continue
                    # Windows DirEntry.stat caches zero for st_ino/st_dev/st_nlink;
                    # lstat obtains the actual identity needed for safe deletion.
                    info = (directory / entry.name).lstat()
                    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                        row["protected_files"] += 1
                        continue
                    if policy["legal_hold"] or os.path.lexists(str(directory / entry.name) + ".hold"):
                        row["protected_files"] += 1
                        continue
                    if info.st_mtime <= now - policy["retention_days"] * DAY:
                        candidates.append((entry.name, info))
            candidates.sort(key=lambda item: (item[1].st_mtime, item[0]))
            row["eligible_files"] = len(candidates)
            for filename, info in candidates:
                if time.monotonic() >= deadline:
                    break
                if used_files >= settings["max_files"] or used_bytes + info.st_size > settings["max_bytes"]:
                    continue
                if not apply:
                    continue
                try:
                    if unlink_archive(directory, filename, info, directory_info):
                        row["deleted_files"] += 1
                        row["deleted_bytes"] += info.st_size
                        used_files += 1
                        used_bytes += info.st_size
                    else:
                        row["protected_files"] += 1
                except (OSError, ValueError) as exc:
                    # Error class only: file names and exception messages can contain sensitive data.
                    row["errors"].append(type(exc).__name__)
        except (OSError, ValueError) as exc:
            row["errors"].append(type(exc).__name__)
        # A filesystem call cannot be interrupted safely. Check again after it
        # returns, including the final delete, rather than reporting a timeout
        # as an ordinary quota-limited successful run.
        if time.monotonic() >= deadline:
            row["errors"].append("deadline_exceeded")
        row["backlog_files"] = row["eligible_files"] - row["deleted_files"] + int(row["scan_truncated"])
        if row["errors"]:
            report["status"] = "failed"
        if apply:
            previous = state.get(name, {})
            state[name] = {
                "last_run": now, "last_success": previous.get("last_success", 0) if row["errors"] else now,
                "last_status": int(not row["errors"]), "backlog_files": row["backlog_files"],
                "failures_total": previous.get("failures_total", 0) + int(bool(row["errors"])),
                "deleted_files_total": previous.get("deleted_files_total", 0) + row["deleted_files"],
                "deleted_bytes_total": previous.get("deleted_bytes_total", 0) + row["deleted_bytes"],
            }
    if apply:
        state = {name: state[name] for name in settings["policies"]}
        if not invalid_state:
            atomic_write(state_path, json.dumps(state, indent=2) + "\n")
        metrics = []
        for field, metric, kind in (
            ("last_run", "last_run_timestamp_seconds", "gauge"),
            ("last_success", "last_success_timestamp_seconds", "gauge"),
            ("last_status", "last_status", "gauge"), ("backlog_files", "backlog_files", "gauge"),
            ("failures_total", "failures_total", "counter"),
            ("deleted_files_total", "deleted_files_total", "counter"),
            ("deleted_bytes_total", "deleted_bytes_total", "counter"),
        ):
            metrics.append(f"# TYPE luz_log_cleanup_{metric} {kind}")
            metrics.extend(f'luz_log_cleanup_{metric}{{policy="{name}"}} {values[field]}' for name, values in state.items())
        metrics += ["# TYPE luz_log_cleanup_config_info gauge", f'luz_log_cleanup_config_info{{version="{version}"}} 1']
        atomic_write(Path(settings["textfile_dir"]) / "luz_log_cleanup.prom", "\n".join(metrics) + "\n")
    report["duration_seconds"] = round(time.monotonic() - start, 6)
    return report


def cleanup(settings: dict, *, apply: bool = False, now: float | None = None) -> dict:
    validate_settings(settings)
    for key in ("root", "state_dir", "textfile_dir"):
        no_links(Path(settings[key]))
    for policy in settings["policies"].values():
        no_links(Path(settings["root"]) / policy["directory"])
    version = hashlib.sha256(json.dumps(settings, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]
    timestamp = time.time() if now is None else now
    if not apply:
        return _execute(settings, False, timestamp, version)
    try:
        with exclusive_lock(Path(settings["state_dir"])):
            return _execute(settings, True, timestamp, version)
    except BlockingIOError:
        return {"status": "locked", "dry_run": False, "config_version": version, "policies": {}}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="Unified config/config.toml entry")
    parser.add_argument("--apply", action="store_true", help="Delete eligible closed archives; default is preview")
    args = parser.parse_args(argv)
    run_id = uuid.uuid4().hex

    def emit(event, outcome, **fields):
        print(json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                          "service": "luz-log-cleanup", "env": os.environ.get("LUZ_ENV", "prod"),
                          "level": "ERROR" if outcome == "failure" else "INFO", "event": event,
                          "outcome": outcome, "run_id": run_id, "trace_id": run_id, **fields}, ensure_ascii=False))
    try:
        document = tomllib.loads(args.config.read_text(encoding="utf-8"))
        settings = document["log_cleanup"]
        validate_settings(settings)
        emit("log.cleanup_started", "dry_run" if not args.apply else "started")
        result = cleanup(settings, apply=args.apply)
        failed = result["status"] == "failed"
        emit("log.cleanup_failed" if failed else "log.cleanup_completed",
             "failure" if failed else ("dry_run" if not args.apply else result["status"]), **result)
        return 1 if failed else 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        emit("log.cleanup_failed", "failure", error={"type": type(exc).__name__})
        return 2


if __name__ == "__main__":
    sys.exit(main())
