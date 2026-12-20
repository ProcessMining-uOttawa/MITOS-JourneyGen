"""The dataset in ``out/`` is what the command line gives for seed 1, on every
platform, with the catalogue it was made with.

A monthly refresh replaces ``catalogue.json.gz``; the catalogue a dataset was
made with is then taken from its ``catalogue-<date>`` tag, so these tests keep
running. In CI (the variable CI set) a missing tag is a failure, not a skip:
fetch the tags."""
import gzip
import hashlib
import json
import os
import shutil
import subprocess  # nosec B404 - runs git on the repository's own tags

import pytest

import generate as g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def digest(data: bytes) -> str:
    """Compared instead of the bytes themselves: where the variable CI is set,
    pytest does not shorten a failed comparison, and a diff of two logs of
    several megabytes takes longer than the job may run."""
    return hashlib.sha256(data).hexdigest()


def catalogue_of(date: str, tmp_path) -> g.Catalogue:
    """The catalogue retrieved on ``date``: the current one, else its tag."""
    translations = os.path.join(ROOT, "translations_en.json")
    current = g.Catalogue(os.path.join(ROOT, "catalogue.json.gz"), translations)
    if current.meta["retrieved"] == date:
        return current
    git = shutil.which("git")
    kept = subprocess.run(  # nosec B603 - a fixed command on a tag name of digits
        [git or "git", "show", f"catalogue-{date}:catalogue.json.gz"], cwd=ROOT,
        capture_output=True, check=False) if git else None
    if kept is None or kept.returncode:
        why = (f"the catalogue of {date} is not here: fetch the tag catalogue-{date} "
               "(git fetch --tags)")
        if os.environ.get("CI"):
            pytest.fail(why)
        pytest.skip(why)
    path = tmp_path / f"catalogue-{date}.json.gz"
    path.write_bytes(kept.stdout)
    return g.Catalogue(str(path), translations)


# out/ was made before repeat likelihoods were judged by time (pull request 22);
# it is regenerated once issue 23 has settled the background rates. Strict: the
# test reports it as soon as out/ is reproduced, and this mark must then go.
@pytest.mark.xfail(strict=True, reason="out/ awaits regeneration (issue 23)")
def test_out_is_reproduced_by_seed_1(tmp_path):
    with open(os.path.join(ROOT, "out", "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    cat = catalogue_of(manifest["catalogue"]["retrieved"], tmp_path)
    with open(os.path.join(ROOT, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    args = manifest["arguments"]
    cfg["repeats"] = (g.load_repeats(os.path.join(ROOT, args["repeats"]))
                      if args.get("repeats", "none") != "none" else {})
    run = g.Generator(cat, cfg, args["seed"], args["rate_scale"])
    run.run(args["citizens"])
    zipped = "events.xes.gz" in manifest["log_files"]
    run.write(str(tmp_path), args["lang"], args, args["format"], zipped)
    for name in ("events.csv", "truth_instances.csv", "truth_episodes.csv", "services.csv"):
        with open(os.path.join(ROOT, "out", name), "rb") as f:
            kept = f.read()
        assert digest((tmp_path / name).read_bytes()) == digest(kept), name
    # The XES is compared as XML: the same text can be deflated to different
    # bytes by different builds of zlib.
    if zipped:
        with gzip.open(os.path.join(ROOT, "out", "events.xes.gz"), "rb") as f:
            kept = f.read()
        with gzip.open(tmp_path / "events.xes.gz", "rb") as f:
            assert digest(f.read()) == digest(kept), "events.xes.gz"


def test_the_bundled_xes_holds_the_events_of_the_bundled_csv():
    import csv
    import xml.etree.ElementTree as ET
    with open(os.path.join(ROOT, "out", "events.csv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with gzip.open(os.path.join(ROOT, "out", "events.xes.gz"), "rb") as f:
        log = ET.parse(f).getroot()   # nosec B314 - the repository's own file
    traces = log.findall("{*}trace")
    assert len(traces) == len({r["case_id"] for r in rows})
    assert sum(len(t.findall("{*}event")) for t in traces) == len(rows)
    first = traces[0].find("{*}event")
    keys = {a.get("key") for a in first}
    assert {"concept:name", "time:timestamp", "start_timestamp"} <= keys


# The default log of release 1.1.0, made before repeat likelihoods existed.
LOG_1_1_0 = {
    "events.csv": "f7676b785eb401d908f1cc27a0d528e9fc401a0bbc3b57897a15c686ca207340",
    "truth_instances.csv": "f30f155a7673a0b98419af0d782d53d82eabb1526fae8f9c37b75b2a3cfcda25",
    "truth_episodes.csv": "57a4ae11f9ecaf2dbeffae7dcc68f097e5da274f6bc5d4e6106db3f414787e11"}


def test_a_configuration_without_repeat_likelihoods_gives_the_log_it_gave_before(tmp_path):
    cat = catalogue_of("2026-11-16", tmp_path)
    # the scenarios file of release 1.1.0: a total background rate shared by weights,
    # and no repeat likelihoods
    with open(os.path.join(ROOT, "tests", "data", "scenarios_1_1_0.json"),
              encoding="utf-8") as f:
        cfg = json.load(f)
    assert "repeats" not in cfg and "rate_per_year" in cfg["background"]
    run = g.Generator(cat, cfg, 1, 1.0)
    run.run(2000)
    run.write(str(tmp_path), "en", {"seed": 1})
    for name, expected in LOG_1_1_0.items():
        assert digest((tmp_path / name).read_bytes()) == expected, name
