<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo_dark.svg">
    <img src="assets/logo_light.svg" alt="MITOS-JourneyGen" width="420">
  </picture>
</p>

<p align="center">
  <a href="https://mitos-journeygen.streamlit.app"><b>Open the app</b></a> ·
  <a href="docs/presentation/MITOS-JourneyGen-introduction.pdf"><b>Introduction slides</b></a> ·
  <a href="docs/methods.md"><b>Method guide</b></a> ·
  <a href="https://processmining-uottawa.github.io/MITOS-JourneyGen/"><b>API documentation</b></a> ·
  <a href="docs/testing.md"><b>Tests</b></a> ·
  <a href="CHANGELOG.md"><b>Changelog</b></a>
</p>

# MITOS-JourneyGen: synthetic logs of citizens using public services

A generator of event logs in which citizens use several Greek public services,
some of them together because of a life event (a death in the family, a birth,
a job loss) and some of them for unrelated reasons. It exists to test methods
that look for services commonly used together, so that those services can be
integrated or bundled.

**The data is synthetic.** No citizen, case or timestamp is real. What is real
is the structure: every service follows the published step tree of a procedure
in [MITOS](https://mitos.gov.gr), the Greek National Register of Administrative
Procedures, and the evidence one procedure needs from another comes from MITOS
too.

![The Start page of the app: four steps to a first result](docs/images/app_start.png)

## Introduction in slides

New here? The slides walk through the base example (2,000 citizens, seed 1)
from the question to a recommendation: the MITOS catalogue, a life event,
generating and inspecting the log, finding journeys and scoring the methods,
the ranked integration opportunities, and the journey log opened in
[PM4Py-UCM](https://github.com/ProcessMining-uOttawa/pm4py-ucm), split into one
model per kind of journey. Every slide has speaker notes.

- [Read the slides (PDF, 23 pages)](docs/presentation/MITOS-JourneyGen-introduction.pdf)
- [Download them for PowerPoint (PPTX)](docs/presentation/MITOS-JourneyGen-introduction.pptx)

The hosted app is at <https://mitos-journeygen.streamlit.app>. When it has
not been used for a while it sleeps, and waking it takes about a minute.

## Quick start

Python 3.11 or later (the app needs Streamlit 1.68, which needs it). The generator uses the standard library only; the methods
in `prototype/` need `pip install -r prototype/requirements.txt`.

```bash
python generate.py --citizens 2000 --seed 1 --out out/
```

```bash
python generate.py --describe
```

The first command writes the dataset. The second prints each scenario with the
evidence MITOS attaches to its procedures, and generates nothing.

`--format xes` writes the log as XES instead of CSV, and `--format both` writes
the two; add `--gzip` for `events.xes.gz`. A trace is one service instance, and
every event carries its completion in `time:timestamp` and its start in
`start_timestamp`, the convention PM4Py reads as an interval log. The ground
truth is CSV either way. A run of more than a few seconds reports its progress.

Use `--format csv-ocel` or select **CSV and OCEL 2.0** in Generate to include
two OCEL 2.0 JSON files alongside the CSV dataset. Give a discovery method
`portal.ocel.json` alone. Keep `ground_truth.ocel.json` for evaluation.
See [OCEL export and analysis](docs/ocel.md) for the object model, evidence
semantics and conversion of existing CSV datasets.

## Command lines

Everything the app does is also a command; each one explains its options
with `--help`. They read and write plain files, so they can be chained:

```bash
python generate.py --citizens 2000 --seed 1 --out out/
```

```bash
python prototype/hawkes.py out/
```

```bash
python prototype/score.py out/
```

```bash
python bundles.py out/ --journeys out/journeys_hawkes.csv
```

| Command | What it does | Main options |
|---|---|---|
| `generate.py` | Writes a log, its ground truth and a manifest | `--citizens` (2000), `--seed` (1), `--out` (`out/`), `--format csv\|xes\|both\|csv-ocel`, `--gzip`, `--lang en\|el\|both`, `--repeats` (`repeats.json` with the bundled scenarios), `--no-repeats`, `--rate-scale` (a stress test), `--scenarios`, `--catalogue`, `--translations`, `--describe` (print the scenarios, generate nothing), `--version` |
| `ocel_export.py FOLDER` | Writes `portal.ocel.json` (OCEL 2.0) from a dataset's `events.csv` and `services.csv` | `--ground-truth` (writes `ground_truth.ocel.json` instead, from the truth files too) |
| `bundles.py FOLDER` | From journeys to an answer: the journey-level log for PM4Py-UCM and the ranked integration opportunities | `--journeys` (a method's journeys; the true episodes otherwise), `--min-size` (2), `--no-register` |
| `prototype/discover.py FOLDER` | Journeys by a delay mixture per pair of services | `--link-at` (0.5) |
| `prototype/hawkes.py FOLDER` | Journeys by a Hawkes process | `--verbose` |
| `prototype/latent.py FOLDER` | Journeys and their kinds by a latent life-event model | `--kinds` (12), `--restarts` (3), `--verbose` |
| `prototype/register.py FOLDER` | Journeys from MITOS's evidence links alone | `--catalogue`, `--validity-days` (90) |
| `prototype/score.py FOLDER` | Scores every `journeys*.csv` in the folder against the truth, beside fixed-gap baselines | |
| `build_catalogue.py` | Downloads MITOS and rebuilds `catalogue.json.gz` (about a quarter of an hour) | `--cache` (required), `--offline` (rebuild from the cache), `--out` |
| `catalogue_changes.py OLD NEW` | What changed between two catalogues, and which scenarios it touches | `--scenarios`, `--json`, `--log`, `--force` (accept more than 5% withdrawn) |
| `streamlit run app.py` | The web app (port 8612 with `run_local.cmd` or `run_local.sh`) | |

The prototypes need numpy, pandas and scipy (`pip install -r
prototype/requirements.txt`); `generate.py` needs only the standard library. What each
method does is in [docs/methods.md](docs/methods.md), and every function is
in the [API documentation](https://processmining-uottawa.github.io/MITOS-JourneyGen/).

## In the browser

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

Streamlit's default port, 8501, is often taken by another app. `run_local.cmd`
(Windows) and `run_local.sh` start this one on port 8612 instead.

The app does what the command line does, with nothing of its own added. It
opens on a **Start here** page that introduces every entry of the menu: four
steps to a first result with the bundled scenarios, the three views that shape
them, and the words the tool uses.

- **Scenarios.** Each life event is first told as a story in sentences: who it
  happens to, how often, which procedures it starts, how likely and when.
  *Edit this scenario* opens four numbered steps: how often, which procedures
  (added by searching the whole catalogue), the evidence the register
  attaches, and a look at a procedure's steps. Every value is marked as coming
  from MITOS or as your assumption.
- **Population.** Age groups, regions, behaviour and background use.
- **Generate.** Citizens, seed, rate multiplier, CSV or XES, language. An
  estimate of the size and time comes first, from a short trial run. While it
  runs the app shows citizens done, time elapsed and time left, running counts
  and the stage it is in, and the run can be stopped. The result is one zip.
- **Inspect.** Counts, episodes per scenario, how long episodes last (a box
  plot per life event), and one citizen's instances on a time axis: a row per
  true episode, with a reused instance drawn in both rows, or a row per
  service.
- **Bundles to integrate.** Which services are used together and in what order,
  from the true episodes or from a method's journeys. It opens with the ten
  best trade-offs and then every recommendation, by numbered kind, each with
  its evidence, numbered effort and whether MITOS confirms it. Cells show
  their whole content when pointed at, and *Read in full* under a row opens
  it by keyboard or touch. The full list can be sorted and filtered by kind, and the thresholds can be adjusted. Kinds of
  recommendation, effort and life events each keep one colour throughout,
  always beside their number or name. Keyboard users reach the page content
  with *Skip to main content*, and move between views with the arrow keys.
  Below it, the candidate pairs, common sequences, repeated requests, and a
  journey-level log to open in PM4Py-UCM.
- **Score a method.** Upload a `journeys.csv` (`case_id`, `journey_id`) to score
  it against the ground truth and the fixed-gap baselines, or run a bundled
  method: the three that read only the log, and the register alone. Three
  cards give the baseline to beat, the best method so far and how far ahead it
  is; the table colours every score from red to green, stars the best of each
  column and can be sorted. A switch
  shows every method, an uploaded one included, with the register's links
  added. The view says how many shared instances the log has and warns when
  they are too few to judge *shared found*.
- **Catalogue.** The date of the MITOS snapshot, what the last refresh changed,
  and a refresh on demand. *Look up a procedure* shows any procedure as a
  process model: its steps as a diagram in BPMN notation (a task per step, a
  gateway where there is a choice, failure branches in red), then as a table.
  The Scenarios view shows the same for the procedures of a life event. The
  diagram is the flow the generator follows; a link opens the diagram MITOS
  draws itself, with the documents each step needs.

![The certificate of family status as a process model, in the Catalogue view](docs/images/app_procedure_diagram.png)

| | |
|---|---|
| ![A life event told as a story](docs/images/app_scenario.png) | ![Generating 20,000 citizens, with progress and a Stop button](docs/images/app_generate.png) |
| **Scenarios.** *Death of a close relative*, read as a story. | **Generate.** A large run, with its estimate and progress. |
| ![One citizen's service requests on a time axis](docs/images/app_timeline.png) | ![Four methods scored against the ground truth](docs/images/app_scores.png) |
| **Inspect.** One citizen, four overlapping episodes. | **Score a method.** Every method against the truth. |

**Remarks on unrealistic values.** Where a value is set, and again before a
run, the app points at values that are allowed but probably not meant: a life
event frequent enough to happen twice to the same citizen, a procedure that
waits for one listed after it and so never starts, an episode of a single
instance, no reuse of certificates, no background use, a population too small
to learn a bundle from. On the command line, `--describe` prints the same
remarks, and a run says how many warnings there are. The bundled scenarios
draw none.

**Light and dark.** The app has both themes. Open the menu at the top right,
choose *Settings*, then the theme; *Use system setting* follows the computer.
Colours were checked in both: each kind of recommendation, level of effort and
life event keeps one colour throughout, and a score is coloured from red to
green by how good it is, always beside its number or its name.

**Logo.** `assets/` holds the mark shown in the side menu and the browser tab:
a path that climbs from one service to the next and ends in a ring, where the
services come together. `python assets/make_logo.py` rewrites the files.

*Save project* writes the scenarios, population and generation settings to one
file; *Load project* restores them. The app allows up to 20,000 citizens on
your own machine and 5,000 when hosted, where the whole log is held in memory
on a shared machine; set `MITOS_MAX_CITIZENS` to change that, or use the
command line.

With the defaults (2,000 citizens, seed 1) the log has 121,367 events in 14,839
service instances of 55 services, used by 1,902 citizens (the others used no
service in the window). 4,373 instances belong to 885 life-event episodes and
10,466 are background, solemn declarations above all. 22 instances serve more
than one purpose: 7 belong to one episode and were reused by another, and 15
are background uses that an episode later reused.

`--rate-scale 4` multiplies every life-event rate. It is a stress test: the
episodes of one citizen overlap far more often, and about 1 instance in 175 is
shared.

## Words used here

| Word | Meaning, and the process mining term |
|---|---|
| Procedure, or service | One administrative procedure published in MITOS. It is the *process*. |
| Step | One thing done in a procedure, as MITOS lists it. It is the *activity*; a performed step is an *event*, with a start and a completion. |
| Step tree | How MITOS orders the steps of a procedure: a main line, and under some steps the alternatives that follow them. It is MITOS's own structure, not a process tree in the process mining sense. |
| Service instance | One citizen using one procedure once. It is the *case* of `events.csv`. The citizen is an attribute of the case. |
| Life event | Something that happens to a citizen and makes them start several procedures. |
| Scenario | The recipe for one kind of life event: its procedures, their chances, order and delays. Scenarios describe a population; they are not one citizen's history. |
| Repeat likelihood | How likely a citizen who already obtained a service requests it again in a later life event, set per service in `repeats.json`. |
| Episode | One life event of one citizen, with the service instances it caused. |
| Background | Service instances generated independently of any life event: unrelated one-off uses of popular services. An episode can reuse one; the ground truth then assigns it to that episode as well. |
| Evidence | A procedure that another requires, according to MITOS. |
| Journey | What a method believes is an episode. In `journey_log`, a journey is the case and a service is the activity. |
| Ground truth | Which episode each instance belongs to, as the generator made it. See [Reading the ground truth](#reading-the-ground-truth). |
| Object (OCEL 2.0) | In the object-centric logs, a citizen, a service request or an organisation, and in the ground-truth file an episode. An event can belong to several objects: a step belongs to its request and to its citizen at once, so no single case notion has to be chosen. |

## What is written

| File | Content |
|---|---|
| `events.csv` | The log. One row per step of a service instance. |
| `truth_instances.csv` | Ground truth per instance: which episode it belongs to, or background. |
| `truth_episodes.csv` | Ground truth per episode: scenario, life-event time, span, services in order. |
| `services.csv` | The services that occur, with their MITOS ids, Greek titles and links. |
| `portal.ocel.json` | With `--format csv-ocel`: the log as OCEL 2.0, object-centric. Each step is an event linked to its service request and its citizen; organisations own the requests. See [docs/ocel.md](docs/ocel.md). |
| `ground_truth.ocel.json` | With `--format csv-ocel`: the same events and objects, plus the episodes and which requests each episode started, reused, or used as evidence. For scoring only. |
| `manifest.json` | Arguments, seed, counts and the date of the MITOS snapshot. `life_events` gives, by scenario, the life events drawn, those that left a request, and the requests left out because the citizen had obtained the service before. |

The default dataset is included in `out/`, so it can be used without running
anything. Its log is there twice: `events.csv`, and `events.xes.gz` with the
same events for tools that read XES (made with `--format both --gzip`). The
OCEL 2.0 files are not bundled (about 50 MB each for the default dataset):
`python ocel_export.py out` and `python ocel_export.py out --ground-truth`
write them from the bundled CSV files in about ten seconds.

`events.csv` carries no hint of the bundles. Keep the `truth_*` files away from
the method under test and use them only to score it.

### Columns of `events.csv`

| Column | Meaning |
|---|---|
| `case_id` | One service instance (one citizen using one service once). |
| `citizen_id` | The citizen. The key that links instances across services. |
| `service_id`, `service` | MITOS procedure id and title. |
| `activity` | The step, as named in MITOS. |
| `start_timestamp`, `time:timestamp` | Start and completion of the step. |
| `role`, `method` | Who performs the step and how (manual action, software, signature ...). |
| `channel` | `digital` or `counter`. |
| `organisation` | The body that owns the procedure. |
| `citizen_region`, `citizen_age_group` | Citizen attributes. |

`--lang el` writes Greek labels; `--lang both` adds `service_el` and
`activity_el` to the English ones.

### Reading the ground truth

The truth is true **by construction**: it records what the generator did,
given the scenarios and the population it was told to simulate. It is exact
for the log it comes with, which is what makes a method checkable, and it says
nothing about what real citizens do.

In `truth_instances.csv`, `origin` is `scenario` or `background`. A scenario
instance has an `episode_id`, and a `role`: `goal` for a procedure the scenario
lists, `evidence` for one requested because another procedure requires it (then
`supports_case` names the instance it was requested for, whether or not the
evidence was obtained). `outcome` is `completed`, `unsuccessful` (the instance
took a failure branch, or was refused because evidence it requires was never
obtained) or `abandoned` (it stops part-way). `attempt` counts retries.

An instance can belong to more than one episode. `shared_with` lists the other
episodes that reused its result; a background instance with a `shared_with`
belongs to that episode too. So the true grouping is not a partition.

## How the log is made

1. **Citizens.** Each has an age group, a region and a propensity to use the
   digital channel.
2. **Life events.** For each scenario the citizen draws a number of life events
   over the window, at a rate that depends on the age group.
3. **Bundles.** A life event starts the scenario's procedures, each with its own
   probability and delay. A procedure listed `after` another waits for it to
   succeed, and is dropped if it never does.
4. **Evidence.** Before a procedure starts, the citizen obtains the procedures
   that MITOS names as its required evidence. A citizen who already holds a
   valid result (for the validity MITOS gives, else 60 days) sometimes reuses
   it and sometimes requests it again, which is the duplication a better
   integration would remove. The result reused may come from the same episode,
   from another episode or from an unrelated use; that instance then belongs
   to both. Solemn declarations, authorisations and fees are never reused.
   The procedure is requested once every request for its evidence has ended.
   When one of them failed for good (unsuccessful or abandoned, and not
   retried with success), the citizen applies all the same: that request is
   refused, is `unsuccessful`, and is not tried again. A refused request takes
   the failure branches MITOS publishes for the procedure. Where there is
   none, it goes some of the way, never as far as its last step, and ends on
   the activity *Application refused: required evidence missing (synthetic
   step)*: the only activity in a log that MITOS does not publish.
5. **Instances.** An instance walks the procedure's step tree. Where the tree
   branches, a branch whose name signals failure (rejection, incomplete
   documents, failed authentication) is taken rarely. Step durations are drawn
   between the minimum and maximum that MITOS gives. Counter steps happen in
   office hours. An unsuccessful or abandoned instance is usually retried.
6. **Background.** Each citizen also uses popular services on their own, at
   random times, each service at its own yearly rate. These are often the
   same services that scenarios pull in as evidence (solemn declaration, tax
   clearance, family-status certificate), so they co-occur with everything by
   chance.

Two properties are deliberate, because they are what makes the problem hard:

- **No single time window fits.** A passport episode spans about 9 days at the
  median, a death in the family about 90, and a job loss can reach two years
  because the long-term benefit starts after the regular one ends.
- **Episodes overlap** with each other and with background use, for the same
  citizen.

## Scenarios

`scenarios.json` defines eight: death of a close relative, birth of a child,
getting married, retiring, losing a job, moving to another municipality,
starting university, getting a passport. Each names real MITOS procedures by id.
A label names the life event; what the log records is the administrative
procedures that follow it (after a death: its declaration, the registration
act, the certificates), never the event itself.

**The procedures, their steps, their durations and their evidence links are
MITOS's** (but for the one refusal step marked as synthetic, in step 4 above).
**Everything else is an assumption of this dataset**: which procedures
form a scenario, how often a life event happens, the probability that a citizen
starts each procedure, the delays, the reuse and retry behaviour, the
background rates. None of it is measured yet, though a background rate can
come from usage statistics and says so. Change it in `scenarios.json`; the
file explains each key.

To add a scenario, look up the procedure ids on mitos.gov.gr, add a block, and
run `--describe` to see the evidence that comes with it. MITOS sometimes lists
evidence that applies only in special cases (a death certificate for a birth
allowance); set its chance under `evidence` to lower or remove it.

### Services requested again

A life event can happen to a citizen more than once in the window, and its
procedures then start again. That is right for a passport or a birth, not for
a first old-age pension. `repeats.json` says, per service, how likely a citizen
who already obtained it in an earlier life event requests it again: 0 never, 1
every time.

- **When a service counts as obtained.** A request of it, as the goal of a
  life event or as evidence for another request, that was completed in
  another life event by the moment this one happens. Life events are
  simulated in the order they happen, so a request still under way, or one
  that ends later, never stops a request; background use does not count. A
  goal request is the only one left out: evidence follows its own reuse rule.
  The question is asked when the life event happens, not when the citizen
  applies: a goal that waits some months after its life event is still
  requested if another life event obtained the service in the meantime.

- **Only what is known.** A service that is not listed is requested again
  every time, as before this file existed, so values can be added one service
  at a time and a catalogue refresh needs nothing. Each entry says why.
- **Bundled values.** The private-sector old-age pension is set at 5% (a
  small value standing for second careers, such as the military or education,
  that the scenario does not list) and the first-year registration at 10% (a
  second degree). With them, the default log leaves out 1 second retirement
  and 4 second registrations.
- **Not a retry.** A request that failed or was abandoned is retried inside
  its life event whatever the file says; services that wait for a skipped one
  are skipped with it.
- **Where to change it.** In the app, the column *again, if obtained before*
  of a scenario's procedures; on the command line, `--repeats FILE`, or
  `--no-repeats` to give the log that a configuration gave before this file
  existed. A project saved from the app carries its values.
- **Older configurations.** The bundled scenarios run with `repeats.json`. A
  scenarios file or project saved without likelihoods runs without them, in
  the app and with `--scenarios`, so it gives the log it gave before; add
  `--repeats repeats.json` to apply the bundled values to it. The manifest
  records which applied.
- **What a request left out means.** The count in the manifest and in
  Inspect is of requests, not life events: one life event can leave out one
  request and make others, and a likelihood of 0 still lets a citizen whose
  earlier request failed try again in a later life event.

### Background use

Each background service has its own rate in `scenarios.json`: how many times
a year an average citizen requests it for a reason unrelated to any life
event.

```json
"265882": {"per_year": 1.31, "service": "Solemn declaration and electronic solemn declaration",
           "source": "GRNET (EDYTE SA): 5,526,545 solemn declarations issued through gov.gr in 2022 ..."}
```

- **From statistics.** A yearly count of requests divided by the population
  is the rate, so a published figure goes straight in. Subtract the requests
  the scenarios already make as evidence, which the log adds on top, and say
  in `source` which period, channel and population the figure covers.
- **One service at a time.** Changing one rate leaves the others as they
  were. In the log, a citizen's background requests are drawn at the total
  of the rates, each picking its service in proportion to them, which is the
  same as drawing every service at its own rate. Some citizens use services
  more than others (a random activity level, 1 on average).
- **By age group, if needed.** `"by_age": {"75+": 0.5}` sets the rate for
  some age groups; 0 means that group never requests the service. In the
  app, the age columns show each group's rate. A cell left at the general
  rate follows it when the general rate changes; a cell changed to another
  value becomes that group's own rate. (A group's own rate equal to the
  general rate is the same thing until the general rate changes, when it
  follows.) Rows can be deleted from the table; a service is added with the
  search below it.
- **Bundled values.** The solemn declaration and the authorisation are
  fitted to GRNET's counts of documents issued through gov.gr in 2022
  (5,526,545 and 1,515,062; the Ministry of Digital Governance's *Four-year
  programme of the National Policy on Administrative Procedures 2020-2024*,
  January 2023, section 3.1), over the 8.75 million adults of the 2021
  census: 0.632 and 0.173 issued per adult and year. GRNET counts documents
  issued online, so `docs/calibrate_background.py` fits the rate at which
  the log's *completed digital* requests match those counts, once the
  scenarios' own are subtracted: 1.31 and 0.176 requests a year, in both
  channels. The counter part is inferred, not measured. Rerun the script
  when the scenarios, the channels or the failure model change; it also
  prints what the log gives with the configured rates. The solemn
  declaration is by far the most frequent request, as people who know Greek
  public services say. The other services keep their share of the 1.5 a year
  of release 1.1.0, as assumptions; each entry says which.
- **In the app**, the Population view shows the rates in a table, with a
  column per age group on request and the total below it.
- **Older files.** Releases up to 1.1.0 gave one `rate_per_year` shared by
  relative weights. Such a file, or a project saved then, is read as it was
  and gives the log it gave; the app converts it to rates per service only
  when a value is changed.

## The catalogue

`catalogue.json.gz` is a snapshot of all the published MITOS procedures (4,438
in the snapshot of 2026-12-19), reduced to what the generator needs: titles, owner, life events, the two step
trees (counter and digital) and the evidence links. Any of them can be used in
a scenario.

### Keeping up with MITOS

A scheduled job (`.github/workflows/refresh-catalogue.yml`) downloads all of
MITOS again on the first of every month, compares the result with the catalogue in the
repository and commits the new one only when its content differs. It writes
what changed to `CATALOGUE_CHANGES.md` and `catalogue_changes.json`: new,
withdrawn and changed procedures, which bundled scenarios are affected, and,
counted apart, the procedures whose English step names changed without the
procedure changing: a log made afterwards does not use the same labels.
When two procedures translate the same Greek step differently, the more
frequent English wins, and of equally frequent ones that of the lower
procedure id, so the same download always gives the same catalogue.

The comparison is on content, not dates. MITOS's own update dates and its
change feed are dominated by automated bulk edits (every procedure showed an
update within ten days when this was written), so they say little about
whether a procedure really changed.

The generator and the app always use the latest catalogue. A scenario that
names a procedure MITOS has withdrawn is reported and must be fixed before a
log can be generated. Each refresh is tagged `catalogue-<date>`, and a
dataset's `manifest.json` gives the date of the catalogue it was made with. To
reproduce it, keep the generator, `scenarios.json` and `repeats.json` of the
release that made it and restore only the catalogue file from that tag:

```bash
git show catalogue-2026-11-16:catalogue.json.gz > old.json.gz
python generate.py --catalogue old.json.gz --out again/
```

Checking out the whole tag instead gives the generator as it was on that
date, which may lack later features. The dataset in `out/` was made with the
catalogue of 2026-11-16, before repeats were judged by time; it and the
figures computed from it are regenerated before the next release.

To refresh by hand:

```bash
python build_catalogue.py --cache raw/
```

This downloads about 5,000 small JSON documents from the public API and takes
a quarter of an hour; it reports the documents fetched and the time left as it
goes. Give it an empty cache folder: the cache is for resuming an interrupted
download, and documents already in it are taken as current.

The app offers the same as *Refresh from MITOS now* in its Catalogue view, with
a progress bar and a Stop button, when it runs on your own machine. A hosted
app does not show it, since it cannot keep the file and every visitor could
send MITOS 5,000 requests; set `MITOS_ALLOW_REFRESH=1` to show it anyway.

To see what a new catalogue changes:

```bash
python catalogue_changes.py old.json.gz catalogue.json.gz
```

English labels come from MITOS where it publishes them (594 procedures, and
any Greek step name that one of those translates). `translations_en.json`
holds unofficial English renderings, written for this dataset, of the
remaining titles and steps used by the bundled scenarios. A label with no
English stays in Greek; `--describe` lists those.

## Releases and the hosted app

The version is `__version__` in `generate.py`; `CHANGELOG.md` says what each
release changed. To release: set the version, add its section to the changelog,
merge, then publish a GitHub release whose tag is `v` and the version.

Publishing does the rest. The *Release* workflow checks that the tag is the
version the code states and moves the `release` branch to it. A hosted app that
watches that branch updates by itself, with every release and with nothing
else: work merged into `main` stays out of sight until it is released. The
monthly catalogue refresh also writes the new catalogue to `release`, so the
hosted app follows MITOS between releases. Nobody commits to `release` by hand.

### On Streamlit Community Cloud

1. At [share.streamlit.io](https://share.streamlit.io), create an app from this
   repository, with branch `release` and main file `app.py`. Deploying from a
   private repository needs administrator rights on it, and a free account can
   hold one private app.
2. Choose who may see it under the app's sharing settings; an app from a
   private repository starts private.
3. Nothing else: it installs `requirements.txt` and reads `.streamlit/config.toml`.

There the app hides *Refresh from MITOS now* and allows 5,000 citizens. To
change the limit, add `MITOS_MAX_CITIZENS = "..."` to the app's secrets.

## API documentation

The modules (`generate`, `build_catalogue`, `catalogue_changes`, `bundles`)
and the prototype methods are documented from their docstrings at
<https://processmining-uottawa.github.io/MITOS-JourneyGen/>, published for every
release by the *API documentation* workflow. To build it locally:

```bash
pip install pdoc
```

```bash
python docs/build_api_docs.py
```

It writes `docs/api/` (not committed). `app.py` is left out: it is the
Streamlit page, which runs as soon as it is imported.

## Tests

```bash
pip install pytest pytest-cov bandit
```

```bash
python -m pytest tests -q
```

About 230 test cases (all passing; see
[docs/test_results.md](docs/test_results.md), case by case): worked examples
whose answers were computed by hand, the rules every generated log promises
(durations within the MITOS bounds, counter steps in office hours, the retry
limit, reuse only while a result is valid), each command line end to end, the
catalogue download and comparison against a made-up MITOS (no test uses the
network), every view of the app driven without a browser, and the default
dataset in `out/` regenerated byte for byte.

Three checks judge the tests themselves, described in
[docs/testing.md](docs/testing.md):

- **Security.** `python -m bandit -r . -c bandit.yaml` reports nothing. Its
  first scan, and a review of what it cannot see, led to a downloader that
  only talks to the MITOS API, checked procedure ids, a safe XES writer, and
  limits a loaded project cannot exceed.
- **Coverage.** About 95% of the statements (`python -m pytest tests --cov`).
- **Mutation.** `python tests/mutation_check.py --without-golden` plants 44
  realistic bugs one at a time; the tests catch every one.

On GitHub the tests run for every pull request on Linux and Windows, with a
coverage floor of 85%, and bandit must report nothing.
`python docs/build_test_report.py` rewrites the test results page.

## Limitations

- Alternatives inside one instance are chosen independently, so an instance can
  be filed at a Citizen Service Centre and delivered by the municipality.
- A branch is treated as a failure from its Greek name, by a keyword list in
  `generate.py`. It is a heuristic.
- Many MITOS steps are back-office steps. The log therefore mixes what a
  citizen does with what a clerk does, as an agency's own system would.
- Durations are uniform between MITOS's minimum and maximum. Queues, seasons
  and workload are not modelled.
- Life events start inside the window, but their instances run to completion,
  so the log extends past the window's end.
- One citizen acts alone: a marriage or a birth involves one applicant.

## A baseline method

`prototype/` holds first methods for finding journeys, and their scorer. They
need numpy, pandas and scipy, and write their results next to the log.
[docs/methods.md](docs/methods.md) describes each one in full, what it is good
and bad at, and compares them in one table; the app opens it from *Score a
method*.

```bash
python prototype/discover.py out/
```

```bash
python prototype/score.py out/
```

`discover.py` reads only `events.csv`. For each ordered pair of services it
fits a mixture to the delays between them for the same citizen: related uses
with a log-normal delay, and chance uses whose delay is measured from the same
two services used by different citizens. It writes the learnt window of every
related pair (`pairs.csv`), the likely links between instances (`links.csv`)
and the journeys. `score.py` compares the journeys with the ground truth and
with fixed-gap baselines.

`prototype/hawkes.py` (also needs scipy) is a second method, run and scored the
same way. It fits a multivariate Hawkes process: an instance is either
spontaneous or triggered by one earlier instance of the same citizen, with a
log-normal delay per service pair, a background rate that follows the calendar,
and an activity level per citizen.

`prototype/latent.py` is a third method: a latent life-event model. A hidden
life event of some kind shows up as its first instance and brings further
instances, each service at a rate and after a delay that depend on the kind.
Instances attach to the event, not to each other, and the kinds are learnt.
It is the only one of the three that answers the original question directly:
`latent_kinds.csv` lists each discovered bundle, with the services it brings
and their windows. The number of kinds is an upper bound (`--kinds`, 12 by
default); unused kinds stay empty.

None of the three uses the register: they read `events.csv` and nothing else.

Each method writes its journeys twice. As a partition, an instance is in one
journey: connected components of the links for the mixture, the tree of most
likely parents for Hawkes and the latent model. Overlapping, an instance can be
in several: groups of links that share triangles for the mixture, so that an
instance which only bridges two groups joins both; every likely parent for the
other two.

| Default dataset | Precision | Recall | F1 | Episodes whole | Journeys clean |
|---|---|---|---|---|---|
| Mixture, overlapping | 84% | 94% | 89% | 80% | 79% |
| Mixture, partition | 77% | 98% | 86% | 94% | 78% |
| Hawkes, overlapping | 91% | 88% | 89% | 81% | 91% |
| Hawkes, partition | 91% | 87% | 89% | 81% | 92% |
| Latent, overlapping | 86% | 84% | 85% | 76% | 80% |
| Latent, partition | 88% | 80% | 84% | 74% | 81% |
| Best fixed gap (30 days) | 58% | 77% | 66% | 75% | 55% |

The learnt methods hold up under the unrelated use that surrounds the life
events; a fixed gap does not. On the default log of release 1.1.0, with 1.5
unrelated requests per citizen and year instead of today's 2.6, the 30-day gap
reached 73% F1 and the learnt methods 85% to 90%, about what they reach now.

On a 10,000-citizen log the latent model's 12 kinds include one for seven of
the eight scenarios, and 82% of its journeys fall in the kind of their
scenario. The birth of a child shares a kind with losing a job and starting
university there; which scenario misses out varies from one log to the next
(on the default log, getting married, with 90% of journeys in the right kind).

Precision and recall are over pairs of instances: "share a journey" against
"share a true episode". These are prototypes, with hand-set thresholds and no
control for the number of service pairs tested.

**No log-only method finds the truly shared instances.** With `--rate-scale 4`
and 10,000 citizens, 813 instances are shared; the overlapping mixture puts 7%
of them in two journeys, Hawkes 3% and the latent model 2%. Overlap helps by not
merging two episodes through a bridge, not by recognising a reused certificate.
A reuse leaves no event: the second episode simply lacks a request.

### With the register

`prototype/register.py` brings in what MITOS states: which procedures a
procedure requires as evidence, and how long a result stays valid (90 days
assumed where MITOS gives none). An instance of B *uses* the citizen's latest
valid instance of A when the register says B requires A.

```bash
python prototype/register.py out/
```

It is applied in two ways. **Register only** builds journeys from those links
and nothing learnt. **Register added** takes the journeys of a log-only method
and, where a journey holds a B but none of an A it requires, adds the valid
earlier A the citizen holds; that A stays in its own journey too.

| Default dataset | Precision | Recall | F1 | Episodes whole | Shared found |
|---|---|---|---|---|---|
| Hawkes | 91% | 88% | 89% | 81% | 14% |
| Hawkes + register | 89% | 93% | 91% | 89% | 82% |
| Mixture + register | 83% | 97% | 89% | 85% | 55% |
| Latent + register | 85% | 87% | 86% | 81% | 68% |
| Register only | 93% | 31% | 46% | 39% | 45% |

The register alone is precise and badly incomplete, worse than a fixed gap:
it knows that a pension needs a certificate, not that a move brings both a
residence certificate and a change of address. Added to a learnt method it
does the one thing learning cannot, and little else.

Read these numbers with care. The generator built its bundles from the same
evidence links, so the register fits this data better than it would fit real
logs, where not every requirement is exercised and not every dependency is
written down. The default dataset has only 22 shared instances; with
`--rate-scale 4` and 10,000 citizens (813 of them) Hawkes + register finds 75%.

## From journeys to an answer

The question behind all this is: **which services do citizens use together, in
what order, and which would gain most from being integrated?** Journeys, true
or found by a method, are grouped instances. `bundles.py` turns them into that
answer.

```bash
python bundles.py out/
```

```bash
python bundles.py out/ --journeys out/journeys_hawkes.csv
```

The first uses the true episodes; the second, the journeys a method found,
which is all there would be on real data. It changes the level of the log. In
`events.csv` a case is a service instance and an activity is a step. In
`journey_log` a **case is a journey and an activity is a service**, with the
start and the end of each instance, the owning organisation as `org:role`, and
the kind of life event as the case attribute `kind` when it is known.

| File | Content |
|---|---|
| `integration_report.md`, `integration_opportunities.csv` | What could be integrated, as recommendations with the evidence for each. See below. |
| `journey_log.xes.gz`, `journey_log.csv` | The service-level log. |
| `integration_candidates.csv` | Ordered pairs of services used in the same journey: how many journeys, how often the second follows the first, lift over the second one's popularity, the wait between them, and whether they belong to different organisations. |
| `journey_variants.csv` | The most common whole sequences of services. |
| `repeated_requests.csv` | Services requested more than once inside a journey. |

On the default dataset, with the true episodes, the strongest candidates are
*MyPhoto* then *Greek passport* (184 journeys, 3 days apart, two ministries),
*Solemn declaration* then *Greek passport* (179 journeys) and *Declaration of
a death* then *Death registration act* (130 journeys). The death
registration act is requested again in 62% of the journeys that hold it:
the duplication an integration would remove.

### From tables to recommendations

A table of pairs is not yet advice. A recommendation needs four things: that
the services really go together, what kind of relation it is, what it costs
citizens today, and how hard it would be. `integration_report.md` works those
out and states each finding as a recommendation:

| Recommendation | The pattern in the log |
|---|---|
| 1. One entry point for the life event | The services most journeys of a kind hold. |
| 2. Offer as one step | Citizens always chain the two, in the same order. |
| 3. Fetch automatically | Nearly every journey with the second has the first before it: an input the second could obtain itself. |
| 4. One application for both | Citizens need both, in either order. |
| 5. Reuse instead of asking again | A result the citizen already has is requested again in the same journey. |
| 6. Fetch when needed | Citizens request the first almost only for the second, but only some need it: an occasional input. |

The numbers order the kinds by how much each typically changes for citizens,
1 the most. That order is a judgement, not a measurement.

![The ten best trade-offs on the default dataset, in the Bundles to integrate view](docs/images/app_opportunities.png)

Each recommendation comes with its evidence in a sentence, the requests
citizens would no longer make, the citizen-days between the two services today
(an upper bound on time saved), whether MITOS confirms the dependency, and the
effort, numbered the same way:

| Effort | Means |
|---|---|
| 1 low | One organisation. |
| 2 moderate | One organisation with a change of channel, or several services of one organisation behind one door. |
| 3 high | Across organisations. |
| 4 very high | Across organisations with a change of channel, or four or more organisations. |

A pair that goes together in the log but is *not in MITOS* may be a dependency
nobody wrote down.

**What counts.** A pair needs 10 journeys, a tenth of the journeys of its kind,
and a lift of 1.5. An unordered pair is left out when both services already
belong to the entry point of their life event: the entry point says once what
the pairs would say for every two of its services. On the default dataset that
leaves 84 recommendations, 18 of them unordered pairs.

**Failed requests.** `truth_instances.csv` says how each request ended, as a
real system's status field would. With it, each recommendation counts the
requests concerned that failed or were abandoned, each of which sent a citizen
back to try again, and that count weighs in the score. `journey_log` carries
`outcome` on every event and `failed_requests` on every journey. The generator
draws failures at random, except that a procedure is refused when evidence it
requires was never obtained (itself a random failure). So here the counts
mostly say how failure-prone the services are; `supports_case` in the truth
tells which refusals followed from missing evidence, and in the log those
that MITOS gives no failure branch end on the synthetic refusal step.

**The ten best trade-offs.** Every recommendation gets a score from 0 to 100,
and the report opens with the ten highest, at most three per kind of journey
and four of one kind of recommendation. The score multiplies three things:
benefit (half of it reach, 35% requests saved, 15% waiting; with outcomes in
the log, 15% goes to failed requests instead and the other three shrink in
proportion, to 42.5%, 29.75% and 12.75%),
certainty (full when MITOS confirms the pair, less when it does not or when the
lift is low) and effort (full at level 1, down to 55% at level 4). The weights are choices;
they make the ranking reproducible and open to argument, not right.

On the default dataset the list opens with one entry point for getting a
passport (241 journeys, two organisations, 92 failed requests among those
concerned, score 52), then *Death registration act* and *Certificate of
closest relatives* as one step (104 journeys, one organisation, confirmed by
MITOS, score 44), then one entry point for a death in the family (130
journeys, score 38).

**The ranking travels with the log.** `journey_log` carries it as attributes:

| Attribute | On | Content |
|---|---|---|
| `top_opportunity` | journey | The best-ranked of the ten that this journey shows, or "none". |
| `opportunity_rank` | journey | Its rank, 0 for none. |
| `requests`, `organisations`, `repeated_requests`, `failed_requests` | journey | Numbers: requests made, bodies involved, requests for something already requested, requests that failed or were abandoned. |
| `outcome` | event | How the request ended: completed, unsuccessful or abandoned. |
| `avoidable_request` | event | "yes" when a ranked recommendation would make this request unnecessary. |
| `repeated_request` | event | "yes" for a second or later request of a service in the journey. |

The recommendations come from the log alone; the register only annotates them
(`--no-register` leaves that out). The thresholds are parameters of
`bundles.opportunities` and are choices: someone who knows the services should
set them. A log cannot tell an occasional input from a consequence, and it
knows nothing of legal or technical feasibility.

### Opening it in PM4Py-UCM

`journey_log.xes.gz` is an ordinary event log.
[PM4Py-UCM](https://github.com/ProcessMining-uOttawa/pm4py-ucm) reads it as an
interval log and mines a map of the services citizens chain together, with the
organisations as components, so the points where a journey crosses from one
body to another are visible. Mine one model per kind; all kinds in one model
is too much to read. Since PM4Py-UCM 0.9.3 the simplest way is *Split by
attribute* in the sidebar, set to `case:kind` (version 0.10 suggests it): one model per
kind under a root map with one stub per kind (in Python,
`discover_ucm_by_attribute(log, "case:kind")`). A model family partitioned on
`kind`, or a filter, works too. Use the XES rather than the CSV to keep both
timestamps.

![PM4Py-UCM, Model view: the journey log split by case:kind](docs/images/pm4py_ucm_split_by_kind.png)

The model for *Getting a passport*, in BPMN notation, with the organisations as
coloured boxes: MyPhoto and the solemn declaration (Digital Governance) before the
issuance (Citizen Protection), and a birth certificate (Interior) only when
none is valid. Both pictures are from PM4Py-UCM 0.10.1. The app of that
version divides each kind into smaller maps; this one is the kind as a single
map, as the Python call above gives it.

![The passport journeys mined by PM4Py-UCM, in BPMN notation](docs/images/pm4py_ucm_passport_bpmn.png)

The same split works on the raw `events.csv`, set to `service`: one model per
procedure, which describes each procedure but not which go together.

The ranking attributes are case attributes there, so they can be used like any
other: a model family partitioned on `top_opportunity` sets the journeys that
show an opportunity beside those that do not, a filter keeps the journeys
behind one recommendation, and the numeric ones serve as dashboard measures.
With PM4Py-UCM 0.9.3 the log was read with all of them typed correctly, its
partition advisor proposed `kind`, `requests`, `organisations`,
`opportunity_rank` and `top_opportunity`, and a family was mined on
`top_opportunity`.

The app does the same in its **Bundles to integrate** view, for the true
episodes or for any method run in *Score a method*, and offers the files as
downloads.

## Open issues

- **The subject of a journey.** Every episode has one applicant. In reality
  several people act after one life event: relatives after a death, two parents
  after a birth. Their instances share the person the procedures are *about*
  (the deceased, the child), not the applicant. A method that links instances
  by `citizen_id` alone would split such bundles. To study this the generator
  needs households, episodes spread over several applicants, and a subject
  identifier on each instance (present in some services, missing in others, as
  it would be in real logs). Deferred on purpose (2026-11-16) to keep the first
  version simple.

## Licence and attribution

Procedure data: MITOS, National Register of Administrative Procedures, Hellenic
Republic, licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
`catalogue.json.gz` is adapted from it and is under the same licence, as are
the logs generated from it (including `out/`), since they reproduce MITOS's
titles and step names. `translations_en.json` adds unofficial English
renderings of MITOS text and is under CC BY-SA 4.0 as well.

The code (`*.py`, `scenarios.json`, the workflow) is under the MIT licence; see
`LICENSE`.
