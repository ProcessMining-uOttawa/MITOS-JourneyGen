# Test results

MITOS-JourneyGen 1.2.0, run on 2026-12-20 with Python 3.13.2 on Windows. Written by `docs/build_test_report.py`; the strategy behind these tests is in [testing.md](testing.md).

| | |
|---|---|
| Test cases | **234 of 234 passed** in 843 s |
| Statement coverage | **95%** (3,233 of 3,409 statements) |
| Security scan (bandit) | **0 issues** in 5,825 lines; 7 reviewed exceptions marked `# nosec` |
| Mutation check | **44 of 44 planted bugs caught** without the byte-for-byte test (2026-12-20) |

## Coverage by module

| Module | Statements | Covered |
|---|---:|---:|
| `app.py` | 1070 | 90% |
| `build_catalogue.py` | 170 | 95% |
| `bundles.py` | 368 | 100% |
| `catalogue_changes.py` | 147 | 98% |
| `charts.py` | 42 | 100% |
| `diagram.py` | 63 | 100% |
| `docs/calibrate_background.py` | 47 | 77% |
| `generate.py` | 729 | 95% |
| `ocel_export.py` | 117 | 97% |
| `prototype/discover.py` | 167 | 99% |
| `prototype/hawkes.py` | 119 | 99% |
| `prototype/latent.py` | 160 | 98% |
| `prototype/register.py` | 116 | 100% |
| `prototype/score.py` | 94 | 100% |

## Mutation check

Each row is a bug planted in the code, and a test that fails because of it (with or without the byte-for-byte test of out/).

| # | File | Planted bug | Result | Caught by |
|---:|---|---|---|---|
| 1 | `generate.py` | XES attributes no longer escape & | killed | test_security.py::test_xml_attributes_are_escaped_and_cleaned |
| 2 | `generate.py` | control characters reach the XES | killed | test_security.py::test_xml_attributes_are_escaped_and_cleaned |
| 3 | `generate.py` | range check forgets the upper bound | killed | test_generator_rules.py::test_repeat_likelihoods_are_checked |
| 4 | `generate.py` | a value of the wrong type is not reported | killed | test_security.py::test_values_that_would_run_away_stop_a_run[<lambda>-retry_probability] |
| 5 | `generate.py` | waits for a missing procedure accepted | killed | ERROR test_command_line.py::test_generate_writes_the_log_the_truth_and_a_manifest |
| 6 | `generate.py` | expired certificates reused | killed | test_generator_rules.py::test_a_certificate_is_reused_only_while_it_is_valid |
| 7 | `generate.py` | reuse chance inverted | killed | test_generator_rules.py::test_reuse_follows_its_probability |
| 8 | `generate.py` | one retry too many | killed | test_generator_rules.py::test_no_instance_is_attempted_more_often_than_allowed |
| 9 | `generate.py` | durations exceed the MITOS maximum | killed | test_generator_rules.py::test_every_step_lasts_between_the_mitos_minimum_and_maximum |
| 10 | `generate.py` | counter open on Saturdays | killed | test_generator_rules.py::test_counter_steps_happen_in_office_hours |
| 11 | `generate.py` | failure branches as likely as others | killed | test_generator_rules.py::test_failure_branches_follow_their_weight |
| 12 | `bundles.py` | journeys of exactly min_size dropped | killed | test_bundles.py::test_a_journey_becomes_a_case_and_a_service_an_activity |
| 13 | `bundles.py` | candidate pairs not filtered | killed | test_bundles.py::test_rare_pairs_are_not_candidates |
| 14 | `bundles.py` | low-lift pairs recommended | killed | test_bundles.py::test_a_pair_explained_by_a_popular_service_is_not_recommended |
| 15 | `build_catalogue.py` | downloader fetches from anywhere | killed | test_security.py::test_the_downloader_only_fetches_from_the_mitos_api |
| 16 | `build_catalogue.py` | any procedure id names a file | killed | test_security.py::test_a_procedure_id_cannot_name_a_file_outside_the_cache |
| 17 | `build_catalogue.py` | a procedure requires itself | killed | test_command_line.py::test_build_catalogue_offline_from_a_cache |
| 18 | `build_catalogue.py` | an alternative overrides a mandatory link | killed | test_command_line.py::test_build_catalogue_offline_from_a_cache |
| 19 | `catalogue_changes.py` | a failed download is accepted as a refresh | killed | test_command_line.py::test_catalogue_changes_refuses_a_download_that_lost_procedures |
| 20 | `catalogue_changes.py` | a change of validity goes unreported | killed | test_command_line.py::test_each_kind_of_change_in_a_procedure_is_named[change8-validity: P1Y to none] |
| 21 | `prototype/score.py` | F1 computed wrongly | killed | test_score.py::test_pair_scores_on_a_case_worked_out_by_hand |
| 22 | `prototype/score.py` | precision and recall swapped | killed | test_score.py::test_pair_scores_on_a_case_worked_out_by_hand |
| 23 | `generate.py` | a procedure completes without the evidence it requires | killed | test_generator_rules.py::test_a_procedure_fails_when_its_required_evidence_was_never_obtained |
| 24 | `generate.py` | a procedure refused for lack of evidence is tried again | killed | test_generator_rules.py::test_a_procedure_refused_for_lack_of_evidence_is_not_tried_again |
| 25 | `generate.py` | evidence requests do not say what they were for | killed | test_generator_rules.py::test_a_procedure_starts_after_every_attempt_at_its_evidence |
| 26 | `generate.py` | the gzipped log carries the time | killed | test_command_line.py::test_the_same_seed_gives_the_same_gzipped_bytes_whenever_it_is_run |
| 27 | `prototype/score.py` | a membership given twice counts twice | killed | test_command_line.py::test_the_score_by_scenario_follows_the_same_rules_as_the_overall_score[ids0-rows0-0.0] |
| 28 | `prototype/score.py` | an instance left out is not a journey of its own | killed | test_command_line.py::test_the_score_by_scenario_follows_the_same_rules_as_the_overall_score[ids1-rows1-100.0] |
| 29 | `prototype/register.py` | the register drops the hours of a validity | killed | test_command_line.py::test_the_register_reads_a_validity_in_hours_as_the_generator_does |
| 30 | `prototype/hawkes.py` | Hawkes fails on a log with nothing to learn | killed | test_command_line.py::test_a_log_with_nothing_to_learn_gives_single_journeys[hawkes-_hawkes-tables1] |
| 31 | `prototype/score.py` | shared instances with numeric ids are never found | killed | test_score.py::test_case_ids_may_be_numbers |
| 32 | `prototype/register.py` | the register command ignores instances an answer leaves out | killed | test_command_line.py::test_the_register_command_counts_an_instance_left_out_as_a_journey |
| 33 | `prototype/hawkes.py` | Hawkes fails on a log without any event | killed | test_command_line.py::test_a_log_without_any_event_gives_no_journey[hawkes-_hawkes] |
| 34 | `generate.py` | a refused request shows its steps and no refusal | killed | test_generator_rules.py::test_a_refused_request_never_shows_the_step_that_grants_it |
| 35 | `prototype/score.py` | shared precision is shared found under another name | killed | test_score.py::test_shared_precision_is_the_share_of_flagged_instances_that_are_shared |
| 36 | `diagram.py` | the diagram draws steps no request can reach as part of the flow | killed | test_diagram.py::test_steps_after_an_unconditional_end_are_not_part_of_the_flow |
| 37 | `charts.py` | requests too close to tell apart are drawn on top of each other | killed | test_charts.py::test_requests_too_close_to_tell_apart_are_stacked_though_they_do_not_overlap |
| 38 | `generate.py` | a service obtained before is always requested again | killed | test_generator_rules.py::test_a_service_already_obtained_is_not_requested_again_when_its_likelihood_is_zero |
| 39 | `generate.py` | a service completed after a life event stops the request it makes | killed | test_generator_rules.py::test_a_service_completed_later_does_not_stop_a_request_made_before |
| 40 | `generate.py` | a service obtained as evidence does not count as obtained | killed | test_generator_rules.py::test_a_service_obtained_as_evidence_counts_in_a_later_life_event |
| 41 | `generate.py` | a background rate set by age group is ignored | killed | test_generator_rules.py::test_a_background_rate_can_differ_by_age_group |
| 42 | `generate.py` | every background service is picked equally often | killed | test_generator_rules.py::test_each_background_service_is_requested_at_its_own_yearly_rate |
| 43 | `ocel_export.py` | the evaluation OCEL loses the reuse of a request by another episode | killed | test_ocel_export.py::test_discovery_and_evaluation_share_events_but_only_evaluation_recovers_membership |
| 44 | `ocel_export.py` | the portal OCEL, given to a method, carries the ground truth | killed | test_ocel_export.py::test_discovery_and_evaluation_share_events_but_only_evaluation_recovers_membership |

## Test cases

### `tests/test_app.py` (34 of 34 passed)

Drive the app without a browser: every view renders, a log is generated in both formats, and the views that need a log work on it.

| Test case | Result | Seconds |
|---|---|---:|
| Every view renders before a log exists | passed | 24.4 |
| The start page leads to generate | passed | 6.9 |
| A scenario is a story first and an editor on request | passed | 5.0 |
| Picking a life event once is enough | passed | 6.4 |
| The method guide opens as a page of its own | passed | 3.8 |
| Unrealistic values are pointed out where they are set | passed | 7.3 |
| Generate inspect and score (CSV-events.csv) | passed | 29.0 |
| Generate inspect and score (XES, gzipped-events.xes.gz) | passed | 26.7 |
| Generate inspect and score (CSV and OCEL 2.0-portal.ocel.json) | passed | 27.4 |
| The latent models kinds reach the bundles view | passed | 68.8 |
| The same seed gives the same log as the command line | passed | 10.6 |
| A scenario naming a withdrawn procedure is reported | passed | 4.0 |
| An uploaded answer is scored again when it is replaced | passed | 12.3 |
| Inspect counts each shared instance once | passed | 9.6 |
| An upload named like a partition reaches the bundles view | passed | 12.6 |
| Inspect draws durations as boxes and the timeline by episode | passed | 11.3 |
| The timeline by episode shows real intervals life events and reuse | passed | 9.4 |
| The timeline is also a table that tells the copies of a reused request apart | passed | 25.4 |
| The timeline by service draws real intervals too | passed | 26.4 |
| Looking up a procedure shows it as a diagram | passed | 4.7 |
| The score table headings may wrap and are given in full | passed | 7.3 |
| A log without any shared instance is still scored | passed | 9.0 |
| The score view defines shared instances as the scorer does | passed | 7.3 |
| Repeat likelihoods are shown edited and kept with a project | passed | 4.8 |
| A project saved without repeat likelihoods keeps none | passed | 3.7 |
| Inspect tells a retry from another service and another life event | passed | 26.8 |
| Inspect counts the life events drawn and those left without a request | passed | 28.1 |
| A refresh that mitos does not answer says what to do | passed | 4.4 |
| Background rates are shown per service with their sources | passed | 4.5 |
| An older project keeps its background until a value changes | passed | 4.7 |
| A project with its own background rates saves loads and reproduces | passed | 16.1 |
| A new general rate reaches the age groups after further edits | passed | 6.8 |
| A project with a malformed background is refused without breaking the app | passed | 4.4 |
| Every row of the timeline by episode is named | passed | 25.3 |

### `tests/test_assets.py` (3 of 3 passed)

The logo files are what assets/make_logo.py writes, and the app uses them.

| Test case | Result | Seconds |
|---|---|---:|
| The svg files match their script | passed | 0.3 |
| The browser icon is a square png | passed | 0.0 |
| The app shows the logo and offers both themes | passed | 0.0 |

### `tests/test_bundles.py` (16 of 16 passed)

From journeys to a service-level log and integration candidates.

| Test case | Result | Seconds |
|---|---|---:|
| A journey becomes a case and a service an activity | passed | 0.0 |
| Candidates say what follows what and how long citizens wait | passed | 0.1 |
| Sequences and repeated requests | passed | 0.1 |
| The xes holds a trace per journey with both timestamps | passed | 0.1 |
| True episodes put a shared instance in both journeys | passed | 0.0 |
| Each kind of recommendation is recognised | passed | 0.4 |
| Evidence effort and the register are reported | passed | 0.6 |
| The kinds and the effort are numbered in order | passed | 0.0 |
| The score rewards reach and certainty and charges effort | passed | 0.0 |
| The top list is ranked and varied | passed | 0.4 |
| The ranking travels with the journey log | passed | 0.8 |
| A pair the entry point covers is not said twice | passed | 0.3 |
| Rare and weakly tied pairs are left out | passed | 1.0 |
| Failed requests are counted for each recommendation | passed | 0.9 |
| Rare pairs are not candidates | passed | 0.3 |
| A pair explained by a popular service is not recommended | passed | 0.5 |

### `tests/test_catalogue.py` (8 of 8 passed)

The catalogue download and comparison, without the network.

| Test case | Result | Seconds |
|---|---|---:|
| Download reports progress and resumes | passed | 0.0 |
| A document that cannot be fetched is reported | passed | 0.0 |
| Progress can stop the download | passed | 0.0 |
| Comparison finds what changed and which scenarios it touches | passed | 28.4 |
| A list that timed out is fetched again | passed | 0.0 |
| A cache file left empty is fetched again | passed | 0.0 |
| A change of english only is reported | passed | 2.6 |
| The same cache gives the same english in any file order | passed | 0.0 |

### `tests/test_charts.py` (10 of 10 passed)

The figures behind the charts of the Inspect view, worked out by hand.

| Test case | Result | Seconds |
|---|---|---:|
| A box is the middle half and whiskers stop at the last value within reach | passed | 0.0 |
| Boxes are per group and a single value is a flat box | passed | 0.0 |
| The compact timeline has a lane per episode and one for background | passed | 0.0 |
| A reused instance is drawn in the lane of each episode it serves | passed | 0.0 |
| A background instance reused by an episode is in both lanes | passed | 0.0 |
| Empty fields read from a csv make no lane | passed | 0.0 |
| Requests that overlap in a lane are stacked and later ones come back down | passed | 0.0 |
| Requests too close to tell apart are stacked though they do not overlap | passed | 0.0 |
| Lanes are stacked independently and order does not matter | passed | 0.0 |
| Stacked requests are placed inside their lane and do not touch | passed | 0.0 |

### `tests/test_command_line.py` (50 of 50 passed)

The command lines, end to end on a small dataset, and the catalogue build from a made-up MITOS cache.

| Test case | Result | Seconds |
|---|---|---:|
| Generate writes the log the truth and a manifest | passed | 15.5 |
| Generate describe lists scenarios and remarks | passed | 0.3 |
| Generate and describe refuse repeat likelihoods they cannot read (mode0) | passed | 0.3 |
| Generate and describe refuse repeat likelihoods they cannot read (mode1) | passed | 0.3 |
| Generate refuses a scenario it cannot run | passed | 0.3 |
| Generate says when values look unrealistic | passed | 2.7 |
| Bundles writes the answer files | passed | 3.3 |
| Prototype discovery and scoring | passed | 8.0 |
| Build catalogue offline from a cache | passed | 0.0 |
| Build catalogue stops when documents are missing | passed | 0.0 |
| Build catalogue downloads then builds | passed | 0.0 |
| Catalogue changes command line | passed | 0.0 |
| Catalogue changes refuses a download that lost procedures | passed | 0.0 |
| The other prototype methods write journeys | passed | 6.4 |
| Each kind of change in a procedure is named (change0-title) | passed | 0.0 |
| Each kind of change in a procedure is named (change1-steps: 2 to 1) | passed | 0.0 |
| Each kind of change in a procedure is named (change2-steps: branching) | passed | 0.0 |
| Each kind of change in a procedure is named (change3-steps: durations) | passed | 0.0 |
| Each kind of change in a procedure is named (change4-steps: names or roles) | passed | 0.0 |
| Each kind of change in a procedure is named (change5-evidence: +6) | passed | 0.0 |
| Each kind of change in a procedure is named (change6-evidence: -5) | passed | 0.0 |
| Each kind of change in a procedure is named (change7-evidence: alternative flag) | passed | 0.0 |
| Each kind of change in a procedure is named (change8-validity: P1Y to none) | passed | 0.0 |
| Each kind of change in a procedure is named (change9-owner) | passed | 0.0 |
| Every command line explains every option (generate.py) | passed | 0.3 |
| Every command line explains every option (bundles.py) | passed | 2.1 |
| Every command line explains every option (build_catalogue.py) | passed | 0.3 |
| Every command line explains every option (catalogue_changes.py) | passed | 0.2 |
| Every command line explains every option (prototype/discover.py) | passed | 1.9 |
| Every command line explains every option (prototype/hawkes.py) | passed | 2.5 |
| Every command line explains every option (prototype/latent.py) | passed | 1.9 |
| Every command line explains every option (prototype/register.py) | passed | 1.9 |
| Every command line explains every option (prototype/score.py) | passed | 1.8 |
| A log with nothing to learn gives single journeys (discover--tables0) | passed | 0.1 |
| A log with nothing to learn gives single journeys (hawkes-_hawkes-tables1) | passed | 0.1 |
| A log with nothing to learn gives single journeys (latent-_latent-tables2) | passed | 0.5 |
| A log with nothing to learn gives single journeys (register-_register-tables3) | passed | 0.4 |
| The register reads a validity in hours as the generator does | passed | 0.0 |
| The same seed gives the same gzipped bytes whenever it is run | passed | 1.2 |
| The score by scenario follows the same rules as the overall score (ids0-rows0-0.0) | passed | 0.5 |
| The score by scenario follows the same rules as the overall score (ids1-rows1-100.0) | passed | 0.5 |
| The register command counts an instance left out as a journey | passed | 0.3 |
| A log without any event gives no journey (discover-) | passed | 0.4 |
| A log without any event gives no journey (hawkes-_hawkes) | passed | 0.0 |
| A log without any event gives no journey (latent-_latent) | passed | 0.1 |
| A log without any event gives no journey (register-_register) | passed | 0.4 |
| A method given no instance returns no journey (discover) | passed | 0.0 |
| A method given no instance returns no journey (hawkes) | passed | 0.0 |
| A method given no instance returns no journey (latent) | passed | 0.0 |
| The background calibration runs and explains itself | passed | 2.1 |

### `tests/test_default_dataset.py` (3 of 3 passed)

The dataset in ``out/`` is what the command line gives for seed 1, on every platform, with the catalogue it was made with.

| Test case | Result | Seconds |
|---|---|---:|
| Out is reproduced by seed 1 | passed | 63.2 |
| The bundled xes holds the events of the bundled csv | passed | 5.8 |
| A configuration without repeat likelihoods gives the log it gave before | passed | 9.2 |

### `tests/test_diagram.py` (8 of 8 passed)

A procedure drawn as a diagram shows the flow the generator follows.

| Test case | Result | Seconds |
|---|---|---:|
| A procedure without alternatives is a line | passed | 0.0 |
| Alternatives leave through a gateway and rejoin the main line | passed | 0.0 |
| A single alternative is no choice | passed | 0.0 |
| Labels are translated and cannot break the drawing | passed | 0.0 |
| Every path the generator walks is a path of the diagram | passed | 0.6 |
| Steps after an unconditional end are not part of the flow | passed | 0.0 |
| In the real catalogue every step of the flow can be reached | passed | 0.0 |
| A failure branch says so in words | passed | 0.0 |

### `tests/test_generator_rules.py` (48 of 48 passed)

The rules a generated log promises, checked one by one on generated data.

| Test case | Result | Seconds |
|---|---|---:|
| Every step lasts between the mitos minimum and maximum | passed | 4.2 |
| Counter steps happen in office hours | passed | 0.0 |
| No instance is attempted more often than allowed | passed | 1.2 |
| Failure branches follow their weight | passed | 4.9 |
| Reuse follows its probability | passed | 12.9 |
| A certificate is reused only while it is valid | passed | 0.0 |
| A procedure fails when its required evidence was never obtained | passed | 0.8 |
| A procedure starts after every attempt at its evidence | passed | 0.9 |
| A procedure refused for lack of evidence is not tried again | passed | 0.9 |
| Every evidence request names the request it was made for | passed | 0.0 |
| No procedure completes once evidence requested for it failed | passed | 0.0 |
| A refused request never shows the step that grants it | passed | 0.8 |
| A refusal follows some but not all of the steps | passed | 0.8 |
| Every request refused for lack of evidence ends on a refusal | passed | 0.1 |
| The synthetic refusal step has an english label | passed | 0.3 |
| Without a likelihood a service is requested again in a later life event | passed | 11.1 |
| A service already obtained is not requested again when its likelihood is zero | passed | 13.7 |
| A likelihood between zero and one lets some citizens request again | passed | 13.0 |
| A retry inside one life event is not a repeat | passed | 13.1 |
| The services of one life event are not repeats of each other | passed | 5.3 |
| Repeat likelihoods are checked | passed | 0.0 |
| The bundled repeat file reads and explains every value | passed | 0.0 |
| A service completed later does not stop a request made before | passed | 0.0 |
| A service completed before a life event stops its request | passed | 0.0 |
| A service obtained as evidence counts in a later life event | passed | 0.0 |
| A repeat likelihood the generator cannot read is refused by the check | passed | 0.0 |
| An explicit scenarios file without likelihoods runs without them | passed | 0.0 |
| Each background service is requested at its own yearly rate | passed | 7.2 |
| Changing one background rate leaves the others alone | passed | 19.7 |
| A background rate can differ by age group | passed | 6.3 |
| Background rates are checked | passed | 0.0 |
| The bundled background rates say where they come from | passed | 0.0 |
| The background table of the app becomes rates per service | passed | 0.0 |
| A large poisson mean is drawn without underflow (1000) | passed | 0.5 |
| A large poisson mean is drawn without underflow (2000) | passed | 0.3 |
| A large poisson mean is drawn without underflow (5000) | passed | 0.8 |
| A small poisson mean spends the random numbers as before | passed | 0.1 |
| A background the generator cannot read is refused by the check (background0-rate_per_year) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background1-rate_per_year) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background2-rate_per_year) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background3-weight) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background4-weight) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background5-no service to draw from) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background6-by_age) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background7-18-29) | passed | 0.0 |
| A background the generator cannot read is refused by the check (background8-procedure id) | passed | 0.0 |
| A legacy background with valid values still passes | passed | 0.0 |
| The table is read against the background it was built from | passed | 0.0 |

### `tests/test_ocel_export.py` (12 of 12 passed)

Object identities and evidence edges have hand-set expectations independent of the writer.

| Test case | Result | Seconds |
|---|---|---:|
| Discovery and evaluation share events but only evaluation recovers membership | passed | 0.0 |
| Empty generator run can be exported | passed | 0.3 |
| Both generated logs are valid ocel and match the csv | passed | 6.9 |
| The generated logs load in pm4py from both perspectives | passed | 23.5 |
| Ocel timestamp keeps the instant (2024-01-01 00:30:00+02:00-2023-12-31T22:30:00Z) | passed | 0.0 |
| Ocel timestamp keeps the instant (2024-01-01 00:30:00-04:00-2024-01-01T04:30:00Z) | passed | 0.0 |
| Ocel timestamp keeps the instant (2024-01-01T00:30:00Z-2024-01-01T00:30:00Z) | passed | 0.0 |
| Ocel timestamp keeps the instant (2024-01-01 00:30:00-2024-01-01T00:30:00Z) | passed | 0.0 |
| The size estimate follows the label language | passed | 0.0 |
| The structural check refuses what the ocel schema refuses (attribute-without-value) | passed | 1.6 |
| The structural check refuses what the ocel schema refuses (qualifier-not-text) | passed | 1.7 |
| The structural check refuses what the ocel schema refuses (impossible-time) | passed | 1.9 |

### `tests/test_release.py` (4 of 4 passed)

What a release and a hosted deployment rely on.

| Test case | Result | Seconds |
|---|---|---:|
| The changelog opens with the version the code states | passed | 0.0 |
| The committed config fixes no port | passed | 0.0 |
| A release moves the branch the deployed app watches | passed | 0.0 |
| What streamlit cloud installs is listed | passed | 0.0 |

### `tests/test_review.py` (8 of 8 passed)

The remarks on unrealistic values, and the checks that stop a run.

| Test case | Result | Seconds |
|---|---|---:|
| The bundled scenarios draw no remark | passed | 0.0 |
| A procedure waiting for a later one is caught | passed | 0.0 |
| Rates that repeat a life event are caught | passed | 0.0 |
| Thin scenarios and long waits are caught | passed | 0.0 |
| Behaviour and background extremes are caught | passed | 0.0 |
| A small population is noted per scenario | passed | 0.0 |
| Check stops what cannot run | passed | 0.0 |
| A procedure waiting for one the scenario does not list stops a run | passed | 0.0 |

### `tests/test_score.py` (10 of 10 passed)

The scores of a journey-discovery method, worked out by hand.

| Test case | Result | Seconds |
|---|---|---:|
| Pair scores on a case worked out by hand | passed | 0.1 |
| A shared instance is found only when it is in two journeys | passed | 0.2 |
| A perfect and an empty answer | passed | 0.1 |
| A fixed gap starts a new journey after a quiet spell | passed | 0.0 |
| A membership given twice counts once | passed | 0.1 |
| An instance left out counts as a journey of its own | passed | 0.3 |
| Added journeys cannot collide with the answers own | passed | 0.0 |
| Case ids may be numbers | passed | 0.2 |
| Shared precision is the share of flagged instances that are shared | passed | 0.3 |
| A background request reused by one episode is a shared instance | passed | 0.2 |

### `tests/test_security.py` (20 of 20 passed)

What the security assessment (bandit) led to: safe XES attributes, a downloader that only talks to MITOS, and limits a loaded project cannot exceed.

| Test case | Result | Seconds |
|---|---|---:|
| Xml attributes are escaped and cleaned | passed | 0.0 |
| An xes log with awkward labels is well formed | passed | 4.8 |
| The journey log xes is well formed | passed | 0.0 |
| The downloader only fetches from the mitos api | passed | 0.0 |
| A procedure id cannot name a file outside the cache | passed | 0.0 |
| A download refuses a list with a strange id | passed | 0.0 |
| The bundled scenarios are within the limits | passed | 0.3 |
| Values that would run away stop a run (<lambda>-window) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-rate for 30-44) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-rate) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-chance) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-delay) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-background) | passed | 0.5 |
| Values that would run away stop a run (<lambda>-max_attempts) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-retry_probability) | passed | 0.3 |
| Values that would run away stop a run (<lambda>-evidence_depth) | passed | 0.2 |
| The downloader reads plain and gzipped answers (False-None) | passed | 0.0 |
| The downloader reads plain and gzipped answers (True-gzip) | passed | 0.0 |
| The downloader reads plain and gzipped answers (True-None) | passed | 0.0 |
| The downloader refuses an answer it cannot read | passed | 0.0 |
