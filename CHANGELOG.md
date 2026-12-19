# Changelog

What changed in each release of MITOS-JourneyGen, newest first. Changes to the
MITOS catalogue itself are in [CATALOGUE_CHANGES.md](CATALOGUE_CHANGES.md) once
a monthly refresh has found any.

## 1.1.0 - 2026-12-19

Changes asked for by the reviewers of the demo paper, with fixes from two
reviews of them. **Generated logs are unchanged**: the same seed gives the
log that 1.0.1 gave, and `out/` holds the same events.

**Process models**

- A procedure is shown as a process model in the Catalogue view (*Look up a
  procedure*) and the Scenarios view: its steps in BPMN notation, a task per
  step with who performs it, a gateway where there is a choice, failure
  branches marked *unsuccessful*, and steps that no request can reach set
  apart. The diagram is the flow the generator follows (`diagram.py`).
- A link opens the BPMN diagram MITOS draws for the same procedure, with the
  documents each step needs.

**Inspect**

- How long an episode lasts is a box plot per life event.
- One citizen's timeline has a row per true episode: requests at their real
  times, close ones stacked, a diamond at each life event, and a reused
  request drawn paler in the row of the episode that reused it. The earlier
  row per service is one click away, also with real times.
- *The timeline as a table* lists every mark in a table that a keyboard and
  a screen reader can go through.

**Scores**

- *Shared precision*, beside *shared found*: of the instances a method puts
  in two journeys, the share that are truly shared. The register variants
  find shared instances by flagging many: on the default dataset 2 to 8 in
  100 of their flags are right.
- A log with no shared instance is scored without error.
- The headings of the score table take two lines instead of being cut.

**Data and documentation**

- The default dataset includes `events.xes.gz` beside `events.csv`.
- A glossary maps the tool's words to process mining terms. The app and the
  README say that the ground truth is true by construction, that a scenario
  label names a life event while the log records the procedures that follow
  it, and what background use is.

**Tests**

- 165 test cases (136 in 1.0.1), each new one checked to fail before its
  change; 37 planted bugs, all caught.

## 1.0.1 - 2026-12-15

Fixes from two external reviews of 1.0.0 (code, tests, documentation and
accessibility). **Generated logs change**: two of the fixes are in the
generator, so the same seed no longer gives the log that 1.0.0 gave. The
default dataset in `out/` is regenerated (75,064 events, 10,290 service
instances, 955 episodes), and every figure, screenshot and slide that quotes
it is redone. File formats and command lines are unchanged.

**Generator**

- A procedure is requested once every request for its evidence has ended.
  When evidence it requires was never obtained, the citizen applies all the
  same and the request is refused: it is `unsuccessful` and is not tried
  again. In 1.0.0 such a procedure could complete, and could even start
  before the failed evidence request.
- A refused request takes the failure branches MITOS publishes for the
  procedure. Where there is none, it ends on one activity that MITOS does not
  publish, *Application refused: required evidence missing (synthetic step)*,
  and never shows the step that would grant it.
- `supports_case` is filled on every evidence request, obtained or not.
- Gzipped XES carries no time or file name in its header: the same seed gives
  the same bytes.

**Scoring and methods**

- A membership given twice counts once; an instance an answer leaves out
  counts as a journey of its own, in the scores, in the table by scenario and
  in the register command; case ids may be numbers.
- The pair mixture, Hawkes and latent methods no longer stop on a log with
  nothing to learn or with no event at all.
- The register reads validities in hours and minutes, as the generator does.

**App**

- An uploaded answer is scored again when it is replaced under the same file
  name, and reaches the Bundles view whatever its file is called.
- Inspect counts each shared instance once.
- Accessibility: *Read in full* under each recommendation opens its text by
  keyboard or touch; score numbers meet the contrast threshold in both
  themes; the tables have names for assistive technology.

**Documentation and tests**

- Corrected: the number of shared instances, how the 15% for failed requests
  is taken, how the chance curve is sampled, what `--kinds` counts, which
  journeys *journeys clean* counts, and what the register does to *shared
  found*.
- The slides and screenshots show the new dataset; the PM4Py-UCM slides use
  PM4Py-UCM 0.10.0rc6.
- 136 test cases (104 in 1.0.0), each new one checked to fail before its fix;
  34 planted bugs, all caught; coverage about 93%.

## 1.0.0 - 2026-11-19

The first stable release: the generator, its file formats and its command
lines are now considered stable. Since 0.1.1, the work has gone into making
the tool safe, well tested and documented; generated logs are unchanged
(the default dataset in `out/` is reproduced byte for byte).

**Security** (from a bandit scan, now clean and run on every pull request)

- The catalogue download only fetches from the MITOS API over https, and
  refuses a procedure id that is not a number before it names a file.
- XES attributes are written with an escaper that also drops the control
  characters XML 1.0 forbids, so free text from MITOS cannot make a log
  invalid.
- A run refuses values far outside what it can handle (a window of more than
  ten years, life-event rates above two a year, chances outside 0 to 1,
  delays of more than ten years ...), so a project file loaded into the hosted
  app cannot make it run for ever.

**Tests and documentation**

- Coverage rose from 81% to about 90%, now measured in CI with a floor of 85%:
  the command lines, the catalogue build and comparison, the scoring of
  methods and the rules a generated log promises (durations within the MITOS
  bounds, counter steps in office hours, the retry limit, reuse only while a
  result is valid) have their own tests.
- `tests/mutation_check.py` plants 22 realistic bugs and checks that the
  tests catch each of them.
- API documentation from the docstrings, built with pdoc and published on
  GitHub Pages for every release; the public functions that had no docstring
  have one.
- `docs/testing.md` describes the test strategy (kinds of tests, security,
  coverage, mutation, CI), and `docs/test_results.md`, written by
  `docs/build_test_report.py`, lists every test case with its result.
- The README summarises every command line.
- `docs/README.md` says what each page and file in `docs/` is for.

**Fixes**

- `catalogue_changes.py --help` crashed on a `%` in a help text, and
  `prototype/score.py` had no `--help`. Every option of every command now has
  a help text, and a test checks it.

## 0.1.1 - 2026-11-17

The catalogue follows MITOS monthly, and the documentation shows the tool.

- The catalogue is refreshed from MITOS on the first of every month
  instead of every Monday. The app says so on its Start page and in the
  Catalogue view.
- The README opens with the logo and links to the app, the slides, the
  method guide and this changelog, and shows the app and PM4Py-UCM in
  eight screenshots.
- Introduction slides in `docs/presentation/` (PDF and PPTX, with speaker
  notes) walk through the default dataset from the question to a
  recommendation.
- `assets/social/` holds the repository's social preview.

## 0.1.0 - 2026-11-16

The first release.

**Generating logs**

- `generate.py` writes a synthetic event log of citizens using Greek public
  services, as CSV or XES, with the ground truth in separate files. Every
  service follows the step tree of a procedure published in MITOS; life events
  start bundles of procedures together with the evidence they require.
- Eight bundled life-event scenarios, defined in `scenarios.json`.
- Instances can belong to two episodes, when a citizen reuses a certificate.
- Remarks on values that are allowed but unrealistic, and checks that stop a
  run that cannot work.
- A default dataset of 2,000 citizens in `out/`, reproduced byte for byte by
  seed 1 on Linux and Windows.

**The catalogue**

- A snapshot of the 4,416 procedures published in MITOS, with the script that
  builds it and one that says what changed between two snapshots.
- A weekly job that refreshes it and records what changed.

**Finding journeys**

- Four methods and a scorer in `prototype/`: a delay mixture per pair of
  services, a Hawkes process, a latent life-event model, and the register's
  evidence links alone or added to any method. `docs/methods.md` describes and
  compares them.

**From journeys to recommendations**

- `bundles.py` turns journeys into a journey-level log that PM4Py-UCM mines,
  and into ranked integration recommendations of six kinds, each with its
  evidence, effort, failed requests and whether MITOS confirms it.

**The app**

- `app.py`, for Streamlit: a Start page, scenario editing that reads as a story
  first, generation with an estimate and progress, inspection, scoring of
  methods, the recommendations, and the catalogue. Light and dark themes.
