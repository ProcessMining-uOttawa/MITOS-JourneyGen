"""The scores of a journey-discovery method, worked out by hand."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "prototype"))

import score  # noqa: E402


def members(groups: dict, key: str) -> pd.DataFrame:
    return pd.DataFrame([{"case_id": c, key: g} for g, cases in groups.items() for c in cases])


def test_pair_scores_on_a_case_worked_out_by_hand():
    # Truth: E1 = {a, b, c}, E2 = {d, e}: 4 pairs (ab, ac, bc, de).
    # Found: J1 = {a, b, c, d}, J2 = {e}: 6 pairs (ab, ac, ad, bc, bd, cd),
    # 3 of them right (ab, ac, bc). Precision 3/6, recall 3/4, F1 0.6.
    truth = members({"E1": "abc", "E2": "de"}, "episode")
    found = members({"J1": "abcd", "J2": "e"}, "journey_id")
    s = score.score(truth, found, shared=set())
    assert s["precision"] == pytest.approx(0.5)
    assert s["recall"] == pytest.approx(0.75)
    assert s["F1"] == pytest.approx(0.6)
    assert s["whole"] == pytest.approx(0.5)       # E1 lies inside J1; E2 is split
    assert s["clean"] == pytest.approx(0.5)       # J2 lies inside E2; J1 mixes two
    assert s["in 2+ journeys"] == 0
    assert pd.isna(s["shared found"])


def test_a_shared_instance_is_found_only_when_it_is_in_two_journeys():
    truth = members({"E1": "abc", "E2": "cd"}, "episode")      # c serves both
    once = members({"J1": "abc", "J2": "d"}, "journey_id")
    twice = members({"J1": "abc", "J2": "cd"}, "journey_id")
    assert score.score(truth, once, {"c"})["shared found"] == 0.0
    s = score.score(truth, twice, {"c"})
    assert s["shared found"] == 1.0 and s["in 2+ journeys"] == 1
    assert s["precision"] == s["recall"] == 1.0


def test_a_perfect_and_an_empty_answer():
    truth = members({"E1": "abc", "E2": "de"}, "episode")
    perfect = score.score(truth, members({"X": "abc", "Y": "de"}, "journey_id"), set())
    assert perfect["precision"] == perfect["recall"] == perfect["F1"] == 1.0
    singles = score.score(truth, members({i: c for i, c in enumerate("abcde")}, "journey_id"),
                          set())
    assert singles["recall"] == 0.0 and singles["F1"] == 0.0


def test_a_fixed_gap_starts_a_new_journey_after_a_quiet_spell():
    t = pd.Timestamp("2024-01-01")
    inst = pd.DataFrame({
        "case_id": ["a", "b", "c", "d"], "citizen_id": ["x", "x", "x", "y"],
        "start": [t, t + pd.Timedelta(days=3), t + pd.Timedelta(days=40), t],
        "end": [t + pd.Timedelta(hours=1), t + pd.Timedelta(days=3, hours=1),
                t + pd.Timedelta(days=40, hours=1), t + pd.Timedelta(hours=1)]})
    j = dict(zip(*score.fixed_gap(inst, 30).T.to_numpy(), strict=True))
    assert j["a"] == j["b"] != j["c"]             # 3 days apart, then 37 days
    assert j["d"] not in (j["a"], j["c"])         # another citizen, another journey


def test_a_membership_given_twice_counts_once():
    # E = {a, b}; the answer names a twice and b never, so the episode is not whole.
    truth = members({"E": "ab"}, "episode")
    found = pd.DataFrame({"case_id": ["a", "a"], "journey_id": ["J", "J"]})
    assert score.score(truth, found, set())["whole"] == 0.0


def test_an_instance_left_out_counts_as_a_journey_of_its_own():
    # E1 = {a, b}, E2 = {c}. Leaving c out and listing it alone are the same answer.
    truth = members({"E1": "ab", "E2": "c"}, "episode")
    partial = members({"J": "ab"}, "journey_id")
    explicit = members({"J": "ab", "K": "c"}, "journey_id")
    assert pd.Series(score.score(truth, partial, set())).equals(
        pd.Series(score.score(truth, explicit, set())))
    assert score.score(truth, partial, set())["whole"] == 1.0
    # an answer that names no instance of any episode: every journey is still clean
    nothing = pd.DataFrame({"case_id": ["z"], "journey_id": [1]})
    s = score.score(truth, nothing, set())
    assert s["clean"] == 1.0 and s["whole"] == 0.5 and s["recall"] == 0.0


def test_added_journeys_cannot_collide_with_the_answers_own():
    found = pd.DataFrame({"case_id": ["a"], "journey_id": ["alone:b"]})
    done = score.complete(found, ["a", "b"])
    assert sorted(done.case_id) == ["a", "b"] and done.journey_id.nunique() == 2


def test_case_ids_may_be_numbers():
    # 10 and 20 make one episode; 20 also serves a second one with 30.
    truth = pd.DataFrame({"case_id": [10, 20, 20, 30], "episode": ["E", "E", "F", "F"]})
    found = pd.DataFrame({"case_id": [10, 20, 20, 30], "journey_id": [1, 1, 2, 2]})
    s = score.score(truth, found, {20})
    assert s["F1"] == 1.0 and s["whole"] == 1.0 and s["shared found"] == 1.0
    once = pd.DataFrame({"case_id": [10, 20, 30], "journey_id": [1, 1, 2]})
    assert score.score(truth, once, {20})["shared found"] == 0.0


def test_shared_precision_is_the_share_of_flagged_instances_that_are_shared():
    # c truly serves two episodes. A method flags an instance by putting it in two journeys.
    truth = members({"E1": "abc", "E2": "cd"}, "episode")
    exact = score.score(truth, members({"J1": "abc", "J2": "cd"}, "journey_id"), {"c"})
    assert exact["shared found"] == 1.0 and exact["shared precision"] == 1.0
    # a is flagged too, wrongly: c is still found, but only one flag in two is right
    loose = score.score(truth, members({"J1": "abc", "J2": "cda"}, "journey_id"), {"c"})
    assert loose["shared found"] == 1.0 and loose["shared precision"] == 0.5
    # only a is flagged: nothing found, nothing right
    wrong = score.score(truth, members({"J1": "abc", "J2": "da"}, "journey_id"), {"c"})
    assert wrong["shared found"] == 0.0 and wrong["shared precision"] == 0.0
    # nothing flagged: there is no flag to be right or wrong about
    assert pd.isna(score.score(truth, members({"J1": "abc", "J2": "d"}, "journey_id"),
                               {"c"})["shared precision"])


def test_a_background_request_reused_by_one_episode_is_a_shared_instance():
    # S1 was requested for no life event; episode E1 later reused it. It belongs
    # to one episode only, and it is shared all the same.
    inst = pd.DataFrame({"case_id": ["S1", "S2", "S3"], "episode_id": ["", "E1", "E1"],
                         "shared_with": ["E1", "", ""]})
    truth, shared = score.truth_groups(inst)
    assert shared == {"S1"}
    assert sorted(truth[truth.episode == "E1"].case_id) == ["S1", "S2", "S3"]
    # a method that keeps S1 on its own and also puts it with the episode finds it
    twice = pd.DataFrame({"case_id": ["S1", "S1", "S2", "S3"],
                          "journey_id": ["alone", "J", "J", "J"]})
    s = score.score(truth, twice, shared)
    assert s["shared found"] == 1.0 and s["shared precision"] == 1.0
    once = pd.DataFrame({"case_id": ["S1", "S2", "S3"], "journey_id": ["J", "J", "J"]})
    assert score.score(truth, once, shared)["shared found"] == 0.0
