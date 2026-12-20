"""Object identities and evidence edges have hand-set expectations independent of the writer."""
import csv
import json

import pytest

from ocel_export import PORTAL, TRUTH, write_ocel


def table(folder, name, header, data):
    with (folder / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(header.split())
        writer.writerows(data)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def portal_inputs(tmp_path):
    table(tmp_path, "services.csv", "service_id organisation", [("photo", 'Office "A"'), ("use", "")])
    events = []
    for case, service, activity, start, end in [
            ("S1", "photo", "Apply", "00", "01"), ("S2", "photo", "Apply", "00", "01"),
            ("S1", "photo", "Issue", "01", "03"), ("S2", "photo", "Issue", "01", "03"),
            ("S3", "use", "Apply", "03", "05")]:
        events.append((case, "C1", service, service, "ψηφιακή", "18-29", "Attica",
                       activity, "2025-01-01 00:00:" + start, "2025-01-01 00:00:" + end,
                       "clerk", "digital", "Φωτογραφία", "Αίτηση"))
    table(tmp_path, "events.csv", "case_id citizen_id service_id service channel citizen_age_group "
          "citizen_region activity start_timestamp time:timestamp role method service_el activity_el", events)
    return tmp_path


def test_discovery_and_evaluation_share_events_but_only_evaluation_recovers_membership(portal_inputs):
    folder = portal_inputs
    path = write_ocel(folder)  # neither truth CSV exists
    original = path.read_bytes()
    public = read(path)
    public_objects = {o["id"]: o for o in public["objects"]}
    assert set(public_objects) == {"C1", "S1", "S2", "S3", 'org:Office "A"'}
    assert set(t["name"] for t in public["objectTypes"]) == {"Citizen", "ServiceRequest", "Organisation"}
    assert [e["id"] for e in public["events"]] == ["S1:1", "S2:1", "S1:2", "S2:2", "S3:1"]
    for event in public["events"]:
        case = event["id"].split(":")[0]
        assert [(r["qualifier"], r["objectId"]) for r in event["relationships"]] == [
            ("request", case), ("applicant", "C1")]
    assert public["events"][2]["time"] == "2025-01-01T00:00:03Z"
    assert {a["name"]: a["value"] for a in public["events"][2]["attributes"]} == {
        "start_timestamp": "2025-01-01T00:00:01Z", "role": "clerk", "method": "digital",
        "activity_el": "Αίτηση"}
    assert [r["qualifier"] for r in public_objects["S1"]["relationships"]] == ["applicant", "procedure_owner"]
    assert [r["qualifier"] for r in public_objects["S3"]["relationships"]] == ["applicant"]
    table(folder, "truth_episodes.csv", "episode_id citizen_id scenario life_event",
          [(ep, "C1", "passport", "2025-01-01 00:00:00") for ep in ("E1", "E2", "E3")])
    table(folder, "truth_instances.csv", "case_id citizen_id events episode_id shared_with supports_case",
          [("S1", "C1", 2, "E1", "E2;E3", "S3"), ("S2", "C1", 2, "", "E3", ""),
           ("S3", "C1", 1, "E1", "", "")])
    truth = read(write_ocel(folder, ground_truth=True))
    assert truth["events"] == public["events"] and truth["eventTypes"] == public["eventTypes"]
    edges = {o["id"]: {(r["qualifier"], r["objectId"]) for r in o["relationships"]}
             for o in truth["objects"]}
    assert edges["S1"] == {("applicant", "C1"), ("procedure_owner", 'org:Office "A"'),
                            ("originating_episode", "E1"), ("reused_in", "E2"),
                            ("reused_in", "E3"), ("supports_case", "S3")}
    assert edges["S2"] == {("applicant", "C1"), ("procedure_owner", 'org:Office "A"'), ("reused_in", "E3")}
    assert edges["E2"] == {("citizen", "C1")}
    assert write_ocel(folder).read_bytes() == original

    # Mismatched truth from a different run must leave the last successful export intact.
    previous = (folder / TRUTH).read_bytes()
    (folder / "truth_instances.csv").write_text(
        "case_id,citizen_id,events,episode_id,shared_with,supports_case\nS1,C1,2,E99,,\n")
    with pytest.raises(ValueError, match="E99"):
        write_ocel(folder, ground_truth=True)
    assert (folder / TRUTH).read_bytes() == previous


def test_empty_generator_run_can_be_exported(tmp_path, monkeypatch):
    import sys
    import generate
    monkeypatch.setattr(sys, "argv", ["generate.py", "--citizens", "0", "--out", str(tmp_path),
                                      "--format", "csv-ocel"])
    generate.main()
    manifest = read(tmp_path / "manifest.json")
    assert manifest["log_files"] == ["events.csv", PORTAL]
    assert manifest["ground_truth_ocel"] == TRUTH
    for name in (PORTAL, TRUTH):
        assert read(tmp_path / name) == {"events": [], "eventTypes": [], "objects": [], "objectTypes": []}


# -- a generated dataset, checked against what OCEL 2.0 requires -----------------
@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    """A small dataset written by the command line with both OCEL files."""
    import sys
    import generate
    out = tmp_path_factory.mktemp("ocel")
    mp = pytest.MonkeyPatch()
    try:
        mp.setattr(sys, "argv", ["generate.py", "--citizens", "150", "--seed", "3", "--out", str(out),
                                 "--format", "csv-ocel", "--lang", "both"])
        generate.main()
    finally:
        mp.undo()
    return out


def structure(log):
    """The rules of the OCEL 2.0 JSON format that this writer must keep, checked
    without third-party packages: every event and object of a declared type,
    with only declared attributes; unique identifiers; every relationship to an
    existing object; timestamps in ISO 8601 with a time zone."""
    import datetime as dt
    import re
    form = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)$")

    def iso(value):
        """ISO 8601 with a time zone, and a moment that exists."""
        return bool(form.match(value)) and bool(dt.datetime.fromisoformat(value))

    def related(r):
        return r["objectId"] in objects and isinstance(r["qualifier"], str) and r["qualifier"]
    assert set(log) == {"events", "eventTypes", "objects", "objectTypes"}
    etypes = {t["name"]: {a["name"]: a["type"] for a in t["attributes"]} for t in log["eventTypes"]}
    otypes = {t["name"]: {a["name"]: a["type"] for a in t["attributes"]} for t in log["objectTypes"]}
    assert len(etypes) == len(log["eventTypes"]) and len(otypes) == len(log["objectTypes"])
    allowed = {"string", "time", "integer", "float", "boolean"}
    assert all(t in allowed for d in (*etypes.values(), *otypes.values()) for t in d.values())
    objects = {o["id"]: o for o in log["objects"]}
    assert len(objects) == len(log["objects"])
    for o in log["objects"]:
        assert o["type"] in otypes
        for a in o["attributes"]:
            assert a["name"] in otypes[o["type"]] and iso(a["time"]) and "value" in a
        assert all(related(r) for r in o["relationships"])
    ids = set()
    for e in log["events"]:
        assert e["id"] not in ids and e["type"] in etypes and iso(e["time"])
        ids.add(e["id"])
        for a in e["attributes"]:
            assert a["name"] in etypes[e["type"]] and str(a["value"]).strip()
            if etypes[e["type"]][a["name"]] == "time":
                assert iso(a["value"])
        assert all(related(r) for r in e["relationships"])
    return objects


def test_both_generated_logs_are_valid_ocel_and_match_the_csv(generated):
    events = list(csv.DictReader((generated / "events.csv").open(encoding="utf-8", newline="")))
    truth = list(csv.DictReader((generated / "truth_instances.csv").open(encoding="utf-8", newline="")))
    portal, full = read(generated / PORTAL), read(generated / TRUTH)
    po, fo = structure(portal), structure(full)
    assert len(portal["events"]) == len(events) and full["events"] == portal["events"]
    kinds = {k: sum(1 for o in po.values() if o["type"] == k) for k in ("ServiceRequest", "Citizen")}
    assert kinds == {"ServiceRequest": len({r["case_id"] for r in events}),
                     "Citizen": len({r["citizen_id"] for r in events})}
    # the portal says nothing of episodes; the evaluation file says all of it
    assert not any(o["type"] == "Episode" for o in po.values())
    qualifiers = [r["qualifier"] for o in fo.values() for r in o["relationships"]]
    assert qualifiers.count("originating_episode") == sum(1 for r in truth if r["episode_id"])
    assert qualifiers.count("reused_in") == sum(len([e for e in r["shared_with"].split(";") if e])
                                                for r in truth)
    assert qualifiers.count("supports_case") == sum(1 for r in truth if r["supports_case"])
    manifest = read(generated / "manifest.json")
    assert PORTAL in manifest["log_files"] and manifest["ground_truth_ocel"] == TRUTH


def test_the_generated_logs_load_in_pm4py_from_both_perspectives(generated):
    pm4py = pytest.importorskip("pm4py")
    events = list(csv.DictReader((generated / "events.csv").open(encoding="utf-8", newline="")))
    for name in (PORTAL, TRUTH):
        log = pm4py.read_ocel2_json(str(generated / name))
        assert len(log.events) == len(events) and len(log.relations) == 2 * len(events)
        for kind, field in (("ServiceRequest", "case_id"), ("Citizen", "citizen_id")):
            flat = pm4py.ocel_flattening(log, kind)
            assert flat["case:concept:name"].nunique() == len({r[field] for r in events})


@pytest.mark.parametrize(("source", "expected"), [
    ("2024-01-01 00:30:00+02:00", "2023-12-31T22:30:00Z"),
    ("2024-01-01 00:30:00-04:00", "2024-01-01T04:30:00Z"),
    ("2024-01-01T00:30:00Z", "2024-01-01T00:30:00Z"),
    ("2024-01-01 00:30:00", "2024-01-01T00:30:00Z"),
])
def test_ocel_timestamp_keeps_the_instant(source, expected):
    from ocel_export import stamp
    assert stamp(source) == expected


def test_the_size_estimate_follows_the_label_language():
    import generate
    en, el, both = (generate.log_megabytes(121_367, "ocel", lang) for lang in ("en", "el", "both"))
    # measured on the default dataset: 105.1, 123.6 and 135.7 MB for the two files
    assert en == pytest.approx(105.1, rel=0.01) and el == pytest.approx(123.6, rel=0.01)
    assert both == pytest.approx(135.7, rel=0.01)
    assert generate.log_megabytes(121_367, "csv", "both") > generate.log_megabytes(121_367, "csv")


@pytest.mark.parametrize("break_it", [
    lambda log: log["objects"][0]["attributes"][0].pop("value"),            # no value
    lambda log: log["events"][0]["relationships"][0].update(qualifier=1),   # not text
    lambda log: log["events"][0].update(time="2024-02-31T25:00:00Z"),       # no such time
], ids=["attribute-without-value", "qualifier-not-text", "impossible-time"])
def test_the_structural_check_refuses_what_the_ocel_schema_refuses(generated, break_it):
    log = read(generated / PORTAL)
    structure(log)                       # the generated log passes
    break_it(log)
    with pytest.raises((AssertionError, KeyError, ValueError, TypeError)):
        structure(log)
