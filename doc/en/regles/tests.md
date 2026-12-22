# Rules — Tests

To read before writing or running a test.

## Tools

| Part | Tool |
| --- | --- |
| Python binaries (playing, indexing) | pytest + pytest-bdd (Gherkin scenarios) |
| Graphical interface | pytest-qt |
| `Machin` wrapper | bats |

The Gherkin scenarios are written in French (`# language: fr`).

## Test computer

- The test suite runs on **Ubuntu 26.04 LTS**, the target, with its version of GStreamer, 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)): the defects of GStreamer change from one version to another, and a result obtained on another version does not hold for the target.
	The scenario « GStreamer et ses greffons sont au moins dans la version vérifiée », of `installation.feature`, fails on an older computer.
- A test or measurement report (ticket, PR, comment) gives the version of Ubuntu and that of GStreamer of the computer.
- The scenarios marked `@release` (pytest marker `release`) do not run with `pytest` nor `bin/Machin dev-test`: slow or with a separate server, they are run before each version, through `pytest -m release`, and after an update of GStreamer or of libsoup ([#278](https://github.com/dascritch/machincast/issues/278), [#208](https://github.com/dascritch/machincast/issues/208), [TROUBLESHOOTING.md](../../../TROUBLESHOOTING.md#scenarios-to-run-before-a-release)).
- A defect of GStreamer is measured outside the code of MachinCast, with `python -m tests.gstreamer_measures` ([development computer](../developpement/poste.md#measuring-the-hangs-of-gstreamer)), before writing or removing a workaround.

## Test categories

The modules of `tests/` are sorted by family, and three folders gather those that the CI does not run ([`tests/README.md`](../../../tests/README.md), which also lists the known failures).

- `integration_ci/`: run by the CI at each push of a PR (job `decodage` of [`tests-ci.yml`](../../../.github/workflows/tests-ci.yml)), on the GitHub runner, without a sound card (decoding and in-memory integration tests, including simulated engine broadcasting, [#772](https://github.com/dascritch/machincast/issues/772)).
- `contrat/`: run by the CI at each push of a PR (job `contrat` of [`tests-ci.yml`](../../../.github/workflows/tests-ci.yml)): one contract suite for each adapter of a port, PostgreSQL included, started by Testcontainers (scheduler, sound, and airplay repositories, [#772](https://github.com/dascritch/machincast/issues/772), [#773](https://github.com/dascritch/machincast/issues/773)).
- `interface/`, `lecture/`, `indexation/`, `intranet/`, `plugins/` and `socle/`: run by the full suite, started on demand through the manual trigger of the CI, and on a computer.
- `poste/` and `long/`: outside the CI, on a development computer.
- `release/`: `pytest -m release`, at the release candidate.

A module that needs a sound card, or that lasts more than one minute, does not go into `integration_ci/`.

Each job of the CI publishes a report of the tests in JUnit format ([#846](https://github.com/dascritch/machincast/issues/846)).
On the PR, a « Report · <job> » check gives the number of tests passed, failed and skipped.
For the `decodage` and `contrat` jobs, it annotates each test, by its title, at its file and its line; a failing test carries its message there.
The full suite, thousands of tests, only annotates its failures.
The summary of the run, Summary page of GitHub Actions, lists each test, grouped by file, with its result and its duration.
Pytest writes the `xunit1` format for this (`-o junit_family=xunit1`): its default, `xunit2`, loses the file and the line of each test.
A pytest-bdd scenario is located there in its `.feature` file, at the line of its title, and not in `pytest_bdd/scenario.py` where pytest-bdd generates its function: `tests/conftest.py` corrects this location at collection ([`tests/junit_location.py`](../../../tests/junit_location.py)).
The XML files, one per run of pytest or bats, can be downloaded in the artifacts of the run, `rapports-<job>`.
A new run of pytest or bats in the CI writes its report in `rapports/` (`--junitxml`, `--report-formatter junit`), which [`test_ci_reports.py`](../../../tests/integration_ci/test_ci_reports.py) checks.

## Which tests to run

What runs depends on the moment ([#408](https://github.com/dascritch/machincast/issues/408)): the full suite lasts several minutes, and most of its scenarios are out of the reach of a ticket.

**For each ticket**, `bin/Machin dev-test --scenarios <features…>`:

- always, `ruff check`, `ruff format --check`, `mypy --strict` and `shellcheck`, on the whole repository, then the scenarios of the style (`base.feature`), of the translation catalogues (`language.feature`) and of the documentation (`documentation.feature`, `guide.feature`), which a ticket can break without touching them;
- the features of the ticket, and those that use the modules it modifies: each name designates a file of `tests/features` (`streams`, `streams.feature` or `tests/features/streams.feature`), hence its `tests/test_*.py` module, the one whose `scenarios(…)` loads it, alone or with others ([#715](https://github.com/dascritch/machincast/issues/715));
- `wrapper` in addition, to run `bats tests/wrapper`, if the wrapper, `bin/i18n.bash`, the completion, `install.sh` or the configuration changes; without it, bats is not run and the summary says so.

The PR says which features ran, and why those.
The PR of a ticket, towards `preprod`, never runs the full suite; that of a release candidate, from `preprod` to `qualif`, always runs it ([Branches](developpement.md#branches), [#480](https://github.com/dascritch/machincast/issues/480)).

**Every 10 closed tickets, and at each release candidate**, a « Tests, code review and performance » ticket: full `bin/Machin dev-test` under Ubuntu 26.04, the `@release` scenarios (`pytest -m release`), a review of the quality of the code (duplicates, dead code, respect of these rules) and a measurement of the performance (duration of the suite, launch, load of `Machin player`).
The tickets are counted since the previous ticket of this kind; this ticket is created at the closing of the tenth, and before starting the [preparation of a version](../developpement/release.md).
The failures it finds become tickets, or fixes in its own when they are small.

## Test database

- The tests read `tests/configuration-test.toml`, or the file designated by the `MACHINCAST_CONFIG_TEST` environment variable ([#5](https://github.com/dascritch/machincast/issues/5)).
- The tests **never** use the production database, only the test database.
	A configuration whose `database.test` equals `database.production` is refused at loading, and `tests/database_fixtures.py` stops the session if it meets this case.
- A scenario that needs the database asks for the `empty_database` fixture (`tests/conftest.py`): migrated database, empty tables, identifiers reset to 1. The schema is recreated once per session, then only purged ([#280](https://github.com/dascritch/machincast/issues/280)): yoyo only runs again if a migration is missing, after a scenario that rolled some back, and the tables are emptied by `DELETE`, in the order of `tests.database_fixtures.PURGE_ORDER`, ten times faster than a `TRUNCATE`.
	A table added to `machincast.database.TABLES` is added there too: a scenario of `schema.feature` checks it.
- The schema of the test database is applied by the same yoyo migrations as the production one (see [base-de-donnees.md](base-de-donnees.md)).
- The tests never create a PostgreSQL account and never grant a role ([PR #72](https://github.com/dascritch/machincast/pull/72)).
	The account that runs them must already take on the four roles of MachinCast (`WITH INHERIT FALSE, SET TRUE`), as after `install.sh`, without any particular privilege on the server.
	Otherwise, `empty_database` skips the database scenarios, giving the `postgres` command to run (`AGENTS.md`).
	A superuser account takes on the roles without authorisation: the database scenarios pass, but the one of `roles.feature` that checks the authorisations of the account fails, explaining why and giving the commands to run.
- An expected order never depends on the collation of the test database, which follows the language of the computer: in `C.UTF-8`, « Élodie » comes after « Les Gaufres »; in French, before ([#134](https://github.com/dascritch/machincast/issues/134)).
	A list sorted in the database does not compare, in a scenario, names that start with an accented letter, or that only differ by capitals.
	To check, a test configuration can designate a database created with a French collation: `CREATE DATABASE … TEMPLATE template0 LOCALE_PROVIDER icu ICU_LOCALE 'fr-FR' LOCALE 'C.UTF-8'`, then `MACHINCAST_CONFIG_TEST`.
- Between two tests, the tables are **purged** (`DELETE`, then the sequences of the identifiers reset to 1).
	Each test recreates the entries it needs, in the test function or class.
	No test depends on the data of another.

## Sound files

- The test sound files are versioned in `tests/fichiers-sonores/`: one second of sine wave in mono, the smallest useful size (5 seconds at most), one sound file per format of the spec, raw AAC (`sain.aac`) included (review of [PR #65](https://github.com/dascritch/machincast/pull/65)).
	The `sain.*` files have no tag; the `tags.*` files carry `tests.sounds.TEST_TAGS` ([#8](https://github.com/dascritch/machincast/issues/8)).
	`sain.aiff` only serves the measurements of `tests.gstreamer_measures`: AIFF is not supported, and the test suite does not decode it ([#284](https://github.com/dascritch/machincast/issues/284)).
- The steps shared by several features (files, sounds in the database, run of the indexer) are in `tests/indexing_steps.py`, loaded as a plugin by `tests/conftest.py`.
- A scenario copies one into its temporary directory (`tests.sounds.sample_copy`), then can truncate or corrupt it deterministically; the repository is never modified.
- To regenerate them, with the GStreamer encoders: `python -m tests.sounds`.

## Randomness and time

- Every random draw goes through a `random.Random` received as a parameter, created by `machincast.randomness.create_randomness(seed)`: same seed, same draws.
- The current time goes through a `machincast.clock.Clock` received as a parameter: `SystemClock` in production, `FixedClock` in the tests, which the test moves forward with `advance()`.
	Times always have a time zone.
- A scenario of [`tests/features/base.feature`](../../../tests/features/base.feature) refuses, in `src/`, any direct call to `datetime.now()`, `time.time()` or to the `random` module outside these two modules.

## Wrapper

- The bats tests are in `tests/wrapper` and are run with `bats tests/wrapper` (bats ≥ 1.5).
- Every sort or text comparison in a test sets the locale to `C` (`LC_ALL=C sort`): the tests give the same result in French, in English or in `C` ([#79](https://github.com/dascritch/machincast/issues/79)).
- They copy the wrapper into a dummy project whose venv only contains stubs of the binaries, and put a stub of `journalctl` at the head of the `PATH` (`tests/wrapper/aide_test.bash`): they never launch the broadcasting nor read the system journal.
- The tests that need the real binaries are skipped if the venv of the repository (`.venv`) does not exist.
- `tests/wrapper/dev.bats` checks `Machin dev` and `Machin dev-test` with stubs of the tools, which note their calls; `Machin dev` receives its commands there on the standard input, with a temporary `HOME` ([#77](https://github.com/dascritch/machincast/issues/77)).
- `tests/screenshots.py` ([#128](https://github.com/dascritch/machincast/issues/128)) is the tool of `Machin dev-screenshots`, not a test: it fills the test database with a demonstration and captures the interface off screen.
	`screenshots.feature` checks that it produces one image per screenshot, in each language, and that `doc/fr/captures`, `doc/en/captures` and the on-air guide of their language have them all, and only them.
- `tests/legibility.py` ([#978](https://github.com/dascritch/machincast/issues/978)) is the tool of `legibility.feature`, not a test: it opens each screen on the same demonstration, with all the plugins, and measures the place of each text; it lasts less than a minute per language.
- Coverage: `Machin dev-test --coverage`, subprocesses included ([#438](https://github.com/dascritch/machincast/issues/438), [development computer](../developpement/poste.md)).
- All the checks at once: `Machin dev-test`, which runs ruff without cache (a cache can hide a badly sorted import when a module is created afterwards); those of a ticket: `Machin dev-test --scenarios …` ([Which tests to run](#which-tests-to-run)).

## Configuration

The tests use their own configuration file, passed through the configuration parameter of the wrapper or of the binary, never `machincast.toml`.
A binary launched without `--config` would read the `machincast.toml` of the repository, hence the production database: no test launches a binary without `--config`.
The scenarios of the default file call `machincast.cli.launch` replacing `machincast.configuration.PROJECT_DIRECTORY` by a temporary directory ([#76](https://github.com/dascritch/machincast/issues/76)).

`tests/configuration-test.toml` names as production database a database that does not exist, different from that of the `machincast.exemple.toml` model: a scenario of `base.feature` checks it.
A scenario that launches a binary with a valid configuration gives it a PostgreSQL socket that does not exist: the binary can reach no database, and above all not the production database that this configuration names.
The scenarios that need the database call the Python functions with a connection to the test database.

## Graphical interface

- The screens open with pytest-qt (`qtbot` fixture), off the screen of the computer: `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen` before any creation of a Qt application ([#23](https://github.com/dascritch/machincast/issues/23)).
	No window opens during the tests, even on a computer with a display.
- `QTest` can only type ASCII: a step that types text inserts the accented letters directly into the field (`insert`), like an input method.
- A wait is done through `qtbot.waitUntil`, with a timeout: never `sleep`.
	The « bientôt » steps of a scenario thus wait for a state published by the socket.
- A wait waits for a signal, not for the end of a delay ([#280](https://github.com/dascritch/machincast/issues/280)): an ignored request on the socket shows in the log of the binary (`caplog`), a named pipe closes when the check gives up the decoding.
	Only the absence of an event (« reste », « toujours », « aucun ») is checked after a short fixed delay.
	A scenario only lasts the time of what it checks: a simulation of a few minutes is enough to show that no file is touched.
- A window is released at the end of its scenario: pytest-qt closes it and asks for its deletion (`deleteLater`), which the `interface` fixture does at once (`QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)`).
	Without it, the windows of the scenarios that wait for nothing pile up, and the first scenario that waits deletes them all, at the expense of its timeout ([#262](https://github.com/dascritch/machincast/issues/262)).
	A widget of the interface without a tab nor a window belongs to the window, hidden, so as not to outlive it.
- The dialog windows of the cards (`machincast.interface.dialogs`) are replaced by the `interface` fixture (`tests/interface_steps.py`): it gives the answers of the scenario and notes each question asked.
	The real windows are checked separately (`dialogs.feature`): a timer clicks there as soon as the modal window is open, and closes it if the step fails.
	The standard buttons of Qt are found there by their role, since the tests do not load the `qtbase_fr` translation.
- A drop from the file browser is simulated by sending to the area of the list (`viewport()`) the events `QDragEnterEvent`, `QDragMoveEvent` then `QDropEvent`, with Shift held down: the proposed action is then the move, which the screen must change into a copy.
	The dropped files are created in the temporary directory of the scenario, noted « …/ » in the scenarios; a real drag with the mouse cannot be simulated off screen.
- The test of a stream from the interface is checked on the local stream server (`tests/stream.py`): it counts its open connections, and a « stingy » stream only sends half a second of sound, less than what the test expects.
	The timeout of the test is shortened by replacing `stream_trial.DELAY`.
	A step function never starts with `test`: pytest would take it for a test.
- The steps shared by several screens are plugins loaded by `tests/conftest.py`, split by domain ([#444](https://github.com/dascritch/machincast/issues/444)): `tests/interface_steps.py` (`interface` fixture, window, cards, starting databases), `menu_steps.py` (menu bar, questions asked), `list_steps.py` (lists), `tab_steps.py` (tabs), `airplay_steps.py` (history of the plays), `player_socket_steps.py` (imaginary Machin player on the state socket) and `indexer_launch_steps.py` (imitated Machin indexer).
	Those of a screen are in its test file.
	A step that serves two test files moves into the plugin of its domain, without copy; a step file does not exceed 1,500 lines (a scenario of `base.feature` checks it).
- A test never waits for a fixed duration: `tests/waiting.py` gives `settle` (lets the application process its pending events, then waits for a condition if one is given) and `quiet` (waits for the absence of an event, saying which).
	`qtbot.wait` and `time.sleep` are only called in a polling loop or in `waiting.py`: a scenario of `base.feature` checks it ([#444](https://github.com/dascritch/machincast/issues/444)).
	A fixture that several files use, like `origin_palette`, is in `tests/conftest.py`.
	A variable that a module of the interface keeps for the session (`global`, like the disabled pre-listen of `display` or the preferences of `preferences`), which the window sets when it opens, is named in `SESSION_STATE` of `tests/conftest.py`, whose `session_state` fixture resets it after each scenario: otherwise a scenario leaves it to the following ones, and their result depends on the order of the files ([#346](https://github.com/dascritch/machincast/issues/346)).
	A scenario of `base.feature` checks that none is missing.
- The scenarios that need `setfacl` (`acl`) or PipeWire are skipped without them: install `acl`, `pipewire-bin`, `pipewire` and `wireplumber` to play them (`install.sh --dev`).
	Those of the failures of the virtual card (`virtual_card_failures.feature`) imitate pw-cli and run everywhere.
- The state socket of a scenario is a real server of the playing binary (`machincast.player.state.StateSocket`), opened in the temporary directory of the scenario, which publishes the states there like the broadcasting.
- A scenario that launches the `Machin_interface` binary gives it a configuration whose PostgreSQL socket does not exist: it stops with code 1, without a window, since the process inherits `QT_QPA_PLATFORM=offscreen`.
	The error window is checked by calling `main` in the process of the tests, with its `exec` method replaced: no modal window waits for a click.

## Audio

The tests of the playing binary use no real sound output: the test configuration chooses the dummy output, `dummy` (GStreamer element `fakesink`), or the simulation mode, which opens no output ([#21](https://github.com/dascritch/machincast/issues/21)).
`machincast.audio.play_test_sound` checks that a sound goes through an output to the end.
