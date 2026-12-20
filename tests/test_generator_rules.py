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
    cfg["background"]["services"] = {}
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


# -- repeats: a service a citizen already obtained, requested again --------------
PENSION = "466053"          # Granting of basic old-age pension (private-sector employees)


def retirees(**repeats):
    """A run in which citizens of 60-74 retire often, so that some retire twice."""
    cfg = copy.deepcopy(BUNDLED)
    cfg["repeats"] = {pid: {"repeat": p} for pid, p in repeats.items()}
    gen = g.Generator(CAT, cfg, 7, rate_scale=8)
    gen.run(800)
    return gen


def pension_requests(gen):
    """Per citizen, the scenario requests of the pension, in time order."""
    out: dict = {}
    for i in sorted(gen.instances, key=lambda i: i["start"]):
        if i["pid"] == PENSION and i["role"] == "goal":
            out.setdefault(i["citizen"]["id"], []).append(i)
    return out


def test_without_a_likelihood_a_service_is_requested_again_in_a_later_life_event():
    again = [rs for rs in pension_requests(retirees()).values()
             if any(r["outcome"] == "completed" for r in rs[:-1])
             and len({r["episode"]["id"] for r in rs}) > 1]
    assert again                       # today's behaviour: some citizens retire twice


def test_a_service_already_obtained_is_not_requested_again_when_its_likelihood_is_zero():
    gen = retirees(**{PENSION: 0.0})
    for requests in pension_requests(gen).values():
        for r in requests:
            # nothing the citizen had obtained in another life event when this one happened
            assert not any(o["outcome"] == "completed" and o["episode"] is not r["episode"]
                           and o["end"] <= r["episode"]["trigger"] for o in requests), r
    counts = gen.life_event_counts()["retirement"]
    assert counts["not requested again"] > 0
    assert counts["triggers"] >= counts["episodes"] > 0


def test_a_likelihood_between_zero_and_one_lets_some_citizens_request_again():
    gen = retirees(**{PENSION: 0.5})
    counts = gen.life_event_counts()["retirement"]
    requested_again = sum(len({r["episode"]["id"] for r in rs if r["outcome"] == "completed"}) - 1
                          for rs in pension_requests(gen).values() if rs)
    assert counts["not requested again"] > 0 and requested_again > 0


def test_a_retry_inside_one_life_event_is_not_a_repeat():
    gen = retirees(**{PENSION: 0.0})
    retried = [i for i in gen.instances if i["pid"] == PENSION and i["attempt"] > 1]
    assert retried                     # an abandoned or refused request is still retried
    assert all(i["episode"] is not None for i in retried)


def test_the_services_of_one_life_event_are_not_repeats_of_each_other():
    births = [p["id"] for s in BUNDLED["scenarios"] if s["id"] == "birth_of_child"
              for p in s["procedures"]]
    gen = g.Generator(CAT, dict(copy.deepcopy(BUNDLED),
                                repeats={pid: {"repeat": 0.0} for pid in births}), 3)
    gen.run(1500)
    per_episode: dict = {}
    for i in gen.instances:
        if i["episode"] and i["episode"]["scenario"] == "birth_of_child" and i["role"] == "goal":
            per_episode.setdefault(i["episode"]["id"], set()).add(i["pid"])
    assert max(len(s) for s in per_episode.values()) >= 3


def test_repeat_likelihoods_are_checked():
    cfg = copy.deepcopy(BUNDLED)
    cfg["repeats"] = {PENSION: {"repeat": 1.5}}
    assert any("repeat" in p and PENSION in p for p in g.check(CAT, cfg))
    cfg["repeats"] = {"not-an-id": {"repeat": 0.5}}
    assert any("not-an-id" in p for p in g.check(CAT, cfg))
    cfg["repeats"] = {"99999999": {"repeat": 0.5}}          # not (or no longer) in MITOS
    assert not g.check(CAT, cfg)
    assert any("99999999" in r["text"] for r in g.review(CAT, cfg, 1000))


def test_the_bundled_repeat_file_reads_and_explains_every_value():
    repeats = g.load_repeats(os.path.join(ROOT, "repeats.json"))
    assert repeats and PENSION in repeats
    for pid, entry in repeats.items():
        assert 0 <= entry["repeat"] <= 1 and entry["why"].strip(), pid
        assert pid in CAT.procedures, pid


# -- when a service counts as obtained before ----------------------------------
def one_pension_generator(**behaviour):
    """A generator with no evidence, abandonment, failure or retry, and the
    pension never requested again: each request is one completed instance."""
    cfg = copy.deepcopy(BUNDLED)
    cfg["repeats"] = {PENSION: {"repeat": 0.0}}
    cfg["behaviour"].update(dict(evidence_depth=0, abandon_probability=0, max_attempts=1,
                                 negative_branch_weight=0), **behaviour)
    citizen = dict(id="C1", age="60-74", digital=0, region="R", held=[], obtained=set())
    return g.Generator(CAT, cfg, 1), citizen


def pension_life_event(key, delay):
    return {"id": key, "procedures": [{"id": PENSION, "p": 1, "delay_days": [delay, delay]}]}


def test_a_service_completed_later_does_not_stop_a_request_made_before():
    # Life event A on 1 January waits 180 days; B on 2 January does not wait.
    # On 2 January the citizen has not even applied for A's pension.
    gen, citizen = one_pension_generator()
    gen.episode(citizen, pension_life_event("A", 180), dt.datetime(2025, 1, 1))
    gen.episode(citizen, pension_life_event("B", 0), dt.datetime(2025, 1, 2))
    assert [i["episode"]["scenario"] for i in gen.instances] == ["A", "B"]
    assert gen.not_again == {}


def test_a_service_completed_before_a_life_event_stops_its_request():
    gen, citizen = one_pension_generator()
    gen.episode(citizen, pension_life_event("A", 0), dt.datetime(2025, 1, 1))
    gen.episode(citizen, pension_life_event("B", 0), dt.datetime(2025, 6, 1))
    assert [i["episode"]["scenario"] for i in gen.instances] == ["A"]
    assert gen.not_again == {"B": 1}


def test_a_service_obtained_as_evidence_counts_in_a_later_life_event():
    birth, authorization = "106576", "621658"
    cfg = copy.deepcopy(BUNDLED)
    cfg["repeats"] = {authorization: {"repeat": 0.0}}
    cfg["behaviour"].update(evidence_depth=1, abandon_probability=0, max_attempts=1,
                            negative_branch_weight=0)
    gen = g.Generator(CAT, cfg, 1)
    citizen = dict(id="C1", age="30-44", digital=1, region="R", held=[], obtained=set())
    for pid, year in [(birth, 2024), (authorization, 2025)]:
        gen.episode(citizen, dict(id=pid, procedures=[dict(id=pid, p=1, delay_days=[0, 0])],
                                  evidence={authorization: 1}), dt.datetime(year, 1, 1))
    services = [i for i in gen.instances if i["pid"] == authorization]
    assert [(i["role"], i["outcome"]) for i in services] == [("evidence", "completed")]
    assert services[0]["end"] < dt.datetime(2025, 1, 1)


def test_a_repeat_likelihood_the_generator_cannot_read_is_refused_by_the_check():
    cfg = copy.deepcopy(BUNDLED)
    for wrong in (0.5, {"likelihood": 0.5}, {"repeat": "half"}):
        cfg["repeats"] = {PENSION: wrong}
        problems = g.check(CAT, cfg)
        assert any(PENSION in p and '{"repeat":' in p for p in problems), wrong


def test_an_explicit_scenarios_file_without_likelihoods_runs_without_them():
    bundled = os.path.join(ROOT, "scenarios.json")
    repeats = os.path.join(ROOT, "repeats.json")
    legacy = copy.deepcopy(BUNDLED)
    assert g.repeats_for(legacy, None, None, False) == (g.load_repeats(repeats), "repeats.json")
    assert g.repeats_for(legacy, bundled, None, False) == ({}, "none")
    assert g.repeats_for(legacy, bundled, repeats, False)[1] == "repeats.json"
    saved = dict(legacy, repeats={PENSION: {"repeat": 0.2}})
    assert g.repeats_for(saved, "project.json", None, False) == (saved["repeats"],
                                                                 "in project.json")
    assert g.repeats_for(saved, "project.json", None, True) == ({}, "none")


# -- background use: a yearly rate per service ----------------------------------
SOLEMN, AUTHORISATION, PASSPORT_PHOTO = "265882", "621658", "654156"


def background_only(services, citizens=3000, seed=5):
    """Background use alone, with these per-service entries, over two years."""
    cfg = copy.deepcopy(BUNDLED)
    for s in cfg["scenarios"]:
        s["rate_per_year"] = {}
    cfg["background"] = {"services": services}
    gen = g.Generator(CAT, cfg, seed)
    gen.run(citizens)
    return gen, citizens * cfg["window"]["years"]


def yearly(gen, person_years, pid):
    """Background requests of ``pid`` per person-year."""
    return sum(1 for i in gen.instances
               if i["pid"] == pid and i["origin"] == "background") / person_years


def test_each_background_service_is_requested_at_its_own_yearly_rate():
    gen, years = background_only({SOLEMN: {"per_year": 2.0, "source": "test"},
                                  AUTHORISATION: {"per_year": 0.5, "source": "test"},
                                  PASSPORT_PHOTO: {"per_year": 0, "source": "test"}})
    assert yearly(gen, years, SOLEMN) == pytest.approx(2.0, rel=0.06)
    assert yearly(gen, years, AUTHORISATION) == pytest.approx(0.5, rel=0.08)
    assert yearly(gen, years, PASSPORT_PHOTO) == 0


def test_changing_one_background_rate_leaves_the_others_alone():
    rates = []
    for solemn in (1.0, 4.0):
        gen, years = background_only({SOLEMN: {"per_year": solemn, "source": "test"},
                                      AUTHORISATION: {"per_year": 0.5, "source": "test"}})
        rates.append(yearly(gen, years, AUTHORISATION))
    assert rates[0] == pytest.approx(0.5, rel=0.08) and rates[1] == pytest.approx(0.5, rel=0.08)


def test_a_background_rate_can_differ_by_age_group():
    gen, years = background_only({SOLEMN: {"per_year": 1.0, "source": "test",
                                           "by_age": {"75+": 0, "18-29": 3.0}}})
    by_age = {}
    for i in gen.instances:
        by_age.setdefault(i["citizen"]["age"], 0)
        by_age[i["citizen"]["age"]] += 1
    assert "75+" not in by_age                          # not requested by that group at all
    people = {}
    for i in gen.instances:
        people.setdefault(i["citizen"]["age"], set()).add(i["citizen"]["id"])
    # among citizens who requested it, the young request it about three times as often
    young, middle = (by_age[a] / len(people[a]) for a in ("18-29", "45-59"))
    assert young > 2 * middle


def test_background_rates_are_checked():
    cfg = copy.deepcopy(BUNDLED)
    for wrong, words in [({"per_year": "often"}, "per_year"), (2.0, "per_year"),
                         ({"per_year": 1, "by_age": {"teen": 1}}, "teen"),
                         ({"per_year": 1, "by_age": {"30-44": -1}}, "30-44"),
                         ({"per_year": 10 ** 6}, "background")]:
        cfg["background"] = {"services": {SOLEMN: wrong}}
        assert any(words in p for p in g.check(CAT, cfg)), wrong
    cfg["background"] = {"rate_per_year": 1.5, "services": {SOLEMN: {"per_year": 1}}}
    assert any("rate_per_year" in p for p in g.check(CAT, cfg))   # two formats at once


def test_the_bundled_background_rates_say_where_they_come_from():
    services = BUNDLED["background"]["services"]
    assert "rate_per_year" not in BUNDLED["background"]
    for pid, entry in services.items():
        assert entry["source"].strip() and pid in CAT.procedures, pid
    # by far the most frequent unrelated request, from GRNET's count (issue 23)
    others = [e["per_year"] for pid, e in services.items() if pid != SOLEMN]
    assert services[SOLEMN]["per_year"] > 3 * max(others)
    assert "GRNET" in services[SOLEMN]["source"] and "GRNET" in services[AUTHORISATION]["source"]
    assert not g.check(CAT, BUNDLED)


def test_the_background_table_of_the_app_becomes_rates_per_service():
    groups = list(BUNDLED["population"]["age_groups"])
    old = {"rate_per_year": 1.5, "services": {SOLEMN: 10, AUTHORISATION: 5}}  # release 1.1.0
    rows = [{"id": SOLEMN, "per year": 3.0, "source": "GRNET 2025",
             "18-29": None, "75+": 0.5},
            {"id": AUTHORISATION, "per year": float("nan"), "source": None},
            {"id": None, "per year": 1.0, "source": "a row added, no service"}]
    new = g.background_from_table(rows, old, groups, by_age=True,
                                  names={SOLEMN: "Solemn declaration"})
    assert "rate_per_year" not in new
    assert new["services"][SOLEMN] == {"per_year": 3.0, "service": "Solemn declaration",
                                       "source": "GRNET 2025", "by_age": {"75+": 0.5}}
    assert new["services"][AUTHORISATION]["per_year"] == 0.0
    assert set(new["services"]) == {SOLEMN, AUTHORISATION}
    assert not g.check(CAT, dict(copy.deepcopy(BUNDLED), background=new))
    # the age columns show the general rate where no group has its own: a cell
    # left at the previous rate follows a new one, a changed cell is kept
    shown = {"id": SOLEMN, "per year": 4.0, "source": "x", "18-29": 3.0, "30-44": 1.5,
             "75+": 0.5}
    moved = g.background_from_table([shown], new, groups, by_age=True)
    assert moved["services"][SOLEMN]["by_age"] == {"30-44": 1.5, "75+": 0.5}
    # with the age columns hidden, rates by age set earlier are kept
    again = g.background_from_table([dict(rows[0], **{"per year": 2.0})], new,
                                    groups, by_age=False)
    assert again["services"][SOLEMN]["by_age"] == {"75+": 0.5}


# -- the Poisson sampler ---------------------------------------------------------
@pytest.mark.parametrize("mean", [1000, 2000, 5000])
def test_a_large_poisson_mean_is_drawn_without_underflow(mean):
    # exp(-mean) underflows past about 745: draws stalled near 746 whatever the mean
    import random
    import statistics
    rng = random.Random(1)
    draws = [g.poisson(rng, mean) for _ in range(400)]
    assert statistics.mean(draws) == pytest.approx(mean, rel=0.01)
    assert statistics.pvariance(draws) == pytest.approx(mean, rel=0.2)


def test_a_small_poisson_mean_spends_the_random_numbers_as_before():
    import math
    import random

    def knuth(rng, lam):                       # the sampler of releases up to 1.1.0
        if lam <= 0:
            return 0
        limit, k, p = math.exp(-lam), 0, 1.0
        while True:
            p *= rng.random()
            if p <= limit:
                return k
            k += 1

    for mean in (0.3, 3.0, 47.5, 500.0):
        a, b = random.Random(7), random.Random(7)
        assert [g.poisson(a, mean) for _ in range(200)] == [knuth(b, mean) for _ in range(200)]


@pytest.mark.parametrize("background, words", [
    ({"rate_per_year": "1.5", "services": {SOLEMN: 1}}, "rate_per_year"),
    ({"rate_per_year": None, "services": {SOLEMN: 1}}, "rate_per_year"),
    ({"rate_per_year": float("inf"), "services": {SOLEMN: 1}}, "rate_per_year"),
    ({"rate_per_year": 1.5, "services": {SOLEMN: "10"}}, "weight"),
    ({"rate_per_year": 1.5, "services": {SOLEMN: -1}}, "weight"),
    ({"rate_per_year": 1.5, "services": {SOLEMN: 0}}, "no service to draw from"),
    ({"services": {SOLEMN: {"per_year": 1, "by_age": ["18-29"]}}}, "by_age"),
    ({"services": {SOLEMN: {"per_year": 1, "by_age": {"18-29": "two"}}}}, "18-29"),
    ({"services": [SOLEMN]}, "procedure id"),
])
def test_a_background_the_generator_cannot_read_is_refused_by_the_check(background, words):
    cfg = dict(copy.deepcopy(BUNDLED), background=background)
    problems = g.check(CAT, cfg)
    assert any(words in p for p in problems), problems


def test_a_legacy_background_with_valid_values_still_passes():
    cfg = dict(copy.deepcopy(BUNDLED), background={"rate_per_year": 1.5,
                                                   "services": {SOLEMN: 0.5, AUTHORISATION: 2}})
    assert not g.check(CAT, cfg)


def test_the_table_is_read_against_the_background_it_was_built_from():
    # the app reads its table back on every rerun, against the same original
    groups = list(BUNDLED["population"]["age_groups"])
    original = {"services": {SOLEMN: {"per_year": 0.94, "source": "x"}}}
    shown = {"id": SOLEMN, "source": "x", **dict.fromkeys(groups, 0.94)}
    once = g.background_from_table([dict(shown, **{"per year": 1.2})], original, groups, True)
    again = g.background_from_table([dict(shown, **{"per year": 1.2})], original, groups, True)
    assert once == again and "by_age" not in once["services"][SOLEMN]
    assert {g.background_rates(once, a)[0] for a in groups} == {1.2}
