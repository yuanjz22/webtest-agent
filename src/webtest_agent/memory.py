"""Distil local browser experience into bounded, evidence-linked procedural hints."""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path, PureWindowsPath

from .browser import BrowserError, origin
from .models import ACTION_KINDS, Observation, Scenario
from .storage import RunStore
from .verifier import quote_is_observed


# Only words from this vocabulary may be copied from old controls into a hint.
# Typed values, DOM ids, model prose, page text and object names stay in the report.
CONTROL_WORDS = set("""
add apply archive assign attachment back board bookmark cancel card category change
check checklist clear close comment confirm copy create dashboard date delete description
details done edit email event export filter group import invite join label list login
member menu move name new next notification open options password post preferences
profile project quantity register remove rename reply reset role save search select settings
sidebar sort status submit tag task text title topic total undo update user view wiki
""".split())
CONTROL_ROLES = set("button checkbox combobox dialog input link listbox menuitem option radio searchbox select switch tab textarea textbox".split())
PROBLEMS = {"timeout", "locator", "navigation", "unsupported", "execution", "no_progress"}
STOP_EVENTS = {
    "planning_error": "planning", "verification_error": "verification",
    "orchestration_error": "scheduling", "decision_error": "decision",
    "observation_error": "observation", "budget_exhausted": "budget",
    "no_progress": "no_progress", "verdict_recheck": "unstable_page",
}
STOP_GUIDANCE = {
    "planning": "Check that a valid checkpoint plan is available before starting browser work.",
    "verification": "Recheck the evidence required by the pending checkpoint.",
    "scheduling": "Check the active stage and its pending checkpoints before selecting an objective.",
    "decision": "Reinspect the current controls before choosing the next permitted action.",
    "observation": "Obtain a fresh page observation before drawing a conclusion.",
    "budget": "Reserve browser steps for the outstanding checks.",
    "no_progress": "Inspect the current state and consider a different permitted action.",
    "unstable_page": "Recheck the target state in a fresh observation.",
    "early_stop": "Compare the pending checkpoints with current evidence before requesting a stop.",
    "execution": "Inspect the last attempted action and its prerequisites.",
}
STOPWORDS = set("""
a an and any are as at be before after both by can check click does each for from has
have in into is it its of on only open or page return select should show shows that the
then there this to use verify visible when where which with without you your
""".split())
ALIASES = {"added": "add", "adding": "add", "created": "create", "creating": "create",
           "creation": "create", "edited": "edit", "editing": "edit", "renamed": "rename",
           "renaming": "rename", "removed": "remove", "deleted": "delete", "dragging": "drag",
           "invitation": "invite", "filtering": "filter", "searching": "search",
           "membership": "member", "preference": "settings"}


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def _terms(text: str) -> set[str]:
    """Index content words without retaining task literals in the experience store."""
    tokens = re.findall(r"[a-z]{2,}|[\u3400-\u9fff]+", text.lower())
    words = set()
    for token in tokens:
        if token[0] >= "\u3400":
            words.update(token[i:i + 2] for i in range(max(1, len(token) - 1)))
        else:
            if token.endswith("s") and len(token) > 4 and not token.endswith(("ss", "us")):
                token = token[:-1]
            token = ALIASES.get(token, token)
            if token not in STOPWORDS:
                words.add(token)
    return {_digest(word) for word in words}


def _control(action: dict, element: dict) -> str:
    kind = action["kind"]
    label = re.findall(r"[a-z]+", str(element.get("name", "")).lower())
    words = list(dict.fromkeys(word for word in label if word in CONTROL_WORDS))[:3]
    role = element.get("role") or element.get("tag")
    if role in CONTROL_ROLES and role not in words:
        words.append(role)
    return f"{kind} ({' '.join(words)})" if words else kind


def _usable_observation(item: dict, directory: Path, site: tuple) -> bool:
    identifier = item["id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", identifier):
        return False
    name = identifier + ".png"
    if PureWindowsPath(item.get("screenshot", "")).name != name:
        return False
    path = (directory / name).resolve()
    try:
        observed_site = origin(item["url"])
    except BrowserError:
        # Browser error pages and about:blank have no application evidence.
        return False
    return (path.parent == directory.resolve() and path.is_file() and path.stat().st_size > 0
            and observed_site == site and bool(item.get("state_hash")))


def _distil(report: dict, directory: Path):
    """Emit a short action window at a grounded checkpoint or a repeated tool problem."""
    if report.get("planner_kind") != "llm" or report.get("memory_mode", "learn") != "learn":
        return []
    scenario = report["scenario"]
    site = origin(scenario["base_url"])
    observations = {o["id"]: o for o in report["observations"] if _usable_observation(o, directory, site)}
    verified = defaultdict(list)
    for cp in report["checkpoints"]:
        refs = cp.get("evidence_ids", [])
        if len(refs) != 1 or refs[0] not in observations or cp.get("status") not in {"PASS", "FAIL"}:
            continue
        o = observations[refs[0]]
        snapshot = Observation(o["id"], o["url"], o["text"], o["elements"], o["screenshot"], o["state_hash"],
                               downloads=o.get("downloads", []), uploads=o.get("uploads", []))
        if (cp.get("state_hash") == o["state_hash"] and cp.get("scope_url") == o["url"]
                and quote_is_observed(cp.get("quote", ""), snapshot)):
            verified[refs[0]].append(cp)

    lessons = []
    task_terms = _terms(scenario["description"])

    def add(kind, problem, summary, ref, step, terms):
        if terms:
            lessons.append((_digest(json.dumps([site, kind, problem, summary])), report["run_id"],
                            json.dumps(site), kind, problem, summary, json.dumps(sorted(terms)), ref, step))

    # Observations immediately after an action distinguish successful state changes
    # from failed attempts, stale terminal rechecks, and repeated no-ops.
    previous = pending = observation_step = None
    problem = ""
    route = []
    failures = Counter()
    last_attempt = last_error = None
    for event in report["events"]:
        kind, step = event["kind"], event["step"]
        if kind == "action":
            pending = None
            action = event["action"]
            if previous and action["kind"] in ACTION_KINDS - {"finish"}:
                element = next((el for el in previous["elements"] if el.get("id") == action.get("target")), {})
                pending = _control(action, element)
            last_attempt = pending or (action["kind"] if action["kind"] in ACTION_KINDS else None)
            last_error = None
        elif kind == "action_error":
            route.clear()
            error = event.get("error_kind")
            problem = error if error in PROBLEMS else "execution"
            last_error = problem
            if previous and pending:
                failures[(problem, pending)] += 1
                if failures[(problem, pending)] >= 2:
                    add("caution", problem,
                        f"Repeated {pending} attempts produced {problem}. Recheck the current target and prerequisites before retrying.",
                        previous["id"], step, task_terms)
            pending = None
        elif kind == "observation":
            current = observations.get(event.get("observation_id"))
            if current and previous and pending and previous["state_hash"] != current["state_hash"]:
                route = (route + [pending])[-4:]
            if current is None:
                route.clear()
                problem = ""
            previous, pending = current, None
            observation_step = step
        elif kind == "unchanged_after_action":
            problem = "no_progress"
            route.clear()
        elif kind == "no_progress" and previous:
            add("caution", "no_progress",
                "Repeated actions left the page unchanged. Inspect visible alternatives and check whether the intended state already holds.",
                previous["id"], step, task_terms)
        elif kind == "assessments":
            ref = event.get("observation_id")
            if ref is None and previous and observation_step == step:
                # Older reports omitted the id here. The checkpoint must still cite
                # this exact observation, with matching scope, hash and grounded quote.
                ref = previous["id"]
            accepted = {(r["checkpoint_id"], r.get("status")) for r in event.get("results", []) if r.get("accepted") is True}
            for cp in verified.get(ref, []):
                if (cp["id"], cp["status"]) not in accepted:
                    continue
                terms = task_terms | _terms(cp["description"])
                sequence = " → ".join(route)
                if cp["status"] == "FAIL" and not sequence:
                    add("counterexample", "", "The observed page already contradicted a requirement. Check the starting state and the target object's current evidence.", ref, step, terms)
                elif cp["status"] == "FAIL":
                    add("counterexample", "", f"After {sequence}, an observed result contradicted a requirement. Inspect the affected object and verify its displayed state.", ref, step, terms)
                elif problem and sequence:
                    add("recovery", problem, f"After {problem}, {sequence} preceded a grounded checkpoint. Reidentify the controls in the current page.", ref, step, terms)
                elif sequence:
                    add("workflow", "", f"Observed sequence before a grounded checkpoint: {sequence}. Verify the result on the current page.", ref, step, terms)
            if verified.get(ref):
                route.clear()
                problem = ""
    events = report["events"]
    if report.get("verdict") == "INCONCLUSIVE" and events and events[-1]["kind"] == "finished":
        # Use the event immediately preceding termination, not a transient error
        # from an earlier stage. The run/step also locates failures before the first screenshot.
        final_event = events[-2] if len(events) > 1 else {}
        cause = STOP_EVENTS.get(final_event.get("kind"))
        if cause is None:
            reason = events[-1].get("reason", "")
            if reason.startswith(("Actor stopped", "Orchestrator stopped")):
                cause = "early_stop"
            elif reason.startswith("Decision budget exhausted"):
                cause = "budget"
            else:
                cause = last_error or "execution"
        details = f" Last attempted action: {last_attempt}." if last_attempt else ""
        if last_error:
            details += f" That action reported {last_error}."
        summary = f"A previous test ended without a conclusive verdict ({cause}).{details} {STOP_GUIDANCE.get(cause, STOP_GUIDANCE['execution'])}"
        add("execution_failure", cause, summary, previous["id"] if previous else None,
            events[-1]["step"], task_terms)
    return lessons


class ExperienceMemory:
    def __init__(self, store: RunStore):
        self.store = store
        with store._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS experience_sources (
                lesson TEXT, run_id TEXT, site TEXT, kind TEXT, problem TEXT, summary TEXT,
                terms TEXT, observation_id TEXT, step INTEGER, PRIMARY KEY (lesson, run_id))""")
            db.execute("CREATE INDEX IF NOT EXISTS experience_site ON experience_sources(site)")

    def learn(self, report: dict) -> int:
        run_id = report["run_id"]
        candidates = _distil(report, self.store.artifact_dir(run_id))
        # A run with several equivalent checkpoints counts once. Pool their search terms.
        rows = {}
        for row in candidates:
            key = row[0]
            if key in rows:
                terms = sorted(set(json.loads(rows[key][6])) | set(json.loads(row[6])))
                row = (*row[:6], json.dumps(terms), *row[7:])
            rows[key] = row
        with self.store._connect() as db:
            db.execute("DELETE FROM experience_sources WHERE run_id=?", (run_id,))
            db.executemany("INSERT INTO experience_sources VALUES(?,?,?,?,?,?,?,?,?)", rows.values())
        return len(rows)

    def recall(self, scenario: Scenario, problem: str = "", objective: str = "") -> list[dict]:
        terms = _terms(scenario.description + " " + objective)
        with self.store._connect() as db:
            rows = db.execute("""SELECT e.* FROM experience_sources e JOIN runs r ON r.id=e.run_id
                WHERE e.site=? AND r.status='completed' ORDER BY r.created_at DESC, e.lesson""",
                              (json.dumps(origin(scenario.base_url)),)).fetchall()
        matches = {}
        for row in rows:
            prior = set(json.loads(row["terms"]))
            common = len(terms & prior)
            similarity = common / math.sqrt(len(terms) * len(prior)) if common else 0
            startup_failure = not problem and row["kind"] == "execution_failure"
            if similarity < 0.18 or (row["problem"] and row["problem"] != problem and not startup_failure):
                continue
            score = similarity + (0.65 if problem and row["problem"] == problem else 0)
            key = row["lesson"]
            if key not in matches:
                matches[key] = {"id": key, "kind": row["kind"], "hint": row["summary"],
                                "support": 0, "score": 0.0}
            item = matches[key]
            item["support"] += 1
            if score > item["score"]:
                item["score"] = round(score, 6)
                item["source"] = {"run_id": row["run_id"], "step": row["step"], "observation_id": row["observation_id"]}
        ranked = sorted(matches.values(), key=lambda m: (-m["score"], -m["support"], m["id"]))
        return ranked[:3]
