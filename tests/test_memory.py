import json
from dataclasses import asdict

import pytest

from webtest_agent.llm import decision_history
from webtest_agent.memory import ExperienceMemory
from webtest_agent.models import Action, ActionDecision, AssessmentResult, Checkpoint, Scenario, TaskDirective
from webtest_agent.runner import run_scenario
from webtest_agent.storage import RunStore


class Roles:
    kind = "llm"

    def __init__(self):
        self.contexts = []

    def plan(self, scenario):
        return [Checkpoint("C1", "Verify the project was created")]

    def select_task(self, scenario, observation, checkpoints, history, remaining):
        self.contexts.append(decision_history(history)[1])
        return TaskDirective(["C1"], "Create a project")

    def decide(self, scenario, observation, task, history, remaining):
        self.contexts.append(decision_history(history)[1])
        return ActionDecision(Action("click", observation.elements[0]["id"]))

    def assess(self, scenario, observation, checkpoints, previous, action):
        if observation.text == "done":
            return AssessmentResult([{"checkpoint_id": "C1", "status": "PASS", "quote": "done",
                                      "evidence_ids": [observation.id], "reason": "Observed result"}])
        return AssessmentResult()


def test_cross_run_recall_is_grounded_scoped_and_idempotent(tmp_path, browser_factory):
    store = RunStore(tmp_path)
    memory = ExperienceMemory(store)
    scenario = Scenario("dev", "Create project named VioletSecret", "http://localhost")
    def run(fail_once=False):
        run_id = store.create(scenario)
        roles = Roles()
        browser = browser_factory(store.artifact_dir(run_id))
        if fail_once:
            def once(action):
                if action.kind == "click":
                    browser.execute = execute
                    raise RuntimeError("private tool detail")
                execute(action)
            execute = browser.execute
            browser.execute = once
        report = run_scenario(scenario, roles, browser, run_id, actor=roles, assertor=roles,
                              recall=memory.recall, memory_mode="learn")
        store.save(report)
        return asdict(report), roles

    first, _ = run()
    assert memory.learn(first) == memory.learn(first) == 1
    suggestion, = memory.recall(scenario)
    assert suggestion["kind"] == "workflow" and suggestion["support"] == 1
    assert "VioletSecret" not in json.dumps(suggestion) and suggestion["source"]["observation_id"] == "E2"
    for other in (Scenario("x", "Create project named VioletSecret", "http://localhost:81"),
                  Scenario("x", "Publish music playlist", scenario.base_url)):
        assert memory.recall(other) == []
    recovered, roles = run(True)
    assert recovered["verdict"] == "PASS" and recovered["steps"] == 3
    assert all(c["prior_experience"] for c in roles.contexts)
    assert [e["trigger"] for e in recovered["events"] if e["kind"] == "memory_recall"] == ["start", "execution"]
    assert memory.learn(recovered) == 1
    assert memory.recall(scenario, "execution")[0]["kind"] == "recovery"
    second, _ = run()
    assert memory.learn(second) == 1 and memory.recall(scenario)[0]["support"] == 2

    # Legacy events lacked an explicit observation id. Re-index only a matching
    # checkpoint at the same step with a retained screenshot and grounded quote.
    first.pop("memory_mode")
    first["events"] = [e for e in first["events"] if e.get("observation_id") != "E3" and e["kind"] != "verdict_confirmed"]
    for event in first["events"]:
        if event["kind"] == "assessments":
            event.pop("observation_id", None)
    assert memory.learn(first) == 1
    first["checkpoints"][0]["quote"] = "unobserved answer"
    assert memory.learn(first) == 0 and memory.recall(scenario)[0]["support"] == 1
    assert memory.learn({**second, "memory_mode": "read"}) == 0
    assert memory.learn({**second, "planner_kind": "demo_fixture"}) == 0


@pytest.mark.parametrize("cause", ["planning", "budget", "early_stop"])
def test_inconclusive_runs_leave_searchable_failure_experience(tmp_path, browser_factory, cause):
    store = RunStore(tmp_path)
    memory = ExperienceMemory(store)
    scenario = Scenario("failure", "Create a project", "http://localhost", 1 if cause == "budget" else 5)
    run_id = store.create(scenario)
    roles = Roles()
    if cause == "planning":
        def fail_plan(scenario):
            raise RuntimeError("sensitive diagnostic")
        roles.plan = fail_plan
    elif cause == "early_stop":
        roles.decide = lambda *args: ActionDecision(Action("finish"))
    report = run_scenario(scenario, roles, browser_factory(store.artifact_dir(run_id)), run_id,
                          actor=roles, assertor=roles, memory_mode="learn")
    assert report.verdict == "INCONCLUSIVE"
    store.save(report)
    assert memory.learn(asdict(report)) == memory.learn(asdict(report)) == 1
    hit, = memory.recall(scenario)
    assert hit["kind"] == "execution_failure" and hit["support"] == 1
    assert cause in hit["hint"] and "sensitive diagnostic" not in hit["hint"]
    assert hit["source"]["step"] == report.steps
    assert (hit["source"]["observation_id"] is None) == (cause == "planning")
    assert memory.recall(scenario, cause)[0]["id"] == hit["id"]
    assert memory.recall(scenario, "timeout") == []


def test_initial_evidence_can_yield_a_counterexample(tmp_path, browser_factory):
    store = RunStore(tmp_path)
    scenario = Scenario("initial", "Verify project starts empty", "http://localhost")
    run_id = store.create(scenario)
    roles = Roles()
    def assess(scenario, observation, *args):
        return AssessmentResult([{"checkpoint_id": "C1", "status": "FAIL", "quote": observation.text,
                                  "reason": "Unexpected initial state", "evidence_ids": [observation.id]}])
    roles.assess = assess
    report = run_scenario(scenario, roles, browser_factory(store.artifact_dir(run_id)), run_id,
                          actor=roles, assertor=roles, memory_mode="learn")
    assert report.verdict == "FAIL" and report.steps == 1
    store.save(report)
    memory = ExperienceMemory(store)
    assert memory.learn(asdict(report)) == 1
    assert memory.recall(scenario)[0]["kind"] == "counterexample"
