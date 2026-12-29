#!/usr/bin/env python3
"""Preflight a loopback ComfyUI server or run an explicit local test suite."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional

from local_comfyui_client import LocalComfyUIClient, LocalComfyUIError


_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _canonical_json(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_new_json(path: Path, value: Any) -> None:
    """Write one JSON record using exclusive creation."""
    with path.open("xb") as output:
        output.write(_canonical_json(value))


def _replace_current_run_json(path: Path, value: Any) -> None:
    """Atomically replace only the current invocation's run record."""
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("xb") as output:
        output.write(_canonical_json(value))
    os.replace(temporary, path)


def _load_json_object(path: Path) -> Dict[str, Any]:
    """Load a bounded JSON object and report safe validation errors."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise LocalComfyUIError(
            "Could not read '{}': {}".format(path, exc.strerror or "I/O error")
        ) from exc
    if not raw or len(raw) > 2 * 1024 * 1024:
        raise LocalComfyUIError("JSON input must be nonempty and at most 2 MiB.")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LocalComfyUIError("Invalid JSON in '{}'.".format(path)) from exc
    if not isinstance(value, dict):
        raise LocalComfyUIError("JSON input '{}' must contain an object.".format(path))
    return value


def load_suite(path: os.PathLike[str]) -> Dict[str, Any]:
    """Load and validate a declarative local test suite.

    Suite workflows are relative API-JSON paths confined to the suite's own
    directory tree. The runner never derives a workflow from prompt text and
    never converts editor/save JSON.

    Args:
        path: Suite JSON pathname.

    Returns:
        Validated suite mapping.

    Raises:
        LocalComfyUIError: If identifiers, tests, or workflow paths are invalid.
    """
    suite_path = Path(path).expanduser().resolve()
    suite = _load_json_object(suite_path)
    suite_id = suite.get("id")
    tests = suite.get("tests")
    if not isinstance(suite_id, str) or not _SAFE_ID.fullmatch(suite_id):
        raise LocalComfyUIError("Suite id must be a safe 1-80 character identifier.")
    if not isinstance(tests, list) or not tests:
        raise LocalComfyUIError("Suite must contain a nonempty tests list.")
    identifiers = set()
    for test in tests:
        if not isinstance(test, dict):
            raise LocalComfyUIError("Every suite test must be an object.")
        test_id = test.get("test_id")
        workflow_name = test.get("workflow")
        if not isinstance(test_id, str) or not _SAFE_ID.fullmatch(test_id):
            raise LocalComfyUIError("Every test_id must be a safe unique identifier.")
        if test_id in identifiers:
            raise LocalComfyUIError("Suite contains duplicate test_id '{}'.".format(test_id))
        identifiers.add(test_id)
        if not isinstance(workflow_name, str) or not workflow_name:
            raise LocalComfyUIError("Test '{}' requires a workflow path.".format(test_id))
        workflow_path = (suite_path.parent / workflow_name).resolve()
        if suite_path.parent != workflow_path.parent and suite_path.parent not in workflow_path.parents:
            raise LocalComfyUIError("Test workflow paths must remain beside the suite.")
        if not workflow_path.is_file():
            raise LocalComfyUIError(
                "Test '{}' workflow does not exist: {}".format(test_id, workflow_path)
            )
        LocalComfyUIClient.validate_workflow(_load_json_object(workflow_path))
    return suite


def run_suite(
    suite_path: os.PathLike[str],
    results_dir: os.PathLike[str],
    client: LocalComfyUIClient,
    total_timeout: float = 900.0,
    poll_interval: float = 1.0,
) -> Dict[str, Any]:
    """Execute each declared test once and preserve per-test run evidence.

    The results directory must be new. A failed test is recorded and does not
    trigger a retry or prevent independent later tests from running. This is a
    local execution runner, not a visual-acceptance or model-ranking reviewer.

    Args:
        suite_path: Validated suite JSON path.
        results_dir: New directory for run records and downloaded outputs.
        client: Loopback client used for all submissions.
        total_timeout: Maximum history-poll duration per test.
        poll_interval: Delay between history reads.

    Returns:
        The same summary written to ``summary.json``.

    Raises:
        FileExistsError: If the results directory already exists.
        LocalComfyUIError: If the suite or result destination is invalid.
    """
    suite_file = Path(suite_path).expanduser().resolve()
    suite = load_suite(suite_file)
    destination = Path(results_dir).expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=False)
    started_at = _utc_now()
    results: List[Dict[str, Any]] = []

    for test in suite["tests"]:
        test_id = test["test_id"]
        test_dir = destination / test_id
        test_dir.mkdir()
        workflow_path = (suite_file.parent / test["workflow"]).resolve()
        workflow_bytes = workflow_path.read_bytes()
        workflow = json.loads(workflow_bytes.decode("utf-8"))
        record: Dict[str, Any] = {
            "test_id": test_id,
            "suite_id": suite["id"],
            "workflow": test["workflow"],
            "workflow_sha256": hashlib.sha256(workflow_bytes).hexdigest(),
            "base_url": client.base_url,
            "job_id": None,
            "status": "not-submitted",
            "started_at": _utc_now(),
            "completed_at": None,
            "outputs": [],
            "error": None,
        }
        try:
            job_id = client.submit(workflow)
            record["job_id"] = job_id
            record["status"] = "submitted"
            # Persist the owned ID before polling so a later local failure cannot
            # erase the only handle needed to inspect the submitted job.
            _write_new_json(test_dir / "run.json", record)
            job = client.wait_for_job(
                job_id,
                total_timeout=total_timeout,
                poll_interval=poll_interval,
            )
            paths = client.download_outputs(job, test_dir / "outputs")
            for output_path in paths:
                if not output_path.is_file() or output_path.stat().st_size == 0:
                    raise LocalComfyUIError(
                        "Output verification failed for '{}'.".format(output_path)
                    )
                record["outputs"].append(
                    {
                        "path": str(output_path.relative_to(destination)),
                        "bytes": output_path.stat().st_size,
                        "sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
                    }
                )
            record["status"] = "succeeded"
        except (LocalComfyUIError, OSError, ValueError) as exc:
            record["status"] = "failed"
            record["error"] = str(exc)[:1000]
        record["completed_at"] = _utc_now()
        # Replace only this invocation's record atomically; an owned submitted
        # ID is never exposed to an unlink-and-recreate persistence gap.
        _replace_current_run_json(test_dir / "run.json", record)
        results.append(record)

    summary = {
        "schema_version": 1,
        "suite_id": suite["id"],
        "base_url": client.base_url,
        "started_at": started_at,
        "completed_at": _utc_now(),
        "total": len(results),
        "succeeded": sum(item["status"] == "succeeded" for item in results),
        "failed": sum(item["status"] == "failed" for item in results),
        "visual_review": "not-performed",
        "tests": results,
    }
    _write_new_json(destination / "summary.json", summary)
    return summary


def main(argv: Optional[List[str]] = None) -> int:
    """Run the command-line interface and return a process exit status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8188")
    parser.add_argument("--request-timeout", type=float, default=30.0)
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="read-only server/model/node preflight")
    check.add_argument("--output", type=Path, help="new JSON report pathname")

    run = subparsers.add_parser("run", help="execute an explicit local API-graph suite")
    run.add_argument("--suite", type=Path, required=True)
    run.add_argument("--results-dir", type=Path, required=True)
    run.add_argument("--total-timeout", type=float, default=900.0)
    run.add_argument("--poll-interval", type=float, default=1.0)
    run.add_argument(
        "--execute",
        action="store_true",
        help="required acknowledgment that this command submits local jobs",
    )
    args = parser.parse_args(argv)

    try:
        client = LocalComfyUIClient(args.base_url, args.request_timeout)
        if args.command == "check":
            report = client.server_report()
            if args.output:
                output = args.output.expanduser().resolve()
                if not output.parent.is_dir():
                    raise LocalComfyUIError("Report parent directory does not exist.")
                _write_new_json(output, report)
            print(json.dumps(report, indent=2, sort_keys=True))
            return 0
        if not args.execute:
            parser.error("run requires --execute; check and suite loading never submit jobs")
        summary = run_suite(
            args.suite,
            args.results_dir,
            client,
            total_timeout=args.total_timeout,
            poll_interval=args.poll_interval,
        )
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if summary["failed"] == 0 else 1
    except (LocalComfyUIError, OSError, ValueError) as exc:
        print("Local ComfyUI test failed: {}".format(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
