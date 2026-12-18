"""The figures behind the charts of the Inspect view, worked out by hand."""
import pandas as pd
import pytest

import charts


def test_a_box_is_the_middle_half_and_whiskers_stop_at_the_last_value_within_reach():
    # 1..9 and one far value: quartiles 3.25, 5.5, 7.75 (box length 4.5), so the
    # whiskers may reach from -3.5 to 14.5: they stop at 1 and 9, and 40 is left out.
    spans = pd.DataFrame({"scenario": ["a"] * 10, "span": [1, 2, 3, 4, 5, 6, 7, 8, 9, 40]})
    box = charts.box_stats(spans, "scenario", "span").set_index("scenario").loc["a"]
    assert box.q1 == pytest.approx(3.25) and box["median"] == pytest.approx(5.5)
    assert box.q3 == pytest.approx(7.75)
    assert box.low == 1 and box.high == 9
    assert box.n == 10 and box.beyond == 1


def test_boxes_are_per_group_and_a_single_value_is_a_flat_box():
    spans = pd.DataFrame({"scenario": ["a", "a", "a", "b"], "span": [2.0, 4.0, 6.0, 7.0]})
    box = charts.box_stats(spans, "scenario", "span").set_index("scenario")
    assert list(box.index) == ["a", "b"]
    assert tuple(box.loc["a", ["low", "q1", "median", "q3", "high"]]) == (2, 3, 4, 5, 6)
    assert tuple(box.loc["b", ["low", "q1", "median", "q3", "high"]]) == (7, 7, 7, 7, 7)
    assert charts.box_stats(spans.iloc[:0], "scenario", "span").empty


def citizen():
    return pd.DataFrame({
        "case_id": ["S1", "S2", "S3", "S4"],
        "service": ["Family certificate", "Birth allowance", "Passport", "Tax certificate"],
        "episode_id": ["E1", "E1", "E2", ""],
        "shared_with": ["E2", "", "", ""]})


def test_the_compact_timeline_has_a_lane_per_episode_and_one_for_background():
    rows = charts.timeline_lanes(citizen(), {"E1": "Birth of a child", "E2": "Getting a passport"})
    lanes = list(dict.fromkeys(rows.lane))
    assert lanes == ["E1: Birth of a child", "E2: Getting a passport", "background"]
    assert sorted(rows[rows.lane == "background"].case_id) == ["S4"]


def test_a_reused_instance_is_drawn_in_the_lane_of_each_episode_it_serves():
    rows = charts.timeline_lanes(citizen(), {"E1": "Birth of a child", "E2": "Getting a passport"})
    s1 = rows[rows.case_id == "S1"]
    assert sorted(s1.lane) == ["E1: Birth of a child", "E2: Getting a passport"]
    assert dict(zip(s1.lane, s1.reused)) == {"E1: Birth of a child": "requested here",
                                             "E2: Getting a passport": "reused here"}
    assert len(rows) == 5                      # four instances, one of them drawn twice
    assert (rows[rows.case_id != "S1"].reused == "requested here").all()


def test_a_background_instance_reused_by_an_episode_is_in_both_lanes():
    one = pd.DataFrame({"case_id": ["S9"], "service": ["Tax certificate"], "episode_id": [""],
                        "shared_with": ["E1;E2"]})
    rows = charts.timeline_lanes(one, {"E1": "Birth of a child", "E2": "Getting a passport"})
    assert sorted(rows.lane) == ["E1: Birth of a child", "E2: Getting a passport", "background"]
