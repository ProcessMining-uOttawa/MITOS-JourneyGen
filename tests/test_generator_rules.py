"""The rules a generated log promises, checked one by one on generated data.

The byte-for-byte test of ``out/`` notices any change to the generator, but
cannot say what went wrong, and an intended change breaks it too. These tests
state the rules themselves.
"""
import copy
import datetime as dt
import json
import os

import pytest

import generate as g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = g.Catalogue(os.path.join(ROOT, "catalogue.json.gz"),
                  os.path.join(ROOT, "translations_en.json"))
with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
    BUNDLED = json.load(f)


def generated(citizens=600, seed=11, **behaviour):
    cfg = copy.deepcopy(BUNDLED)
    cfg["behaviour"].update(behaviour)
    gen = g.Generator(CAT, cfg, seed)
    gen.run(citizens)
    return gen


@pytest.fixture(scope="module")
def default_run():
    return generated()


def test_every_step_lasts_between_the_mitos_minimum_and_maximum(default_run):
    checked = 0
    for inst in default_run.instances:
        for step, start, end in inst["events"]:
            lo, hi = g.seconds(step["min"]), g.seconds(step["max"])
            if lo is None or hi is None:
                continue
            took = (end - start).total_seconds()
            assert min(lo, hi) - 1e-6 <= took <= max(max(lo, hi), 1.0) + 1e-6, (step, took)
            checked += 1
    assert checked > 1000


def test_counter_steps_happen_in_office_hours(default_run):
    checked = 0
    for inst in default_run.instances:
        if inst["channel"] != "counter":
            continue
        for step, start, end in inst["events"]:
            if (end - start).total_seconds() < g.DAY:
                assert start.weekday() < 5 and 8 <= start.hour < 15, (step["title"], start)
                checked += 1
    assert checked > 100


def test_no_instance_is_attempted_more_often_than_allowed(default_run):
    most = default_run.b["max_attempts"]
    attempts = [inst["attempt"] for inst in default_run.instances]
    assert max(attempts) <= most
    assert max(attempts) > 1                         # retries do happen
    # failures nearly always and retries always: the limit is what stops them
    stubborn = generated(300, negative_branch_weight=1.0, retry_probability=1.0,
                         max_attempts=2)
    assert max(i["attempt"] for i in stubborn.instances) == 2


def test_failure_branches_follow_their_weight():
    never = generated(negative_branch_weight=0.0, abandon_probability=0.0)
    assert not any(i["outcome"] == "unsuccessful" for i in never.instances)
    always = generated(negative_branch_weight=1.0, abandon_probability=0.0)
    assert any(i["outcome"] == "unsuccessful" for i in always.instances)


def test_reuse_follows_its_probability():
    def shared(gen):
        return sum(1 for i in gen.instances if i["shared"])
    assert shared(generated(1500, reuse_evidence_probability=0.0)) == 0
    assert shared(generated(1500, reuse_evidence_probability=1.0)) > 0


def test_a_certificate_is_reused_only_while_it_is_valid():
    gen = generated(citizens=1)
    pid = next(p for p, v in CAT.procedures.items()
               if v["validity"] is None and p not in gen.b["single_use_evidence"])
    end = dt.datetime(2024, 1, 1)
    held = {"pid": pid, "end": end}
    citizen = {"held": [held]}
    valid_days = gen.b["evidence_validity_days"]
    assert gen.held(citizen, pid, end + dt.timedelta(days=valid_days - 1)) is held
    assert gen.held(citizen, pid, end + dt.timedelta(days=valid_days + 1)) is None
    assert gen.held(citizen, pid, end - dt.timedelta(days=1)) is None   # not yet issued


def evidence_never_obtained(tmp_path, steps_of_b=1, **behaviour):
    """A run where every B requires an A and no A is ever obtained: A has two
    steps and every instance with more than one step is abandoned; B has one
    (or ``steps_of_b``, named "B 1", "B 2", ...) and no failure branch."""
    import gzip
    with gzip.open(os.path.join(ROOT, "catalogue.json.gz"), "rt", encoding="utf-8") as f:
        raw = json.load(f)
    template = raw["procedures"]["406191"]

    def procedure(name, n_steps, requires):
        steps = [dict(template["steps"][0], n=i + 1, parent=None, exit=False, min="PT1M",
                      max="PT1M", title=name if n_steps == 1 or name == "A" else f"{name} {i + 1}")
                 for i in range(n_steps)]
        return dict(template, title=name, title_en=name, steps=[], digital_steps=steps,
                    requires=requires)
    raw["procedures"] = {"100": procedure("A", 2, []),
                         "200": procedure("B", steps_of_b, [{"id": "100", "alternative": False}])}
    path = str(tmp_path / "catalogue.gz")
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(raw, f)
    cfg = copy.deepcopy(BUNDLED)
    cfg["background"].update(rate_per_year=0, services={})
    cfg["behaviour"].update({**dict(abandon_probability=1, retry_probability=0,
                                    evidence_probability=1, reuse_evidence_probability=0),
                             **behaviour})
    cfg["scenarios"] = [dict(id="s", label="S", procedures=[dict(id="200", p=1, delay_days=[0, 0])],
                             rate_per_year=dict.fromkeys(cfg["population"]["age_groups"], 1))]
    gen = g.Generator(g.Catalogue(path, os.path.join(ROOT, "translations_en.json")), cfg, 1)
    gen.run(10)
    return gen


def test_a_procedure_fails_when_its_required_evidence_was_never_obtained(tmp_path):
    gen = evidence_never_obtained(tmp_path)
    needed = [i for i in gen.instances if i["pid"] == "100"]
    goals = [i for i in gen.instances if i["pid"] == "200"]
    assert needed and all(i["outcome"] == "abandoned" for i in needed)
    # the citizen applies all the same, once, and the request is refused
    assert len(goals) == len(gen.episodes)
    assert all(i["outcome"] == "unsuccessful" for i in goals)
    assert not any(i["pid"] == "200" for c in {id(i["citizen"]): i["citizen"]
                                               for i in goals}.values() for i in c["held"])


def test_a_procedure_starts_after_every_attempt_at_its_evidence(tmp_path):
    gen = evidence_never_obtained(tmp_path)
    for ep in gen.episodes:
        mine = [i for i in gen.instances if i["episode"] is ep]
        goal = next(i for i in mine if i["role"] == "goal")
        assert all(i["end"] < goal["start"] for i in mine if i["role"] == "evidence")


def test_a_procedure_refused_for_lack_of_evidence_is_not_tried_again(tmp_path):
    gen = evidence_never_obtained(tmp_path, retry_probability=1)
    goals = [i for i in gen.instances if i["pid"] == "200"]
    assert goals and all(i["attempt"] == 1 and i["outcome"] == "unsuccessful" for i in goals)


def test_every_evidence_request_names_the_request_it_was_made_for(default_run):
    evidence = [i for i in default_run.instances if i["role"] == "evidence"]
    assert {"completed", "unsuccessful", "abandoned"} <= {i["outcome"] for i in evidence}
    for i in evidence:
        for_ = i.get("supports")
        assert for_ is not None, (i["case"], i["outcome"])
        assert for_["citizen"] is i["citizen"] and for_["episode"] is i["episode"]
        assert for_["start"] > i["end"]
        assert i["pid"] in [r["id"] for r in CAT.procedures[for_["pid"]]["requires"]]


def test_no_procedure_completes_once_evidence_requested_for_it_failed(default_run):
    # every attempt at an evidence service failed, yet the request it was for completed
    by_goal: dict = {}
    for i in default_run.instances:
        if i["role"] == "evidence" and i.get("supports"):
            by_goal.setdefault(id(i["supports"]), (i["supports"], {}))[1].setdefault(
                i["pid"], []).append(i["outcome"])
    assert by_goal
    lacking = [goal for goal, got in by_goal.values()
               if any("completed" not in outcomes for outcomes in got.values())]
    assert lacking and all(goal["outcome"] == "unsuccessful" for goal in lacking)


SYNTHETIC = "(συνθετικό βήμα)"     # how the one step that is not from MITOS is marked


def test_a_refused_request_never_shows_the_step_that_grants_it(tmp_path):
    # B has a single step, which grants it: a refused B must not show that step.
    gen = evidence_never_obtained(tmp_path)
    goals = [i for i in gen.instances if i["pid"] == "200"]
    assert goals
    for i in goals:
        titles = [step["title"] for step, _, _ in i["events"]]
        assert "B" not in titles, titles
        assert len(titles) == 1 and titles[0].endswith(SYNTHETIC)


def test_a_refusal_follows_some_but_not_all_of_the_steps(tmp_path):
    # B has four steps and no failure branch: a refused B does one to three
    # of them, in order, and then is refused.
    gen = evidence_never_obtained(tmp_path, steps_of_b=4)
    lengths = set()
    for i in (i for i in gen.instances if i["pid"] == "200"):
        titles = [step["title"] for step, _, _ in i["events"]]
        assert titles[-1].endswith(SYNTHETIC), titles
        done = titles[:-1]
        assert done == ["B 1", "B 2", "B 3"][:len(done)] and 1 <= len(done) <= 3
        assert all(end > start for _, start, end in i["events"])
        lengths.add(len(done))
    assert len(lengths) > 1


def test_every_request_refused_for_lack_of_evidence_ends_on_a_refusal(default_run):
    failed_for: dict = {}
    for i in default_run.instances:
        if i["role"] == "evidence":
            failed_for.setdefault(id(i["supports"]), (i["supports"], {}))[1].setdefault(
                i["pid"], []).append(i["outcome"])
    refused = [goal for goal, got in failed_for.values()
               if any("completed" not in outcomes for outcomes in got.values())]
    assert len(refused) > 10
    synthetic = 0
    for goal in refused:
        last = goal["events"][-1][0]["title"]
        assert g._NEGATIVE.search(last), (goal["case"], last)
        synthetic += last.endswith(SYNTHETIC)
    assert 0 < synthetic < len(refused)      # some trees have a failure branch of their own
    # and the synthetic step appears nowhere else
    others = [i for i in default_run.instances if all(i is not goal for goal in refused)]
    assert not any(step["title"].endswith(SYNTHETIC) for i in others for step, _, _ in i["events"])


def test_the_synthetic_refusal_step_has_an_english_label():
    assert g.REFUSAL["title"].endswith(SYNTHETIC)
    assert CAT.en(g.REFUSAL["title"]) == "Application refused: required evidence missing (synthetic step)"
    assert g.REFUSAL["title"] not in CAT.untranslated
    assert g.Catalogue(os.path.join(ROOT, "catalogue.json.gz"), None).en(
        g.REFUSAL["title"]).endswith("(synthetic step)")
