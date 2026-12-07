"""Command line entry points. Demo mode is a fixture, never an experiment result."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

from dotenv import load_dotenv

from .demo import DEFAULT_DEMO_PORT, serve_demo
from .files import resolve_upload_files
from .models import Scenario
from .storage import RunStore


def load_scenarios(path: Path) -> list[Scenario]:
    raw = path.read_text(encoding="utf-8-sig")
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()] if path.suffix == ".jsonl" else json.loads(raw)
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Scenario file must contain at least one scenario")
    ids = set()
    scenarios = []
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"id", "description", "base_url", "max_steps"}:
            raise ValueError("Unexpected fields: do not pass oracle labels to the agent")
        from .api import RunInput
        validated = RunInput(**row)
        if validated.id in ids:
            raise ValueError(f"Duplicate scenario id: {validated.id}")
        ids.add(validated.id)
        scenarios.append(Scenario(validated.id, validated.description, validated.base_url, validated.max_steps))
    return scenarios


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="webtest")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Run JSON/JSONL scenarios sequentially")
    run.add_argument("scenarios", type=Path)
    run.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    run.add_argument("--strategy", choices=["baseline", "checkpoint"], default="checkpoint")
    run.add_argument("--demo", action="store_true", help="Local scripted fixture only; not a model benchmark")
    run.add_argument("--memory", choices=["off", "read", "learn"], default="off",
                     help="Read earlier hints, or learn from this run as well")
    run.add_argument("--case", help="Run one scenario by its exact id")
    run.add_argument("--base-url", help="Override the application URL of the selected scenarios")
    run.add_argument("--storage-state", type=Path, help="Playwright storage state for the selected test account")
    run.add_argument("--upload-file", type=Path, action="append", default=[],
                     help="Make a local test file available for upload (repeatable)")
    ingest = sub.add_parser("memory-import", help="Distil existing completed development runs from a local store")
    ingest.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    selection = ingest.add_mutually_exclusive_group(required=True)
    selection.add_argument("--all", action="store_true", help="Process all eligible reports in this store")
    selection.add_argument("--run-id", action="append", help="Import a specified run (repeatable)")
    search = sub.add_parser("memory-search", help="Preview up to three applicable local hints")
    search.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    search.add_argument("--base-url", required=True)
    search.add_argument("--task", required=True)
    from .memory import PROBLEMS, STOP_GUIDANCE
    search.add_argument("--problem", choices=sorted(PROBLEMS | STOP_GUIDANCE.keys()))
    serve = sub.add_parser("serve", help="Start local workbench")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    serve.add_argument("--upload-file", type=Path, action="append", default=[],
                       help="Make a local test file available to workbench runs (repeatable)")
    demo = sub.add_parser("demo-server", help="Start the isolated demonstration application")
    demo.add_argument("--port", type=int, default=DEFAULT_DEMO_PORT)
    evaluate = sub.add_parser("evaluate", help="Score independently reviewed reports offline")
    evaluate.add_argument("manifest", type=Path)
    evaluate.add_argument("reviews", type=Path)
    evaluate.add_argument("--output", type=Path, default=Path("artifacts/evaluation.json"))
    args = parser.parse_args(argv)
    try:
        load_dotenv(Path.cwd() / ".env", override=False, encoding="utf-8-sig")
        if args.command == "serve":
            import uvicorn
            from .api import create_app
            uvicorn.run(create_app(args.artifacts, upload_files=tuple(args.upload_file)),
                        host="127.0.0.1", port=args.port)
            return 0
        if args.command == "demo-server":
            serve_demo(port=args.port)
            return 0
        if args.command == "evaluate":
            from .evaluation import evaluate_manifest
            result = evaluate_manifest(args.manifest, args.reviews)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command in {"memory-import", "memory-search"}:
            from .memory import ExperienceMemory
            store = RunStore(args.artifacts)
            memory = ExperienceMemory(store)
            if args.command == "memory-search":
                matches = memory.recall(Scenario("preview", args.task, args.base_url), args.problem or "")
                print(json.dumps(matches, ensure_ascii=False, indent=2))
                return 0
            ids = args.run_id or [r["run_id"] for r in store.list_runs() if r["status"] == "completed"]
            indexed_runs = source_count = 0
            invalid = []
            for run_id in dict.fromkeys(ids):
                try:
                    record = store.get(run_id)
                    if not record or record["status"] != "completed" or not record["report"]:
                        raise ValueError("completed report required")
                    count = memory.learn(record["report"])
                except (KeyError, ValueError, TypeError, OSError, RuntimeError) as exc:
                    invalid.append({"run_id": run_id, "error_type": type(exc).__name__})
                    continue
                source_count += count
                indexed_runs += int(count > 0)
            print(json.dumps({"requested": len(set(ids)), "contributing_runs": indexed_runs,
                              "lesson_sources": source_count, "invalid": invalid}, indent=2))
            return 2 if invalid else 0
        from .service import execute_run
        scenarios = load_scenarios(args.scenarios)
        if args.case:
            scenarios = [s for s in scenarios if s.id == args.case]
            if not scenarios:
                raise ValueError(f"Unknown case: {args.case}")
        if args.base_url:
            scenarios = [replace(s, base_url=args.base_url) for s in scenarios]
        if args.storage_state and not args.storage_state.is_file():
            raise ValueError("Playwright storage-state file does not exist")
        upload_files = resolve_upload_files(tuple(args.upload_file))
        file_options = {"upload_files": upload_files} if upload_files else {}
        if args.demo and args.memory != "off":
            raise ValueError("Memory modes read and learn require a real model run")
        store = RunStore(args.artifacts)
        errors = 0
        results = []
        for scenario in scenarios:
            if args.demo:
                from urllib.parse import urlsplit
                if scenario.id != "local-demo" or urlsplit(scenario.base_url).hostname not in {"localhost", "127.0.0.1", "::1"}:
                    raise ValueError("--demo supports only local-demo on a loopback address")
            run_id = store.create(scenario)
            try:
                report = execute_run(store, scenario, run_id, "demo" if args.demo else "llm", args.strategy,
                                     args.memory, args.storage_state, **file_options)
                results.append({"run_id": run_id, "scenario_id": scenario.id, "verdict": report["verdict"], "steps": report["steps"]})
                errors += report["verdict"] == "INCONCLUSIVE"
            except RuntimeError as exc:
                errors += 1
                results.append({"run_id": run_id, "scenario_id": scenario.id, "error": str(exc)})
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 2 if errors else 0
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())


