"""The command lines, end to end on a small dataset, and the catalogue build
from a made-up MITOS cache."""
import gzip
import json
import os
import sys

import pandas as pd
import pytest

import build_catalogue
import bundles
import catalogue_changes
import generate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "prototype"))

import discover  # noqa: E402
import score  # noqa: E402


def run(monkeypatch, main, *argv):
    monkeypatch.setattr(sys, "argv", ["prog", *map(str, argv)])
    main()


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    """A small log written by the command line, in CSV and gzipped XES."""
    out = tmp_path_factory.mktemp("small")
    mp = pytest.MonkeyPatch()
    try:
        run(mp, generate.main, "--citizens", 400, "--seed", 5, "--out", out,
            "--format", "both", "--gzip", "--lang", "both")
    finally:
        mp.undo()
    return out


def test_generate_writes_the_log_the_truth_and_a_manifest(dataset):
    names = set(os.listdir(dataset))
    assert {"events.csv", "events.xes.gz", "truth_instances.csv", "truth_episodes.csv",
            "services.csv", "manifest.json"} <= names
    m = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    assert m["arguments"]["citizens"] == 400 and m["events"] > 0
    events = pd.read_csv(dataset / "events.csv", dtype=str)
    assert {"service_el", "activity_el"} <= set(events.columns)   # --lang both


def test_generate_describe_lists_scenarios_and_remarks(monkeypatch, capsys):
    run(monkeypatch, generate.main, "--describe")
    text = capsys.readouterr().out
    assert "death_of_relative" in text and "needs" in text and "remarks" in text


@pytest.mark.parametrize("mode", [[], ["--describe"]])
def test_generate_and_describe_refuse_repeat_likelihoods_they_cannot_read(tmp_path, monkeypatch,
                                                                          mode):
    bad = tmp_path / "repeats.json"
    bad.write_text('{"services": {"466053": 0.5}}', encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        run(monkeypatch, generate.main, "--repeats", bad, "--citizens", 10,
            "--out", tmp_path / "o", *mode)
    assert '"466053": {"repeat": 0.05}' in str(stop.value)


def test_generate_refuses_a_scenario_it_cannot_run(tmp_path, monkeypatch):
    with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["scenarios"][0]["procedures"][0]["id"] = "999999999"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(SystemExit, match="Cannot generate"):
        run(monkeypatch, generate.main, "--scenarios", bad, "--out", tmp_path / "o")


def test_generate_says_when_values_look_unrealistic(tmp_path, monkeypatch, capsys):
    run(monkeypatch, generate.main, "--citizens", 60, "--out", tmp_path, "--rate-scale", 20)
    assert "look unrealistic" in capsys.readouterr().out


def test_bundles_writes_the_answer_files(dataset, monkeypatch, capsys):
    run(monkeypatch, bundles.main, dataset)
    for name in ("journey_log.xes.gz", "journey_log.csv", "integration_report.md",
                 "integration_opportunities.csv", "integration_candidates.csv",
                 "journey_variants.csv", "repeated_requests.csv"):
        assert (dataset / name).stat().st_size > 0, name
    assert "integration opportunities" in capsys.readouterr().out


def test_prototype_discovery_and_scoring(dataset, monkeypatch, capsys):
    run(monkeypatch, discover.main, dataset)
    assert (dataset / "journeys.csv").exists() and (dataset / "pairs.csv").exists()
    # bundles on a method's journeys rather than the truth
    run(monkeypatch, bundles.main, dataset, "--journeys", dataset / "journeys.csv",
        "--no-register")
    capsys.readouterr()
    run(monkeypatch, score.main, dataset)
    text = capsys.readouterr().out
    assert "fixed gap 30 d" in text and "episodes kept whole" in text


# ------------------------------------------------------------ the catalogue
def fake_cache(folder, with_english=True):
    """Two procedures; 2 requires 1 as evidence; 1 is published in English too."""
    def doc(pid, lang):
        el = lang == "el"
        # MITOS gives the English title in both documents of a translated procedure
        return {"id": pid, "title": {"el": f"Διαδικασία {pid}",
                                     **({"en": f"Procedure {pid}"} if pid == "1" else {})},
                "metadata": {
                    "process": {"org_owner": 7, "life_events": ["Θάνατος" if el else "Death"],
                                "provided_to": ["Πολίτες" if el else "Citizens"],
                                "validity_duration": "P1Y"},
                    "process_steps": [
                        {"step_num_id": 1, "step_title": "Αίτηση" if el else "Application",
                         "step_official": "Υπάλληλος" if el else "Employee",
                         "step_implementation": "Χειροκίνητη" if el else "Manual",
                         "step_duration_min": "PT1M", "step_duration_max": "PT5M",
                         "step_exit": False, "step_child": False},
                        {"step_num_id": 2, "step_title": "Έκδοση" if el else "Issue",
                         "step_exit": True, "step_child": False}],
                    "process_steps_digital": [
                        {"step_digital_num_id": 1,
                         "step_digital_title": "Ψηφιακή αίτηση" if el else "Online form",
                         "step_digital_exit": True, "step_digital_child": False}],
                    "process_evidences": [] if pid == "1" else [
                        {"evidence_alternative": False,
                         "evidence_related_process": [{"id": "1"}, {"id": pid}]}]}}

    for sub in ("proc", "proc_en"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    for pid in ("1", "2"):
        (folder / "proc" / f"{pid}.json").write_text(json.dumps(doc(pid, "el")), "utf-8")
    if with_english:
        (folder / "proc_en" / "1.json").write_text(json.dumps(doc("1", "en")), "utf-8")
    (folder / "orgs.json").write_text(json.dumps(
        [{"id": 7, "title": {"el": "ΥΠΟΥΡΓΕΙΟ", "en": "MINISTRY"}}]), "utf-8")


def test_build_catalogue_offline_from_a_cache(tmp_path, monkeypatch, capsys):
    fake_cache(tmp_path / "raw")
    out = tmp_path / "catalogue.json.gz"
    run(monkeypatch, build_catalogue.main, "--cache", tmp_path / "raw", "--offline",
        "--out", out)
    with gzip.open(out, "rt", encoding="utf-8") as f:
        cat = json.load(f)
    p1, p2 = cat["procedures"]["1"], cat["procedures"]["2"]
    assert p2["requires"] == [{"id": "1", "alternative": False}]   # not itself
    assert p1["org"] == "ΥΠΟΥΡΓΕΙΟ" and p1["title_en"] == "Procedure 1"
    assert len(p1["steps"]) == 2 and len(p1["digital_steps"]) == 1
    assert cat["official_en"]["Αίτηση"] == "Application"           # learnt from the English
    assert "2 procedures, 1 with evidence links" in capsys.readouterr().out


def test_build_catalogue_stops_when_documents_are_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(build_catalogue, "download", lambda cache, progress=None: [("proc", "1")])
    with pytest.raises(SystemExit, match="could not be fetched"):
        run(monkeypatch, build_catalogue.main, "--cache", tmp_path, "--out", tmp_path / "c.gz")


def test_build_catalogue_downloads_then_builds(tmp_path, monkeypatch, capsys):
    def download(cache, progress=None):
        progress(0, 0, 0)
        fake_cache(tmp_path / "raw")
        progress(30, 30, 0)
        return []
    monkeypatch.setattr(build_catalogue, "download", download)
    run(monkeypatch, build_catalogue.main, "--cache", tmp_path / "raw",
        "--out", tmp_path / "c.json.gz")
    text = capsys.readouterr().out
    assert "Reading the lists" in text and "30 of 30 documents" in text


def built(tmp_path, name, **changes):
    fake_cache(tmp_path / name)
    for pid, title in changes.items():
        path = tmp_path / name / "proc" / f"{pid}.json"
        if title is None:
            path.unlink()
            continue
        d = json.loads(path.read_text("utf-8"))
        d["title"]["el"] = title
        path.write_text(json.dumps(d), "utf-8")
    cat = build_catalogue.build(str(tmp_path / name))
    cat["retrieved"] = name
    out = tmp_path / f"{name}.json.gz"
    with gzip.open(out, "wt", encoding="utf-8") as f:
        json.dump(cat, f)
    return out


def test_catalogue_changes_command_line(tmp_path, monkeypatch, capsys):
    old = built(tmp_path, "2026-11-01")
    new = built(tmp_path, "2026-12-01", **{"2": "Νέος τίτλος"})
    github = tmp_path / "github_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(github))
    run(monkeypatch, catalogue_changes.main, old, new,
        "--json", tmp_path / "changes.json", "--log", tmp_path / "CHANGES.md")
    assert "1 changed" in capsys.readouterr().out
    assert "changed=true" in github.read_text("utf-8")
    assert "2026-12-01" in (tmp_path / "CHANGES.md").read_text("utf-8")


def test_catalogue_changes_refuses_a_download_that_lost_procedures(tmp_path, monkeypatch):
    old = built(tmp_path, "2026-11-01")
    new = built(tmp_path, "2026-12-01", **{"2": None})
    with pytest.raises(SystemExit, match="missing from the new catalogue"):
        run(monkeypatch, catalogue_changes.main, old, new,
            "--json", tmp_path / "c.json", "--log", tmp_path / "c.md")
    run(monkeypatch, catalogue_changes.main, old, new, "--force",
        "--json", tmp_path / "c.json", "--log", tmp_path / "c.md")
    assert "withdrawn" in (tmp_path / "c.md").read_text("utf-8")


def test_the_other_prototype_methods_write_journeys(dataset, monkeypatch, capsys):
    import hawkes
    import latent
    import register
    run(monkeypatch, hawkes.main, dataset)
    run(monkeypatch, latent.main, dataset, "--kinds", 6, "--restarts", 1)
    run(monkeypatch, register.main, dataset)
    for name in ("journeys_hawkes.csv", "journeys_register.csv"):
        found = pd.read_csv(dataset / name, dtype={"case_id": str})
        assert {"case_id", "journey_id"} <= set(found.columns) and len(found), name
    assert any(n.startswith("journeys_latent") for n in os.listdir(dataset))
    capsys.readouterr()
    run(monkeypatch, score.main, dataset)
    text = capsys.readouterr().out
    assert "hawkes" in text and "register" in text and "latent" in text


def procedure(**changes):
    p = {"title": "Τίτλος", "title_en": "Title", "org": "ΟΡΓ", "org_en": "ORG",
         "validity": "P1Y", "requires": [{"id": "5", "alternative": False}],
         "steps": [{"n": 1, "parent": None, "exit": False, "min": "PT1M", "max": "PT5M",
                    "title": "Α", "role": "R", "how": "H"},
                   {"n": 2, "parent": None, "exit": True, "min": None, "max": None,
                    "title": "Β", "role": "R", "how": "H"}],
         "digital_steps": []}
    p.update(changes)
    return p


@pytest.mark.parametrize("change, expected", [
    ({"title_en": "Other"}, "title"),
    ({"steps": procedure()["steps"][:1]}, "steps: 2 to 1"),
    ({"steps": [procedure()["steps"][0], {**procedure()["steps"][1], "parent": 1}]},
     "steps: branching"),
    ({"steps": [{**procedure()["steps"][0], "max": "PT9M"}, procedure()["steps"][1]]},
     "steps: durations"),
    ({"steps": [{**procedure()["steps"][0], "role": "Other"}, procedure()["steps"][1]]},
     "steps: names or roles"),
    ({"requires": [{"id": "5", "alternative": False}, {"id": "6", "alternative": False}]},
     "evidence: +6"),
    ({"requires": []}, "evidence: -5"),
    ({"requires": [{"id": "5", "alternative": True}]}, "evidence: alternative flag"),
    ({"validity": None}, "validity: P1Y to none"),
    ({"org_en": "OTHER"}, "owner"),
])
def test_each_kind_of_change_in_a_procedure_is_named(change, expected):
    assert catalogue_changes.differences(procedure(), procedure()) == []
    assert catalogue_changes.differences(procedure(), procedure(**change)) == [expected]


SCRIPTS = ["generate.py", "bundles.py", "build_catalogue.py", "catalogue_changes.py",
           "prototype/discover.py", "prototype/hawkes.py", "prototype/latent.py",
           "prototype/register.py", "prototype/score.py"]


@pytest.mark.parametrize("script", SCRIPTS)
def test_every_command_line_explains_every_option(script):
    import subprocess
    run = subprocess.run([sys.executable, os.path.join(ROOT, script), "--help"],
                         capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stderr[-500:]
    lines = run.stdout.splitlines()
    # an option line with nothing after it, and no indented line below, has no help
    for n, line in enumerate(lines):
        if line.startswith("  -") and not line.startswith("  -h, --help"):
            text = line.strip().split("  ", 1)
            has_text = len(text) > 1 and text[1].strip()
            continued = n + 1 < len(lines) and lines[n + 1].startswith(" " * 6)
            assert has_text or continued or "--version" in line, (script, line)


def tiny_log(folder, citizens, services, times):
    """An events.csv with one event per instance."""
    times = pd.to_datetime(times)
    pd.DataFrame({"case_id": [chr(97 + i) for i in range(len(times))],
                  "citizen_id": citizens, "service_id": services,
                  "service": [f"service {s}" for s in services], "start_timestamp": times,
                  "time:timestamp": times + pd.Timedelta(hours=1)}).to_csv(
                      folder / "events.csv", index=False)


@pytest.mark.parametrize("method,stem,tables", [
    ("discover", "", ["pairs.csv", "links.csv"]), ("hawkes", "_hawkes", ["hawkes_pairs.csv"]),
    ("latent", "_latent", ["latent_kinds.csv"]), ("register", "_register", [])])
def test_a_log_with_nothing_to_learn_gives_single_journeys(tmp_path, monkeypatch, method,
                                                           stem, tables):
    # three citizens, one request each: no two instances can belong together
    import importlib
    tiny_log(tmp_path, ["u", "v", "w"], ["455"] * 3,
             ["2024-01-01", "2024-01-02", "2024-01-03"])
    run(monkeypatch, importlib.import_module(method).main, tmp_path)
    for suffix in ("", "_partition"):
        found = pd.read_csv(tmp_path / f"journeys{stem}{suffix}.csv", dtype={"case_id": str})
        assert sorted(found.case_id) == ["a", "b", "c"], (method, suffix)
        assert found.journey_id.nunique() == 3, (method, suffix)
    for name in tables:      # the model tables keep their header and have no row
        assert pd.read_csv(tmp_path / name).empty and open(tmp_path / name).readline().strip()


def test_the_register_reads_a_validity_in_hours_as_the_generator_does(tmp_path, monkeypatch):
    import register
    assert register.validity_days("PT12H") == 0.5
    assert register.validity_days("P1M") == 30 and register.validity_days(None) is None
    for iso in ("P1Y", "P6M", "P2W", "P10D", "PT36H", "P1DT12H", "PT0S", None, ""):
        s = generate.seconds(iso)
        assert register.validity_days(iso) == (None if s is None else s / 86400)
    # A is valid for 12 hours: B started 11 hours after it ended may use it, C
    # started 13 hours after may not.
    with gzip.open(tmp_path / "catalogue.gz", "wt", encoding="utf-8") as f:
        json.dump({"procedures": {"100": {"requires": [], "validity": "PT12H"},
                                  "200": {"requires": [{"id": "100"}], "validity": None}}}, f)
    tiny_log(tmp_path, ["x"] * 3, [100, 200, 200],
             ["2024-01-01 00:00", "2024-01-01 12:00", "2024-01-01 14:00"])
    run(monkeypatch, register.main, tmp_path, "--catalogue", tmp_path / "catalogue.gz")
    group = pd.read_csv(tmp_path / "journeys_register_partition.csv",
                        dtype={"case_id": str}).set_index("case_id").journey_id
    assert group["a"] == group["b"] != group["c"]


def test_the_same_seed_gives_the_same_gzipped_bytes_whenever_it_is_run(tmp_path, monkeypatch):
    import time

    def log(name, now):
        monkeypatch.setattr(time, "time", lambda: now)     # the clock gzip would stamp
        run(monkeypatch, generate.main, "--citizens", 10, "--seed", 1, "--format", "xes",
            "--gzip", "--out", tmp_path / name)
        return (tmp_path / name / "events.xes.gz").read_bytes()
    first, second = log("one", 1_700_000_000), log("two", 1_800_000_000)
    assert first == second
    assert gzip.decompress(first).startswith(b"<?xml")


@pytest.mark.parametrize("ids,rows,expected", [
    (["a", "b"], [("a", "J"), ("a", "J")], 0.0),       # a membership given twice
    (["a"], [("z", "K")], 100.0)])                     # the episode's only instance left out
def test_the_score_by_scenario_follows_the_same_rules_as_the_overall_score(
        tmp_path, monkeypatch, capsys, ids, rows, expected):
    import re
    pd.DataFrame({"case_id": ids + ["z"], "citizen_id": "x", "start": "2024-01-01",
                  "end": "2024-01-02", "episode_id": ["E"] * len(ids) + [""], "shared_with": "",
                  "scenario": ["only_scenario"] * len(ids) + [""]}).to_csv(
                      tmp_path / "truth_instances.csv", index=False)
    pd.DataFrame(rows, columns=["case_id", "journey_id"]).to_csv(
        tmp_path / "journeys_hawkes.csv", index=False)
    run(monkeypatch, score.main, tmp_path)
    text = capsys.readouterr().out
    overall = re.search(r"^hawkes, overlapping\s+(.+)$", text, re.M)[1].split()
    by_scenario = re.search(r"^only_scenario\s+([\d.]+)", text, re.M)[1]
    assert float(overall[3]) == expected and float(by_scenario) == expected


def test_the_register_command_counts_an_instance_left_out_as_a_journey(tmp_path, monkeypatch):
    # B requires A. Listing A alone leaves B a journey of its own, as listing
    # both apart does: the register adds A to B's journey in both answers.
    import register
    with gzip.open(tmp_path / "catalogue.gz", "wt", encoding="utf-8") as f:
        json.dump({"procedures": {"100": {"requires": [], "validity": "P1Y"},
                                  "200": {"requires": [{"id": "100"}], "validity": None}}}, f)
    tiny_log(tmp_path, ["x", "x"], [100, 200], ["2024-01-01", "2024-01-02"])
    for name, cases in (("explicit", ["a", "b"]), ("partial", ["a"])):
        pd.DataFrame({"case_id": cases, "journey_id": cases}).to_csv(
            tmp_path / f"journeys_{name}.csv", index=False)
    run(monkeypatch, register.main, tmp_path, "--catalogue", tmp_path / "catalogue.gz")
    truth = pd.DataFrame({"case_id": ["a", "b"], "episode": "E"})
    for name in ("explicit", "partial"):
        answer = pd.read_csv(tmp_path / f"journeys_{name}+register.csv", dtype={"case_id": str})
        assert score.score(truth, answer, set())["recall"] == 1.0, name


@pytest.fixture(scope="module")
def quiet_log(tmp_path_factory):
    """A log in which nothing happened: no background use and no life event."""
    out = tmp_path_factory.mktemp("quiet")
    with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["background"]["services"] = {}          # no background use
    for s in cfg["scenarios"]:
        s["rate_per_year"] = dict.fromkeys(cfg["population"]["age_groups"], 0)
    (out / "scenarios.json").write_text(json.dumps(cfg), encoding="utf-8")
    mp = pytest.MonkeyPatch()
    try:
        run(mp, generate.main, "--scenarios", out / "scenarios.json", "--citizens", 10,
            "--out", out)
    finally:
        mp.undo()
    assert json.loads((out / "manifest.json").read_text(encoding="utf-8"))["events"] == 0
    return out


@pytest.mark.parametrize("method,stem", [("discover", ""), ("hawkes", "_hawkes"),
                                        ("latent", "_latent"), ("register", "_register")])
def test_a_log_without_any_event_gives_no_journey(quiet_log, monkeypatch, method, stem):
    import importlib
    run(monkeypatch, importlib.import_module(method).main, quiet_log)
    for suffix in ("", "_partition"):
        found = pd.read_csv(quiet_log / f"journeys{stem}{suffix}.csv")
        assert found.empty and {"case_id", "journey_id"} <= set(found.columns), (method, suffix)


@pytest.mark.parametrize("method", ["discover", "hawkes", "latent"])
def test_a_method_given_no_instance_returns_no_journey(method):
    import importlib
    inst = pd.DataFrame({"case_id": pd.Series(dtype=str), "citizen_id": pd.Series(dtype=str),
                         "service_id": pd.Series(dtype=str), "service": pd.Series(dtype=str),
                         "start": pd.Series(dtype="datetime64[ns]"),
                         "end": pd.Series(dtype="datetime64[ns]")})
    module = importlib.import_module(method)
    out = module.discover(inst) if method == "discover" else module.fit(inst)
    journeys, partition = (out[2], out[3]) if method == "discover" else (out[1], out[2])
    for found in (journeys, partition):
        assert found.empty and {"case_id", "journey_id"} <= set(found.columns)


def test_the_background_calibration_runs_and_explains_itself():
    sys.path.insert(0, os.path.join(ROOT, "docs"))
    import calibrate_background as cb
    with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    out = cb.measure(cfg, range(1, 2), 300)
    assert set(out) == set(cb.ISSUED_2022)
    for r in out.values():
        assert 0 < r["q"] <= 1 and r["per_year"] > 0 and r["log"] > 0
    assert "completed digital" in cb.__doc__ or "completed" in cb.__doc__
