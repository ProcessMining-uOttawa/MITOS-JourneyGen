# Object-centric event logs

Generate a dataset with `python generate.py --format csv-ocel --out run`. In
Streamlit select **CSV and OCEL 2.0** in **Generate** and download the dataset
ZIP. For discovery, extract **portal.ocel.json**. Give the evaluator
**ground_truth.ocel.json**. The ZIP also contains the truth CSVs and manifest.

To convert a previously generated dataset, run:

```sh
python ocel_export.py run
python ocel_export.py run --ground-truth
```

For the bundled default dataset (`out/`, 121,367 events), the two commands
take about ten seconds and write about 52 MB each: 14,839 ServiceRequest,
1,902 Citizen and 12 Organisation objects, and in the evaluation file 885
Episode objects as well. PM4Py 2.7 reads either file in about three seconds.

The first command reads only `events.csv` and `services.csv`. The second
also needs matching `truth_instances.csv` and `truth_episodes.csv`. Both
write UTF-8 OCEL 2.0 JSON next to the input CSVs. XES-only runs require
regeneration with the same seed, configuration and catalogue to produce CSV.

| Source | Representation |
|---|---|
| Step execution | One event with the step title as its type, completion as its timestamp, and start, role and method as attributes. Both files use the same event ID (case ID and step ordinal). Timestamps are UTC, to the second: a time with an offset is converted, and one without is taken as UTC, as in the XES log. |
| Service request | One ServiceRequest object per case, including each retry. Service ID, service label and channel are attributes. Events link directly to their request and applicant. |
| Citizen | One Citizen object per citizen appearing in the event log, with region and age group. A request also links to its applicant. |
| Procedure owner | A ServiceRequest links to its Organisation with qualifier `procedure_owner`. The key uses the nonblank owner label from services.csv, consistent across label languages. The catalogue supplies names rather than authority identifiers, so equal labels are grouped and aliases remain distinct. Step performers are unknown. |
| Ground-truth episode | One Episode per recorded episode, including its scenario, trigger time and citizen. Requests point to their `originating_episode` and to each episode they are `reused_in`. A background request may have reuse links and no originating episode. |
| Ground-truth evidence | `supports_case` points from the freshly requested evidence attempt to the consumer attempt recorded in truth_instances.csv. It records a support link even when the attempt failed. Later consuming requests and reuse times are unavailable. |

Static object attributes use the OCEL epoch convention. An episode’s trigger
is a data value. Reuse is an object relationship: the original step events
appear once, even if several episodes use a result. The simulation records
requests and outcomes; it does not identify individual documents through
their full lifecycles. The portal file represents simulated administrative
observations. The evaluation file adds the generator’s known memberships.

With PM4Py installed in an analysis environment:

```python
import pm4py

portal = pm4py.read_ocel2_json("run/portal.ocel.json")
requests = pm4py.ocel_flattening(portal, "ServiceRequest")
citizens = pm4py.ocel_flattening(portal, "Citizen")
truth = pm4py.read_ocel2_json("run/ground_truth.ocel.json")
reuse = truth.o2o[truth.o2o["ocel:qualifier"] == "reused_in"]
```

The request perspective gives one trace per application attempt. The
citizen perspective connects steps across that citizen’s requests. Either
perspective contains each recorded step once. Use the evaluation relationships
to score episode membership or inspect cross-episode reuse. Joining or
flattening by a single case notion cannot express all these memberships.
