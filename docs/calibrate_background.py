"""Fit the background rates of the services GRNET counts, from its counts.

    python docs/calibrate_background.py [--seeds 12] [--citizens 2000]

GRNET publishes how many solemn declarations and authorisations gov.gr
issued in 2022. That is the digital channel and documents issued, so the fit
matches *completed digital requests* per adult and year, in the log, to the
published count per adult:

    per_year = (target - S) / q

where S is the completed digital requests that the scenarios already make,
per person-year, and q is the probability that a background request is
digital and completed. Both come from the generator itself, run with the
bundled configuration over several seeds; neither depends on the background
rate being fitted. Rerun this when the scenarios, the channel choice or the
failure model change, and copy the rates printed into scenarios.json.

The counter channel is not observed; the fitted rate covers both channels as
the generator splits them, so its counter part is inferred, not measured.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import generate as g  # noqa: E402

# Ministry of Digital Governance, Four-year programme of the National Policy on
# Administrative Procedures 2020-2024, January 2023, section 3.1 (data of
# EDYTE SA, i.e. GRNET), PDF page 91: documents issued through gov.gr in 2022.
ISSUED_2022 = {"265882": 5_526_545,      # solemn declaration
               "621658": 1_515_062}      # authorisation
# 2021 census: 10,482,487 residents, of whom 1,735,064 children aged 0-17
# (ELSTAT and UNICEF, Data on children as derived from the 2021 census).
ADULTS = 10_482_487 - 1_735_064


def measure(cfg: dict, seeds: range, citizens: int) -> dict:
    """Per service of ISSUED_2022: S, q and the requests they rest on."""
    cat = g.Catalogue(os.path.join(HERE, "catalogue.json.gz"),
                      os.path.join(HERE, "translations_en.json"))
    tally = {pid: {"scenario_done": 0, "background": 0, "background_done": 0}
             for pid in ISSUED_2022}
    person_years = 0.0
    for seed in seeds:
        gen = g.Generator(cat, copy.deepcopy(cfg), seed)
        gen.run(citizens)
        person_years += citizens * cfg["window"]["years"]
        for i in gen.instances:
            t = tally.get(i["pid"])
            if t is None:
                continue
            done = i["channel"] == "digital" and i["outcome"] == "completed"
            if i["origin"] == "background":
                t["background"] += 1
                t["background_done"] += done
            else:
                t["scenario_done"] += done
    out = {}
    for pid, t in tally.items():
        target = ISSUED_2022[pid] / ADULTS
        s = t["scenario_done"] / person_years
        q = t["background_done"] / max(t["background"], 1)
        out[pid] = {"target": target, "S": s, "q": q, "per_year": (target - s) / q,
                    "background_requests": t["background"], "person_years": person_years,
                    # what the log gives with the rates of cfg, to compare with target
                    "log": (t["scenario_done"] + t["background_done"]) / person_years,
                    "configured": cfg["background"]["services"].get(pid, {}).get("per_year")}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seeds", type=int, default=12, help="runs to average (default 12)")
    ap.add_argument("--citizens", type=int, default=2000, help="citizens a run (default 2000)")
    ap.add_argument("--first-seed", type=int, default=1,
                    help="the first seed; use others to check a fit on fresh runs (default 1)")
    args = ap.parse_args()
    with open(os.path.join(HERE, "scenarios.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["repeats"] = g.load_repeats(os.path.join(HERE, "repeats.json"))
    seeds = range(args.first_seed, args.first_seed + args.seeds)
    for pid, r in measure(cfg, seeds, args.citizens).items():
        print(f"{pid}: target {r['target']:.3f} completed digital per adult-year; scenarios "
              f"{r['S']:.4f}; P(digital and completed | background) {r['q']:.3f} "
              f"({r['background_requests']:,} background requests, "
              f"{r['person_years']:,.0f} person-years) -> per_year {r['per_year']:.3f}. "
              f"With the configured {r['configured']}, the log gives {r['log']:.3f}.")


if __name__ == "__main__":
    main()
