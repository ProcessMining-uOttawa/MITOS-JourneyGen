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
    assert dict(zip(s1.lane, s1.reused, strict=True)) == {"E1: Birth of a child": "requested here",
                                             "E2: Getting a passport": "reused here"}
    assert len(rows) == 5                      # four instances, one of them drawn twice
    assert (rows[rows.case_id != "S1"].reused == "requested here").all()


def test_a_background_instance_reused_by_an_episode_is_in_both_lanes():
    one = pd.DataFrame({"case_id": ["S9"], "service": ["Tax certificate"], "episode_id": [""],
                        "shared_with": ["E1;E2"]})
    rows = charts.timeline_lanes(one, {"E1": "Birth of a child", "E2": "Getting a passport"})
    assert sorted(rows.lane) == ["E1: Birth of a child", "E2: Getting a passport", "background"]


def test_empty_fields_read_from_a_csv_make_no_lane():
    from io import StringIO
    read = pd.read_csv(StringIO("case_id,episode_id,shared_with\nS1,E1,\nS2,,\n"))   # NaN
    rows = charts.timeline_lanes(read, {"E1": "Passport"})
    assert sorted(rows.lane) == ["E1: Passport", "background"]
    assert (rows.reused == "requested here").all()


def lane_rows(*spans, lane="E1"):
    return pd.DataFrame({"case_id": [f"S{i}" for i in range(len(spans))], "lane": lane,
                         "start": [pd.Timestamp("2024-01-01") + pd.Timedelta(days=a)
                                   for a, _ in spans],
                         "end": [pd.Timestamp("2024-01-01") + pd.Timedelta(days=b)
                                 for _, b in spans]})


def test_requests_that_overlap_in_a_lane_are_stacked_and_later_ones_come_back_down():
    # days 0-1 and 0.5-2 overlap; the request of day 5 has the first line to itself again
    rows = charts.stack(lane_rows((0, 1), (0.5, 2), (5, 6)), pd.Timedelta(0))
    assert list(rows.slot) == [0, 1, 0]


def test_requests_too_close_to_tell_apart_are_stacked_though_they_do_not_overlap():
    # two requests of a quarter of an hour, an hour apart: on a scale of months
    # they would be drawn on top of each other
    close = lane_rows((0, 0.01), (0.05, 0.06))
    assert list(charts.stack(close, pd.Timedelta(days=1)).slot) == [0, 1]
    assert list(charts.stack(close, pd.Timedelta(0)).slot) == [0, 0]     # far enough apart
    # and nothing is widened: the real interval is kept
    assert (charts.stack(close, pd.Timedelta(days=1)).end == close.end).all()


def test_lanes_are_stacked_independently_and_order_does_not_matter():
    both = pd.concat([lane_rows((0, 2), (1, 3), lane="E1"), lane_rows((1, 2), lane="E2")],
                     ignore_index=True).iloc[::-1].reset_index(drop=True)
    rows = charts.stack(both, pd.Timedelta(0)).set_index(["lane", "start"]).slot
    assert rows.loc["E2"].tolist() == [0]
    assert rows.loc["E1"].sort_index().tolist() == [0, 1]
    assert charts.stack(both.iloc[:0], pd.Timedelta(0)).empty


def test_stacked_requests_are_placed_inside_their_lane_and_do_not_touch():
    rows = pd.DataFrame({"lane": ["A", "A", "B"], "slot": [0, 1, 0]})
    placed = charts.place(rows, ["A", "B"])
    a0, a1, b0 = placed.itertuples()
    assert a0.mid == pytest.approx(-0.2) and a1.mid == pytest.approx(0.2)    # around lane 0
    assert b0.mid == pytest.approx(1.0)                                      # alone: centred
    assert a0.bottom < a1.top                                                # a gap between
    assert -0.5 < a0.top and a1.bottom < 0.5                                 # inside the lane
    assert b0.bottom - b0.top == pytest.approx(a0.bottom - a0.top)           # same thickness
    assert charts.place(rows.iloc[:0], []).empty
