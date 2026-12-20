"""Export a JourneyGen CSV dataset as OCEL 2.0 JSON, without third-party packages."""
import argparse
import csv
import datetime as dt
import json
import os
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

PORTAL = "portal.ocel.json"
TRUTH = "ground_truth.ocel.json"
STATIC = "1970-01-01T00:00:00Z"  # OCEL convention for an initial object attribute


def rows(path: Path) -> Iterator[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def stamp(value: str) -> str:
    moment = dt.datetime.fromisoformat(value)
    if moment.tzinfo is not None:
        moment = moment.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return moment.isoformat() + "Z"


def link(target: str, qualifier: str) -> dict:
    return {"objectId": target, "qualifier": qualifier}


def obj(oid: str, kind: str, attributes: dict, relationships: Iterable[dict] = ()) -> dict:
    return {"id": oid, "type": kind, "relationships": list(relationships),
            "attributes": [{"name": k, "value": v, "time": STATIC} for k, v in attributes.items()]}


def declaration(name: str, attributes: Iterable[str]) -> dict:
    return {"name": name, "attributes": [
        {"name": key, "type": "time" if key in ("start_timestamp", "trigger_time") else "string"}
        for key in attributes]}


def add_request(row: dict, objects: dict, owner: str) -> None:
    case, citizen, service = row["case_id"], row["citizen_id"], row["service_id"]
    if citizen not in objects:
        objects[citizen] = obj(citizen, "Citizen", {"age_group": row["citizen_age_group"],
                                                   "region": row["citizen_region"]})
    owner_id = "org:" + owner
    if owner and owner_id not in objects:
        objects[owner_id] = obj(owner_id, "Organisation", {"name": owner})
    relations = [link(citizen, "applicant")]
    if owner:
        relations.append(link(owner_id, "procedure_owner"))
    attrs = {"service_id": service, "service": row["service"], "channel": row["channel"]}
    if "service_el" in row:
        attrs["service_el"] = row["service_el"]
    objects[case] = obj(case, "ServiceRequest", attrs, relations)


def add_ground_truth(folder: Path, objects: dict, request_citizens: dict, counts: Counter) -> None:
    """Only this function has access to the two truth tables."""
    episodes = {}
    for row in rows(folder / "truth_episodes.csv"):
        eid, citizen = row["episode_id"], row["citizen_id"]
        if eid in objects or objects.get(citizen, {}).get("type") != "Citizen":
            raise ValueError(f"Inconsistent episode or citizen: {eid}, {citizen}")
        episodes[eid] = citizen
        objects[eid] = obj(eid, "Episode", {"scenario": row["scenario"],
                                           "trigger_time": stamp(row["life_event"])},
                           [link(citizen, "citizen")])
    seen = set()
    for row in rows(folder / "truth_instances.csv"):
        case, citizen = row["case_id"], row["citizen_id"]
        if (case in seen or request_citizens.get(case) != citizen
                or counts[case] != int(row["events"])):
            raise ValueError(f"Inconsistent truth for request {case}")
        seen.add(case)
        relations = objects[case]["relationships"]
        memberships = [(eid, "reused_in") for eid in row["shared_with"].split(";") if eid]
        if row["episode_id"]:
            memberships.insert(0, (row["episode_id"], "originating_episode"))
        for eid, qualifier in memberships:
            if episodes.get(eid) != citizen:
                raise ValueError(f"Invalid episode {eid} for {case}")
            relations.append(link(eid, qualifier))
        target = row["supports_case"]
        if target:
            if request_citizens.get(target) != citizen:
                raise ValueError(f"Invalid evidence target {target} for {case}")
            relations.append(link(target, "supports_case"))
    if seen != request_citizens.keys():
        raise ValueError("The truth table is missing requests present in events.csv")


def write_ocel(directory: str | Path, *, ground_truth: bool = False,
               progress: Callable[[int], None] | None = None) -> Path:
    """Write one view atomically. Keep object metadata in memory and stream step events."""
    folder = Path(directory)
    target = folder / (TRUTH if ground_truth else PORTAL)
    owners = {r["service_id"]: r["organisation"].strip() for r in rows(folder / "services.csv")}
    objects: dict[str, dict] = {}
    request_citizens: dict[str, str] = {}
    event_attributes: dict[str, dict] = {}
    counts: Counter = Counter()
    with tempfile.TemporaryDirectory(dir=folder) as staging:
        tmp = Path(staging) / target.name
        with tmp.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write('{"events":[')
            for index, row in enumerate(rows(folder / "events.csv")):
                if progress and index % 10000 == 0:
                    progress(index)
                case, citizen, service = row["case_id"], row["citizen_id"], row["service_id"]
                if case not in request_citizens:
                    add_request(row, objects, owners[service])
                    request_citizens[case] = citizen
                counts[case] += 1
                activity = row["activity"]
                attrs = {"start_timestamp": stamp(row["start_timestamp"]),
                         "role": row["role"], "method": row["method"]}
                if "activity_el" in row:
                    attrs["activity_el"] = row["activity_el"]
                attrs = {k: v for k, v in attrs.items() if v.strip()}
                event_attributes.setdefault(activity, {}).update(dict.fromkeys(attrs))
                event = {"id": f"{case}:{counts[case]}", "type": activity,
                         "time": stamp(row["time:timestamp"]),
                         "attributes": [{"name": k, "value": v} for k, v in attrs.items()],
                         "relationships": [link(case, "request"), link(citizen, "applicant")]}
                if index:
                    stream.write(",")
                stream.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")))
            if ground_truth:
                add_ground_truth(folder, objects, request_citizens, counts)
            stream.write('],"eventTypes":')
            json.dump([declaration(name, keys) for name, keys in event_attributes.items()],
                      stream, ensure_ascii=False)
            stream.write(',"objects":[')
            types = {}
            for index, item in enumerate(objects.values()):
                kind = item["type"]
                if kind not in types:
                    types[kind] = declaration(kind, (a["name"] for a in item["attributes"]))
                if index:
                    stream.write(",")
                stream.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")))
            stream.write('],"objectTypes":')
            json.dump(list(types.values()), stream, ensure_ascii=False)
            stream.write("}\n")
        os.replace(tmp, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", help="directory containing events.csv and services.csv")
    parser.add_argument("--ground-truth", action="store_true",
                        help="write the evaluation view instead, using both truth CSVs")
    args = parser.parse_args()
    print(write_ocel(args.folder, ground_truth=args.ground_truth))
