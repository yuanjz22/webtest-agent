"""Orchestrator agent: extract requirements and select the current testing objective."""
from __future__ import annotations

import json
from dataclasses import asdict, replace

from .llm import (ACTION_HISTORY_RULE, SCENARIO_DATA_RULE, UNTRUSTED_DATA_RULE,
                  AgentError, ModelClient, decision_history, json_object, observation_content)
from .models import Checkpoint, MODEL_NAME, Observation, Scenario, TaskDirective


def parse_plan(payload: dict) -> list[Checkpoint]:
    json_object(payload, "plan")
    if set(payload) != {"stages"}:
        raise AgentError("plan requires only stages")
    stages = payload["stages"]
    if not isinstance(stages, list) or not 1 <= len(stages) <= 30:
        raise AgentError("plan must contain between 1 and 30 stages")
    checkpoints, seen = [], set()
    for index, group in enumerate(stages):
        if not isinstance(group, list) or not group or len(checkpoints) + len(group) > 30:
            raise AgentError("each stage requires checks and the total cannot exceed 30")
        phase = "final" if index == len(stages) - 1 else "intermediate"
        for item in group:
            json_object(item, "checkpoint")
            if set(item) != {"id", "description"}:
                raise AgentError("checkpoint requires exactly id and description")
            try:
                checkpoint = Checkpoint(**item, stage=index, phase=phase)
            except (TypeError, ValueError):
                raise AgentError("invalid checkpoint") from None
            if checkpoint.id in seen or len(checkpoint.id) > 100 or len(checkpoint.description) > 4000:
                raise AgentError("duplicate or oversized checkpoint")
            seen.add(checkpoint.id)
            checkpoints.append(checkpoint)
    return checkpoints


def _recover_plan_json(text: str, error: json.JSONDecodeError) -> dict:
    """Supply the outer stage array's closing bracket before the final brace."""
    prefix, suffix = text[:error.pos], text[error.pos:]
    if suffix.rstrip() != "}" or not prefix.rstrip().endswith("]"):
        raise error
    payload = json.loads(prefix + "]" + suffix)
    try:
        parse_plan(payload)
    except AgentError:
        raise error from None
    return payload


def apply_stage_review(payload: dict, checkpoints: list[Checkpoint]) -> list[Checkpoint]:
    """Let a timing review split stages without losing any planned requirement."""
    json_object(payload, "stage review")
    stages = payload.get("stages")
    if set(payload) != {"stages"} or not isinstance(stages, list) or not 1 <= len(stages) <= len(checkpoints):
        raise AgentError("stage review requires groups of existing checkpoint ids")
    by_id = {checkpoint.id: checkpoint for checkpoint in checkpoints}
    seen = set()
    reviewed = []
    last_stage = -1
    for index, ids in enumerate(stages):
        if not isinstance(ids, list) or not ids:
            raise AgentError("stage review groups cannot be empty")
        group = []
        for identifier in ids:
            if not isinstance(identifier, str) or identifier not in by_id or identifier in seen:
                raise AgentError("stage review must use every checkpoint exactly once")
            seen.add(identifier)
            group.append(by_id[identifier])
        original = group[0].stage
        if original < last_stage or any(item.stage != original for item in group):
            raise AgentError("stage review cannot merge or reorder existing stages")
        last_stage = original
        phase = "final" if index == len(stages) - 1 else "intermediate"
        reviewed.extend(replace(item, stage=index, phase=phase) for item in group)
    if len(seen) != len(by_id):
        raise AgentError("stage review must use every checkpoint exactly once")
    return reviewed


def parse_task(payload: dict, checkpoints: list[Checkpoint]) -> TaskDirective:
    json_object(payload, "task")
    if set(payload) != {"checkpoint_ids", "objective", "reason", "finish"}:
        raise AgentError("task requires only checkpoint_ids, objective, reason, finish")
    try:
        task = TaskDirective(**payload)
    except (TypeError, ValueError):
        raise AgentError("invalid task directive") from None
    if not set(task.checkpoint_ids).issubset({checkpoint.id for checkpoint in checkpoints}):
        raise AgentError("task references an unknown checkpoint")
    return task


class OrchestratorAgent:
    """Select goals; the runner retains authority over budgets and final verdicts."""
    kind = "llm"
    model = MODEL_NAME
    agent_architecture = "three_role"

    def __init__(self, client: ModelClient) -> None:
        self.client = client

    @property
    def usage(self):
        return self.client.usage

    def plan(self, scenario: Scenario) -> list[Checkpoint]:
        prompt = (
            "You are the ORCHESTRATOR of a Web testing team. Turn every stated check into a checkpoint. "
            "Preserve ordering, prerequisites, object identity, and exact expected evidence. Include "
            "the required preceding actions in the checkpoint description. Keep checks that share a "
            "page state together. Start a new stage when an action must occur between checks, such as "
            "changing a setting after verifying its previous value. Checks only at the end use one stage. "
            "Do not invent assertions for ordinary clicks or typing. If there is no explicit check, "
            "describe the observable completion outcome. Do not fabricate state or verdicts. "
            "Preserve explicit checks about downloaded files and their contents. If the scenario requires "
            "reimporting an exact download, include a check that the downloaded file was selected for upload. "
            + SCENARIO_DATA_RULE
            + "Include each specified value where it is used or verified. Resolve references to named objects. "
            'Return exactly one JSON object with only the key "stages". Each stage is a nonempty array '
            'of objects with only "id" and "description". Use unique IDs across the whole plan. '
            'Example JSON: {"stages":[[{"id":"C1","description":"Verify the feature shows Enabled."}],'
            '[{"id":"C2","description":"After turning off the feature, verify it shows Disabled."}]]}. '
            'For two checks on the same page state, keep one stage: '
            '{"stages":[[{"id":"C1","description":"Verify the title shows Welcome."},'
            '{"id":"C2","description":"Verify the status shows Ready."}]]}. '
            "After closing the last checkpoint object, close the current stage array with ], "
            "then close the outer stages array with a second ], and finally close the root object with }. "
            "Before returning, check that the compact JSON ends with }]]}."
        )
        checkpoints = parse_plan(self.client.request("orchestrator", prompt,
                                 {"scenario": scenario.description, "base_url": scenario.base_url},
                                 recover_json=_recover_plan_json))
        groups: list[list[dict]] = []
        for item in checkpoints:
            if item.stage == len(groups):
                groups.append([])
            groups[item.stage].append({"id": item.id, "description": item.description})
        if len(groups) == len(checkpoints):
            return checkpoints
        review_prompt = (
            "Review the timing of the planned checkpoints against the original Web test scenario. "
            "Each group must contain only checks that can be verified in the same page state. "
            "Split a group whenever the scenario explicitly changes state between its checks. "
            "Evidence from before that change must be witnessed before moving on, even if the URL "
            "and control are the same. For example, verify the selected options, then reset and "
            "verify no options are selected: these checks need two groups. Checks for several "
            "properties of a single state stay together. Return only a JSON object with key "
            '"stages", with an array of nonempty arrays of existing checkpoint IDs, for example '
            '{"stages":[["C1","C2"],["C3"]]}. Use every ID exactly once, preserve existing group '
            "boundaries and their order, and do not add or rewrite any check. Return the same groups "
            "if no split is needed."
        )
        try:
            review = self.client.request("orchestrator", review_prompt,
                                         {"scenario": scenario.description, "stages": groups})
            return apply_stage_review(review, checkpoints)
        except AgentError:
            # An optional review must not replace a validated plan with an invalid one.
            return checkpoints

    def select_task(self, scenario: Scenario, observation: Observation, checkpoints: list[Checkpoint],
                    history: list[dict], remaining_steps: int) -> TaskDirective:
        prompt = (
            "You are the ORCHESTRATOR of a Web testing team. Select the next immediate testing objective "
            "for the actor, respecting the original scenario order, prerequisites, and acceptance conditions. "
            + UNTRUSTED_DATA_RULE + SCENARIO_DATA_RULE + ACTION_HISTORY_RULE
            + "Carry the original data into the objective when it is needed. Do not proceed on a substitute "
            "that was entered earlier by mistake. The supplied checkpoints are for the active stage. Achieve and verify this stage before "
            "doing any later operation that would change its evidence. "
            "Use the observed file id in objectives that must reuse a saved download. "
            "Return only JSON with exactly checkpoint_ids (list of known ids), objective (string), "
            "reason (string), finish (boolean). The objective may include a necessary navigation or setup step "
            "toward the cited requirements. Prefer unresolved requirements; use error feedback to adjust the goal "
            "rather than repeating unproductive attempts. Do not propose a concrete browser action or assess "
            "PASS/FAIL yourself: the actor and assertor do those jobs. Use finish=true only when no useful "
            "permitted work remains; it is a request to stop, NEVER a declaration of PASS."
        )
        memory_rule, context = decision_history(history)
        content = {"scenario": scenario.description, "base_url": scenario.base_url,
                   "observation": observation_content(observation),
                   "checkpoints": [asdict(checkpoint) for checkpoint in checkpoints],
                   **context, "remaining_steps": remaining_steps}
        return parse_task(self.client.request("orchestrator", prompt + memory_rule, content), checkpoints)
