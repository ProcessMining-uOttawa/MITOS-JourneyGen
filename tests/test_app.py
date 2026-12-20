"""Drive the app without a browser: every view renders, a log is generated in
both formats, and the views that need a log work on it.

    python -m pytest tests -q
"""
import io
import json
import os
import zipfile

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIEWS = ["Start", "Scenarios", "Population", "Generate", "Inspect", "Score a method",
         "Bundles to integrate", "Catalogue"]


def start() -> AppTest:
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=300)
    at.run()
    assert not at.exception, at.exception
    return at


def go(at: AppTest, view: str) -> AppTest:
    at.sidebar.radio[0].set_value(view).run()
    assert not at.exception, (view, at.exception)
    return at


def button(at: AppTest, label: str):
    return next(b for b in at.button if b.label == label)


def test_every_view_renders_before_a_log_exists():
    at = start()
    assert at.session_state["view"] == "Start"       # newcomers land on the guide
    for view in VIEWS:
        go(at, view)
    assert not at.error


def test_the_start_page_leads_to_generate():
    at = start()
    labels = {b.label for b in at.button}
    for view in VIEWS[1:]:                 # every entry of the menu is introduced
        assert any(l.startswith("Go to " + view.split()[0]) for l in labels), view
    button(at, "Go to Generate").click().run()
    assert not at.exception, at.exception
    assert at.session_state["view"] == "Generate"
    assert any(b.label == "Generate" for b in at.button)


def test_a_scenario_is_a_story_first_and_an_editor_on_request():
    at = go(start(), "Scenarios")
    text = " ".join(m.value for m in at.markdown)
    assert "Declaration of a death that occurred in Greece" in text and "always" in text
    assert not any(n.label == "Name" for n in at.text_input)
    next(t for t in at.toggle if t.label == "Edit this scenario").set_value(True).run()
    assert not at.exception, at.exception
    assert any(n.label == "Name" for n in at.text_input)
    assert any("Step 2" in h.value for h in at.subheader)


def test_picking_a_life_event_once_is_enough():
    at = go(start(), "Scenarios")
    pick = next(s for s in at.selectbox if s.label.startswith("Pick a life event"))
    pick.set_value(1).run()
    assert not at.exception, at.exception
    assert any("#### Birth of a child" in m.value for m in at.markdown)
    # and the choice is still there after another view was visited
    go(at, "Population")
    go(at, "Scenarios")
    assert any("#### Birth of a child" in m.value for m in at.markdown)


def test_the_method_guide_opens_as_a_page_of_its_own():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=300)
    at.query_params["guide"] = "methods"
    at.run()
    assert not at.exception, at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Methods for finding journeys" in text and "Hawkes process + register" in text
    assert not at.sidebar.radio


def test_unrealistic_values_are_pointed_out_where_they_are_set():
    at = start()
    cfg = at.session_state["cfg"]
    cfg["scenarios"][0]["rate_per_year"] = {"45-59": 0.6}
    cfg["background"]["services"] = {}          # no background use
    go(at, "Scenarios")
    assert any("twice or more" in w.value for w in at.warning)
    go(at, "Population")
    assert any("no background use" in w.value for w in at.warning)
    go(at, "Generate")
    assert any("twice or more" in w.value for w in at.warning)


@pytest.mark.parametrize("fmt, log_file", [("CSV", "events.csv"),
                                           ("XES, gzipped", "events.xes.gz"),
                                           ("CSV and OCEL 2.0", "portal.ocel.json")])
def test_generate_inspect_and_score(fmt, log_file):
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(300)
    next(r for r in at.radio if r.label == "Log format").set_value(fmt)
    at.run()
    button(at, "Generate").click().run()
    assert not at.exception, at.exception
    result = at.session_state["result"]
    assert result["manifest"]["arguments"]["citizens"] == 300
    names = zipfile.ZipFile(io.BytesIO(result["zip"])).namelist()
    assert log_file in names and "truth_instances.csv" in names and "scenarios.json" in names
    assert ("events.csv" in names) == (fmt != "XES, gzipped")
    assert ("ground_truth.ocel.json" in names) == (fmt == "CSV and OCEL 2.0")

    go(at, "Inspect")
    assert any(m.label == "Episodes" for m in at.metric)

    go(at, "Score a method")
    button(at, "Hawkes process").click().run()
    assert not at.exception, at.exception
    button(at, "Register only").click().run()
    assert not at.exception, at.exception
    next(t for t in at.toggle if t.label.startswith("Also show every method")).set_value(
        True).run()
    assert not at.exception, at.exception
    scores = at.session_state["scores"]
    assert "Hawkes, overlapping" in scores and "fixed gap, 30 days" in scores
    assert any(m.label == "Baseline to beat" for m in at.metric)
    best = next(m for m in at.metric if m.label == "Best method so far")
    assert "points on the baseline" in best.delta
    table = " ".join(h.body for h in at.get("html"))
    assert "Hawkes, overlapping + register" in table and "&#9733;" in table
    assert "#16a34a" in table and "#dc2626" in table     # good and poor scores are coloured
    assert 0 < scores["Hawkes, overlapping"]["F1"] <= 1
    assert "register only, overlapping" in scores
    plus = scores["Hawkes, overlapping + register"]
    assert plus["recall"] >= scores["Hawkes, overlapping"]["recall"]
    assert "register only, overlapping + register" not in scores
    # with so few shared instances the app says the percentage cannot be trusted
    assert any("shared instances" in w.value for w in at.warning)

    go(at, "Bundles to integrate")
    assert any(m.label == "Journeys" for m in at.metric)
    assert any(h.value == "Integration opportunities" for h in at.subheader)
    tables = " ".join(h.body for h in at.get("html"))
    assert "best trade-offs" in " ".join(m.value for m in at.markdown)
    assert 'title="' in tables and "2. Offer as one step" in tables and "1 low" in tables
    assert any(d.label == "Report (Markdown)" for d in at.get("download_button"))
    source = next(s for s in at.selectbox if s.label == "Journeys to use")
    assert "Hawkes, overlapping" in source.options
    source.set_value("Hawkes, overlapping").run()
    assert not at.exception, at.exception
    assert any(m.label == "Journeys" for m in at.metric)
    kinds = next(m for m in at.metric if m.label == "Kinds")
    assert kinds.value == "1"                      # Hawkes does not name life events


def test_the_latent_models_kinds_reach_the_bundles_view():
    at = go(start(), "Generate")
    button(at, "Generate").click().run()
    go(at, "Score a method")
    button(at, "Latent life events").click().run()
    assert not at.exception, at.exception
    found = at.session_state["found"]["latent life events, overlapping"]
    assert "kind" in found.columns and (found.kind > 0).any()

    go(at, "Bundles to integrate")
    next(s for s in at.selectbox if s.label == "Journeys to use").set_value(
        "latent life events, overlapping").run()
    assert not at.exception, at.exception
    assert int(next(m for m in at.metric if m.label == "Kinds").value) >= 5
    logs = at.session_state["result"]["journey_logs"]
    log = next(v for k, v in logs.items() if k[0].startswith("latent"))
    names = set(log["case:kind"])
    assert all(n.startswith("Kind ") or n == "No life event found" for n in names)
    assert any("passport" in n.lower() for n in names)


def test_the_same_seed_gives_the_same_log_as_the_command_line(tmp_path):
    import generate as g

    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(200)
    at.run()
    button(at, "Generate").click().run()
    from_app = zipfile.ZipFile(io.BytesIO(at.session_state["result"]["zip"])).read("events.csv")

    cat = g.Catalogue(os.path.join(ROOT, "catalogue.json.gz"),
                      os.path.join(ROOT, "translations_en.json"))
    with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["repeats"] = g.load_repeats(os.path.join(ROOT, "repeats.json"))   # as the command line
    run = g.Generator(cat, cfg, 1)
    run.run(200)
    run.write(str(tmp_path), "en", {})
    assert from_app == (tmp_path / "events.csv").read_bytes()


def test_a_scenario_naming_a_withdrawn_procedure_is_reported():
    at = start()
    at.session_state["cfg"]["scenarios"][0]["procedures"][0]["id"] = "000000"
    at.run()
    assert any("000000" in e.value for e in at.error)


def upload_answer(at: AppTest, name: str, frame) -> AppTest:
    box = next(w for w in at.file_uploader if w.label == "Journeys found by your method")
    box.set_value((name, frame.to_csv(index=False).encode(), "text/csv")).run()
    assert not at.exception, at.exception
    return at


def test_an_uploaded_answer_is_scored_again_when_it_is_replaced():
    import pandas as pd
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(100).run()
    button(at, "Generate").click().run()
    truth = pd.read_csv(zipfile.ZipFile(io.BytesIO(at.session_state["result"]["zip"])).open(
        "truth_instances.csv"), dtype=str, keep_default_na=False)
    go(at, "Score a method")
    perfect = pd.DataFrame(
        [(r.case_id, ep) for r in truth.itertuples()
         for ep in [r.episode_id, *r.shared_with.split(";")] if ep],
        columns=["case_id", "journey_id"])
    alone = pd.DataFrame({"case_id": truth.case_id, "journey_id": truth.case_id})
    mine = lambda: next(m.value for m in at.metric if m.label == "Your method")  # noqa: E731

    upload_answer(at, "answer.csv", perfect)
    assert mine() == "100.0%"
    assert any("journeys of their own" in i.value for i in at.info)
    at.session_state["result"]["journey_logs"] = {"stale": None}

    upload_answer(at, "answer.csv", alone)             # same name, another answer
    assert mine() == "0.0%"
    assert "journey_logs" not in at.session_state["result"]

    # the true episodes leave the background out: the app counts those
    # instances as journeys of their own
    upload_answer(at, "episodes.csv", perfect)
    stored = at.session_state["found"]["uploaded: episodes.csv"]
    assert set(stored.case_id) == set(truth.case_id)

    # leaving every instance out is the same answer as listing each one alone
    upload_answer(at, "partial.csv", alone.head(1))
    scores = at.session_state["scores"]
    assert pd.Series(scores["uploaded: partial.csv"]).equals(
        pd.Series(scores["uploaded: answer.csv"]))
    assert scores["uploaded: partial.csv"]["clean"] == 1.0


def test_inspect_counts_each_shared_instance_once():
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(300).run()
    button(at, "Generate").click().run()
    result = at.session_state["result"]
    distinct = int((result["inst"].shared_with != "").sum())
    # a background instance reused by two episodes is in both counts of the manifest
    result["manifest"]["instances_shared_between_episodes"] += 3
    go(at, "Inspect")
    card = next(m for m in at.metric if m.label == "Shared instances")
    assert card.value == f"{distinct:,}"


def test_an_upload_named_like_a_partition_reaches_the_bundles_view():
    import pandas as pd
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(100).run()
    button(at, "Generate").click().run()
    inst = at.session_state["result"]["inst"]
    go(at, "Score a method")
    upload_answer(at, "my_partition.csv",
                  pd.DataFrame({"case_id": inst.case_id, "journey_id": inst.citizen_id}))
    button(at, "Register only").click().run()
    go(at, "Bundles to integrate")
    options = next(w for w in at.selectbox if w.label == "Journeys to use").options
    assert "uploaded: my_partition.csv" in options
    assert "register only, overlapping" in options
    assert "register only, partition" not in options       # built-in partitions stay out


def inspect_charts(at):
    import json
    # the element's name differs between versions of Streamlit
    found = list(at.get("vega_lite_chart")) or list(at.get("arrow_vega_lite_chart"))
    return [json.loads(c.proto.spec) for c in found]


def test_inspect_draws_durations_as_boxes_and_the_timeline_by_episode():
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(300).run()
    button(at, "Generate").click().run()
    go(at, "Inspect")
    specs = [str(s) for s in inspect_charts(at)]
    assert any("'q1'" in s and "'q3'" in s and "'median'" in s for s in specs)     # the boxes
    assert any("'top'" in s for s in specs) and not any("'service'" in s and "'top'" not in s
                                                         and "shown_end" in s for s in specs)
    assert any("middle half" in c.value for c in at.caption)
    rows = next(r for r in at.radio if r.label == "Rows of the timeline")
    assert rows.value == "One per episode"
    rows.set_value("One per service").run()
    assert not at.exception, at.exception
    assert any("'service'" in s and "'top'" not in s for s in map(str, inspect_charts(at)))


def test_the_timeline_by_episode_shows_real_intervals_life_events_and_reuse():
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(300).run()
    button(at, "Generate").click().run()
    go(at, "Inspect")
    lanes = next(str(s) for s in inspect_charts(at) if "'top'" in str(s))
    assert "shown_end" not in lanes                 # no bar is widened in this view
    assert "'top'" in lanes and "'bottom'" in lanes  # colliding requests are stacked
    assert "life event" in lanes                    # each episode's life event is marked
    assert "%H:%M:%S" in lanes                      # times to the second in the tooltip
    assert any("time of the reuse is not recorded" in c.value for c in at.caption)
    rows = next(r for r in at.radio if r.label == "Rows of the timeline")
    assert "overlap" not in rows.help


def timeline_table(at):
    """The timeline as a table, with its row header as a column."""
    return next(t.value for t in at.table if "Request" in t.value.columns).reset_index()


def default_citizen_timeline(view=None):
    """Inspect on the default log, on a citizen one of whose requests another
    episode reused; returns the app and that request's truth row."""
    at = go(start(), "Generate")
    button(at, "Generate").click().run()
    inst = at.session_state["result"]["inst"]
    # the options are shown as "C12345678: 3 episodes, 20 instances"
    shown = {o.split(":")[0] for o in next(b for b in go(at, "Inspect").selectbox
                                           if b.label == "Citizen").options}
    reused = inst[(inst.episode_id != "") & (inst.shared_with != "")
                  & inst.citizen_id.isin(shown)].iloc[0]
    next(b for b in at.selectbox if b.label == "Citizen").set_value(reused.citizen_id).run()
    if view:
        next(r for r in at.radio if r.label == "Rows of the timeline").set_value(view).run()
    assert not at.exception, at.exception
    return at, reused


def test_the_timeline_is_also_a_table_that_tells_the_copies_of_a_reused_request_apart():
    at, reused = default_citizen_timeline()
    table = timeline_table(at)
    assert {"Row", "Request", "Service", "Start", "End", "In this row"} <= set(table.columns)
    others = reused.shared_with.split(";")
    copies = table[table.Request == reused.case_id]        # one line per episode it serves
    assert len(copies) == 1 + len(others) and copies.Row.nunique() == len(copies)
    assert sorted(copies["In this row"]) == ["requested here"] + ["reused here"] * len(others)
    own = copies[copies["In this row"] == "requested here"].Row.iloc[0]
    assert own.startswith(reused.episode_id)
    assert {row.split(":")[0] for row in copies.Row} == {reused.episode_id, *others}
    # every copy carries the real times, to the second
    assert set(copies.Start) == {reused.start} and set(copies.End) == {reused.end}
    # and each mark of the chart names its row
    lanes = next(str(s) for s in inspect_charts(at) if "'top'" in str(s))
    assert "'field': 'lane'" in lanes


def test_the_timeline_by_service_draws_real_intervals_too():
    at, _ = default_citizen_timeline("One per service")
    chart = next(str(s) for s in inspect_charts(at) if "'service'" in str(s) and "'top'" not in str(s))
    assert "shown_end" not in chart          # a request of four minutes is not drawn days wide
    assert "'x2': {'field': 'end'" in chart and "'tick'" in chart
    assert "%H:%M:%S" in chart
    table = timeline_table(at)
    assert len(table) == table.Request.nunique()          # one row per request in this view
    assert any("tick" in c.value for c in at.caption)


def test_looking_up_a_procedure_shows_it_as_a_diagram():
    at = go(start(), "Catalogue")
    next(t for t in at.text_input if t.label == "Search the MITOS procedures").set_value(
        "144400").run()
    assert not at.exception, at.exception
    charts = at.get("graphviz_chart")
    assert len(charts) == 1                       # the passport has counter steps only
    spec = charts[0].proto.spec
    assert spec.startswith("digraph") and "Passport" in spec
    assert any("mitos.gov.gr/bpmn/?pid=144400&type=manual" in c.value for c in at.caption)


def test_the_score_table_headings_may_wrap_and_are_given_in_full():
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(100).run()
    button(at, "Generate").click().run()
    go(at, "Score a method")
    table = next(h.body for h in at.get("html") if "Method scores" in h.body)
    assert "jg-scores" in table and ".jg-scores th{white-space:normal" in table
    for heading in ("episodes whole", "journeys clean", "shared found", "shared precision",
                    "in 2+ journeys"):
        assert f">{heading}</th>" in table, heading


def test_a_log_without_any_shared_instance_is_still_scored():
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(10).run()
    button(at, "Generate").click().run()
    assert (at.session_state["result"]["inst"].shared_with == "").all()   # nothing is shared
    go(at, "Score a method")
    button(at, "Register only").click().run()
    assert not at.exception, at.exception
    card = next(m for m in at.metric if m.label == "Most shared instances found")
    assert "nan" not in card.value.lower() and card.value == "none to find"
    assert any("Method scores" in h.body and "register only, overlapping" in h.body
               for h in at.get("html"))                   # the table is drawn all the same


def test_the_score_view_defines_shared_instances_as_the_scorer_does():
    at = go(start(), "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(10).run()
    button(at, "Generate").click().run()
    go(at, "Score a method")
    text = " ".join(m.value for m in at.markdown)
    for name in ("Shared found.", "Shared precision."):
        definition = text[text.index(name):].split("\n- ")[0]
        assert "background" in definition, name          # a reused background request counts
    button(at, "Register only").click().run()
    card = next(m for m in at.metric if m.label == "Most shared instances found")
    assert "background" in card.help


def test_repeat_likelihoods_are_shown_edited_and_kept_with_a_project():
    at = go(start(), "Scenarios")
    assert at.session_state["cfg"]["repeats"]["466053"]["repeat"] == 0.05     # the bundled file
    retirement = next(i for i, s in enumerate(at.session_state["cfg"]["scenarios"])
                      if s["id"] == "retirement")
    next(b for b in at.selectbox if b.label == "Pick a life event to read or edit").set_value(
        retirement).run()
    assert any("requests it again 5% of the time" in m.value for m in at.markdown)
    # "Save project" writes the configuration, likelihoods included; read back:
    box = next(w for w in at.sidebar.file_uploader if w.label == "Load project")
    project = {"mitos_journeygen_project": 1, "config": at.session_state["cfg"]}
    box.set_value(("mine.json", json.dumps(project).encode(), "application/json")).run()
    assert at.session_state["cfg"]["repeats"]["466053"]["repeat"] == 0.05


def test_a_project_saved_without_repeat_likelihoods_keeps_none():
    at = start()
    project = {"mitos_journeygen_project": 1,
               "config": {k: v for k, v in at.session_state["cfg"].items() if k != "repeats"}}
    box = next(w for w in at.sidebar.file_uploader if w.label == "Load project")
    box.set_value(("old.json", json.dumps(project).encode(), "application/json")).run()
    assert not at.exception, at.exception
    assert at.session_state["cfg"]["repeats"] == {}


def test_inspect_tells_a_retry_from_another_service_and_another_life_event():
    at, _ = default_citizen_timeline()
    table = timeline_table(at)
    assert {"Attempt", "Role"} <= set(table.columns)
    said = [c.value for c in at.caption if "retry" in c.value]
    assert len(said) == 1 and "Each row is one episode" in said[0] and "reused" in said[0]
    # by service, a row is the service itself: the explanation says so
    next(r for r in at.radio if r.label == "Rows of the timeline").set_value(
        "One per service").run()
    said = [c.value for c in at.caption if "retry" in c.value]
    assert len(said) == 1 and "Each row is one service" in said[0]
    assert "same episode" in said[0] and "different services in one row" not in said[0]


def test_inspect_counts_the_life_events_drawn_and_those_left_without_a_request():
    at = start()
    # retiring eight times as often, so that some citizens retire twice
    retirement = next(s for s in at.session_state["cfg"]["scenarios"] if s["id"] == "retirement")
    retirement["rate_per_year"] = {a: 8 * r for a, r in retirement["rate_per_year"].items()}
    go(at, "Generate")
    button(at, "Generate").click().run()
    go(at, "Inspect")
    counts = next(t.value for t in at.table if "drawn" in " ".join(map(str, t.value.columns)))
    assert {"drawn", "with requests", "not requested again"} <= set(counts.columns)
    row = counts.loc["Retiring from work"]
    assert row["drawn"] >= row["with requests"] and row["not requested again"] > 0


def test_a_refresh_that_mitos_does_not_answer_says_what_to_do(tmp_path, monkeypatch):
    import build_catalogue

    def offline(cache, progress=None):
        raise TimeoutError("the list of procedures timed out")

    monkeypatch.setattr(build_catalogue, "download", offline)
    monkeypatch.setenv("MITOS_CACHE", str(tmp_path))
    monkeypatch.setenv("MITOS_ALLOW_REFRESH", "1")
    at = go(start(), "Catalogue")
    button(at, "Refresh").click().run()
    assert not at.exception, at.exception
    said = " ".join(e.value for e in at.error)
    assert "not changed" in said and "Refresh again" in said


def background_shown(at, by_age=False):
    """The background table as the Population view built it."""
    n = len(at.session_state["cfg"]["background"]["services"])
    return at.session_state[f"base:bg:{n}:{by_age}:{at.session_state['version']}"]


def test_background_rates_are_shown_per_service_with_their_sources():
    at = go(start(), "Population")
    shown = background_shown(at).set_index("id")
    assert {"per year", "source"} <= set(shown.columns)
    assert shown.loc["265882", "per year"] == 1.31         # solemn declaration
    assert shown.loc["265882", "source"].startswith("GRNET")
    assert any("unrelated requests per citizen and year" in c.value for c in at.caption)
    next(t for t in at.toggle if t.label == "Rates differ by age group").set_value(True).run()
    assert not at.exception, at.exception
    assert {"18-29", "75+"} <= set(background_shown(at, by_age=True).columns)


def test_an_older_project_keeps_its_background_until_a_value_changes():
    with open(os.path.join(ROOT, "tests", "data", "scenarios_1_1_0.json"),
              encoding="utf-8") as f:
        old = json.load(f)
    at = start()
    box = next(w for w in at.sidebar.file_uploader if w.label == "Load project")
    box.set_value(("old.json", json.dumps({"mitos_journeygen_project": 1, "config": old})
                   .encode(), "application/json")).run()
    go(at, "Population")
    assert at.session_state["cfg"]["background"] == old["background"]    # the same log
    assert any("releases up to 1.1.0" in i.value for i in at.info)
    shown = background_shown(at).set_index("id")
    assert shown.loc["265882", "per year"] == pytest.approx(1.5 * 10 / 60)


def test_a_project_with_its_own_background_rates_saves_loads_and_reproduces(tmp_path):
    import generate as g

    at = start()
    cfg = at.session_state["cfg"]
    groups = list(cfg["population"]["age_groups"])
    # as an edit of the Population table does: a new rate, a source, a rate by age
    rows = [{"id": pid, "per year": e["per_year"], "source": e["source"]}
            for pid, e in cfg["background"]["services"].items()]
    rows[0].update({"per year": 3.0, "source": "GRNET, 2025", "75+": 0.5})
    edited = g.background_from_table(rows, cfg["background"], groups, by_age=True)
    assert edited["services"]["265882"]["by_age"] == {"75+": 0.5}
    # what "Save project" writes, loaded back
    project = {"mitos_journeygen_project": 1, "config": dict(cfg, background=edited),
               "settings": dict(at.session_state["settings"])}
    saved = json.dumps(project, ensure_ascii=False, indent=1)
    box = next(w for w in at.sidebar.file_uploader if w.label == "Load project")
    box.set_value(("mine.json", saved.encode(), "application/json")).run()
    assert not at.exception, at.exception
    assert at.session_state["cfg"]["background"] == edited
    assert at.session_state["cfg"]["repeats"] == cfg["repeats"]
    go(at, "Population")                                  # showing it changes nothing
    assert at.session_state["cfg"]["background"] == edited
    # the app's log is the command line's for the scenarios file it puts in the zip
    go(at, "Generate")
    next(n for n in at.number_input if n.label == "Citizens").set_value(200)
    at.run()
    button(at, "Generate").click().run()
    archive = zipfile.ZipFile(io.BytesIO(at.session_state["result"]["zip"]))
    (tmp_path / "scenarios.json").write_bytes(archive.read("scenarios.json"))
    with open(tmp_path / "scenarios.json", encoding="utf-8") as f:
        written = json.load(f)
    assert written["background"] == edited
    cat = g.Catalogue(os.path.join(ROOT, "catalogue.json.gz"),
                      os.path.join(ROOT, "translations_en.json"))
    written["repeats"], _ = g.repeats_for(written, str(tmp_path / "scenarios.json"), None, False)
    run = g.Generator(cat, written, 1)
    run.run(200)
    run.write(str(tmp_path), "en", {})
    assert archive.read("events.csv") == (tmp_path / "events.csv").read_bytes()
    assert sum(1 for i in run.instances if i["pid"] == "265882" and i["origin"] == "background"
               and i["citizen"]["age"] == "75+") < sum(
        1 for i in run.instances if i["pid"] == "265882" and i["origin"] == "background"
        and i["citizen"]["age"] == "45-59")


def test_a_new_general_rate_reaches_the_age_groups_after_further_edits():
    """The table is read back on every rerun: a general rate changed once, then
    another cell edited, must still reach the age groups that follow it."""
    from unittest.mock import patch

    import streamlit as st

    at = go(start(), "Population")
    next(t for t in at.toggle if t.label == "Rates differ by age group").set_value(True).run()
    original = json.loads(json.dumps(at.session_state["cfg"]["background"]))
    real = st.data_editor
    edits = {"265882": 1.2}

    def edited(data, **kw):
        result = real(data, **kw)
        if "per year" in data and "18-29" in data:       # the background table, by age
            result = result.copy()
            for pid, rate in edits.items():
                result.loc[result.id == pid, "per year"] = rate
        return result

    with patch.object(st, "data_editor", edited):
        at.run()
        edits["439993"] = 0.3                             # then another service's rate
        at.run()
        at.run()
    assert not at.exception, at.exception
    bg = at.session_state["cfg"]["background"]
    assert bg["services"]["265882"]["per_year"] == 1.2
    assert "by_age" not in bg["services"]["265882"]                # every group follows it
    assert bg["services"]["439993"]["per_year"] == 0.3
    import generate as g
    assert {g.background_rates(bg, a)[1]["265882"] for a in ("18-29", "75+")} == {1.2}

    with patch.object(st, "data_editor", edited):
        edits.clear()  # restore every edited cell to its original value
        at.run()
    assert not at.exception, at.exception
    assert at.session_state["cfg"]["background"] == original


def test_a_project_with_a_malformed_background_is_refused_without_breaking_the_app():
    at = start()
    with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    before = json.loads(json.dumps(at.session_state["cfg"]))
    cfg["background"]["services"]["265882"]["by_age"] = ["18-29"]
    box = next(w for w in at.sidebar.file_uploader if w.label == "Load project")
    box.set_value(("bad.json", json.dumps(cfg).encode(), "application/json")).run()
    assert not at.exception, at.exception
    assert any("by_age" in e.value for e in at.error)
    assert at.session_state["cfg"] == before                       # the project in use stays
    go(at, "Population")


def test_every_row_of_the_timeline_by_episode_is_named():
    """Vega-Lite merges the y axes of a layered chart: the lane axis must be the
    same on every layer, or the merge drops the names of some lanes."""
    at, _ = default_citizen_timeline()
    specs = [json.loads(c.proto.spec) for c in at.get("vega_lite_chart")]
    timeline = next(s for s in specs if "layer" in s
                    and any("y2" in layer.get("encoding", {}) for layer in s["layer"]))
    axes = [layer["encoding"]["y"].get("axis") for layer in timeline["layer"]
            if "y" in layer.get("encoding", {})]
    assert len(axes) >= 3 and all(a == axes[0] for a in axes), axes
    assert axes[0]["labelOverlap"] is False
    names = json.loads(axes[0]["labelExpr"].split("[datum.value]")[0])
    assert axes[0]["values"] == list(range(len(names)))
