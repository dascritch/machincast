# Development computer

[Development guide](README.md) › Development computer

**The development and test computer runs Ubuntu 26.04 LTS**, the target of MachinCast, with its version of GStreamer, 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)). The defects of GStreamer depend on its version: a test result, or a measurement, obtained on another version does not hold for the target. A scenario of `installation.feature` fails on a computer whose GStreamer is older. A test report, a ticket or a PR gives the version of Ubuntu and that of GStreamer of the computer (`gst-inspect-1.0 --version`).

A computer installed by `install.sh` is enough to run the tests: the account needs no particular PostgreSQL privilege, since it owns the test database and already takes on the four roles. The tests never create a PostgreSQL account and never grant a role.

In addition, install the development tools and the test dependencies ([#77](https://github.com/dascritch/machincast/issues/77)):

```bash
./install.sh --dev
```

`--dev` does everything the installation does, then adds the apt packages `bats`, `shellcheck`, `desktop-file-utils` (for `desktop-file-validate`, which checks the shortcut of the interface), `pipewire` and `wireplumber` (for the scenarios of the output lock, on a separate PipeWire, [#345](https://github.com/dascritch/machincast/issues/345); already present on a desktop Ubuntu) and installs the test dependencies into the venv (`pip install --constraint constraints.txt --editable ".[dev]"`: pytest, pytest-bdd, pytest-qt, ruff, mypy, coverage; `constraints.txt` pins their versions, [#438](https://github.com/dascritch/machincast/issues/438)). It can be run again, and `./install.sh --dev --simulation` shows what it will do. By hand, it is the equivalent of:

```bash
sudo apt install bats shellcheck desktop-file-utils pipewire wireplumber
.venv/bin/pip install --constraint constraints.txt --editable ".[dev]"
```

Two commands of the wrapper are then useful:

- **`Machin dev`** opens a new shell in the MachinCast directory, with the virtual environment activated, and the `(MachinCast dev)` prompt. The `.bashrc` of the account is read. `exit` leaves it and brings back the starting shell. A program cannot activate the venv of the shell that launched it: that is why a new shell opens.
- **`Machin dev-test`** runs all the checks, from the MachinCast directory, with the tools of the venv, without it being activated: `ruff check`, `ruff format --check` (both without cache), `mypy --strict`, `shellcheck`, `pytest` then `bats`. Each is run, even after a previous one failed. At the end, a summary gives the result of each tool (`réussi`, `échec (code N)` or `absent`). The exit code is 0 if all succeeded, 1 otherwise.
- **`Machin dev-test --scenarios NAME…`** runs the same checks for a ticket, but `pytest` only runs the scenarios of the named features, with those of style, translation catalogues and documentation, always run. A name designates a file of `tests/features`: `streams`, `streams.feature` or `tests/features/streams.feature`. `bats` only runs if one of the names is `wrapper`; otherwise, the summary says it is `non lancé`. An unknown feature stops everything before the first tool, with code 2. The Tab key suggests the names.
- **`Machin dev-test --coverage`**, alone or followed by `--scenarios NAME…` ([#438](https://github.com/dascritch/machincast/issues/438)), runs `pytest` under `coverage`, **subprocesses included**: the binaries that the scenarios launch (`Machin_player`, `Machin_indexer`…) are measured too (`patch = ["subprocess"]` and `parallel = true`, in `[tool.coverage.run]` of `pyproject.toml`). The measurements of a previous run are first erased; each process writes its file into `.coverage/`, not versioned, which `coverage combine` gathers. The summary adds `coverage combine` and `coverage report`: the percentage of each module of `src/machincast`, with the lines never executed. Coverage is only a measurement: no threshold makes `dev-test` fail. The scenarios that do not run (database unreachable, no audio output) leave their lines out of the measurement. Which tests to run, and when to run the full suite: [test rules](../regles/tests.md#which-tests-to-run).

Without `--dev`, these two commands remain available: a tool or the venv is then missing, and the message names what is missing and suggests `./install.sh --dev` (code 1 for `dev-test` when a tool is missing, 127 without venv).

## Development computer in an Ubuntu 26.04 container

([#1197](https://github.com/dascritch/machincast/issues/1197)) The repository provides `docker-compose.yml`, `docker/Dockerfile` and `docker/entrypoint.sh` to run the checks on the Ubuntu 26.04 LTS target from a non-Linux computer, with Docker Compose, for example OrbStack or Docker Desktop.

```bash
docker compose build
docker compose run --rm dev bin/Machin dev-test --scenarios interruption plugin_intranet
docker compose run --rm dev .venv/bin/pytest -q plugins/cartwall/tests
```

- The `machincast-dev:26.04` image installs the apt packages of `install.sh --dev` and of the full suite: GStreamer 1.28, PyGObject, PySide6, PostgreSQL, `bats`, `shellcheck`, PipeWire and WirePlumber.
- The repository is mounted in `/work`.
	The Linux virtual environment `/work/.venv` and the pip cache are two named Docker volumes (`machincast-venv` and `machincast-pip-cache`): the first run installs the Python dependencies with `constraints.txt`, the following ones reuse them.
	The venv is reinstalled when `pyproject.toml` or `constraints.txt` changes.
- The container entry point starts PostgreSQL 18, creates the `machincast_test` database, the roles `machincast_player`, `machincast_cast`, `machincast_indexer`, `machincast_interface` and `machincast_webserver`, and their `GRANT … WITH INHERIT FALSE, SET TRUE` to the container account.
	The database stays in the container: each `docker compose run --rm` starts from a fresh cluster.
- The container runs as `root`, without `systemd`; PostgreSQL is started by `pg_ctlcluster`.
	This container is for tests and development, not for installing the broadcast service.
- To keep the container running and chain several commands:

```bash
docker compose up -d
docker compose exec dev bin/Machin dev-test --scenarios interruption plugin_intranet
docker compose exec dev bash
```

`docker compose down -v` also removes the venv and pip cache volumes.

The tests can also be run one by one, from `Machin dev` or after activating the venv:

```bash
. .venv/bin/activate
pytest
bats tests/wrapper
```

The tests read `tests/configuration-test.toml`, which designates the test database `machincast_test`, that of the configuration model. They never touch the production database. If `database.test` has another name in `machincast.toml`, copy `tests/configuration-test.toml` into the MachinCast directory, change `database.test` in it, and designate this copy by the `MACHINCAST_CONFIG_TEST` variable:

```bash
cp tests/configuration-test.toml configuration-test-locale.toml   # then change database.test in it
MACHINCAST_CONFIG_TEST=configuration-test-locale.toml pytest
```

If PostgreSQL is unreachable, or if the account does not take on the four roles, the database scenarios are skipped, with the command to run.

Without `install.sh`, prepare the test database by hand with steps 2, 4 and 5 of [Installing by hand](../../../INSTALL.md#installing-by-hand), creating only the `machincast_test` database. The development commands are summed up in [AGENTS.md](../../../AGENTS.md), and the rules of the project in [doc/en/regles](../regles/developpement.md).

## Screenshots of the on-air guide

The [on-air guide](../utilisateur/README.md) shows the screens of the interface ([#128](https://github.com/dascritch/machincast/issues/128)). Its screenshots, in `doc/fr/captures` for the French guide and `doc/en/captures` for the English guide ([#766](https://github.com/dascritch/machincast/issues/766)), are redone with one command, only when preparing a release, unless the project lead expressly asks for it ([#208](https://github.com/dascritch/machincast/issues/208), [Publishing a version](release.md)):

```bash
Machin dev-screenshots                   # into doc/fr/captures and doc/en/captures
Machin dev-screenshots /tmp/essai        # into /tmp/essai/fr and /tmp/essai/en, to compare
```

- **Demonstration database**: the command empties the **test database** of the test configuration, fills it with a demonstration radio, « Radio Exemple », then opens the interface off screen, with no visible window, on Wednesday 21 October 2026 at 09:41:30. It never opens the production database, and its sound files are copies of a test file, in the temporary directory `machincast-demonstration`.
- **Two languages**: the command takes the screenshots in French, then in English, each language in its own process, since the language of MachinCast is set when it loads: it runs `tests/screenshots.py` again with `MACHINCAST_SCREENSHOTS_LANGUAGE`, which `tests/__init__.py` gives to `LANGUAGE` instead of the French of the scenarios. The demonstration has its English version, « Example Radio »: each text of the demonstration goes through `local()`, which takes its translation from `ENGLISH`. Its incidents are logged in English, as Machin player logs them, and the interface translates them when showing them.
- **Reproducible**: same data, same time, same style, same window size (1280 × 800): only a change of the screens changes the images.
- **KDE style**: the screenshots of the guide are those of a KDE desktop, with the light theme. `MACHINCAST_SCREENSHOTS_STYLE=desktop`, in a KDE session, draws them with the style of the desktop, and not with Fusion ([#728](https://github.com/dascritch/machincast/issues/728)); off screen, Qt also asks for `QT_QPA_PLATFORMTHEME=kde`. The same variable applies to the tour of the screens: `MACHINCAST_SCREENSHOTS_STYLE=desktop QT_QPA_PLATFORMTHEME=kde .venv/bin/python -m tests.legibility /tmp/cut.txt`.
- **List**: the screenshots are named in `SCREENSHOTS`, in `tests/screenshots.py`. An added screenshot must be cited by the on-air guide in each language, and an image of `doc/fr/captures` or of `doc/en/captures` must be a screenshot of the command; a text added to the demonstration has its translation in `ENGLISH`: the scenarios of `screenshots.feature` check it.
- **Sounds**: the sounds of the demonstration are stereo, copies of `tests/fichiers-sonores/sain.flac` passed to two channels; « Respiration », the one of the pre-listen, is `tests/fichiers-captures/DeepNoteTHX-soundtweet.mp3`, a stereo sound of 21 seconds, royalty-free, whose lows, mids and highs colour its waveform, the `spectrum_wave` plugin being enabled for the screenshots ([#872](https://github.com/dascritch/machincast/issues/872)).
- **Fonts**: the font of the clocks, DSEG7 Classic, comes with MachinCast (`src/machincast/fonts`, SIL OFL 1.1 licence, [#732](https://github.com/dascritch/machincast/issues/732)); the symbols (↺, ⇤, ⇥) and the emoji (🟩, ❌, ➕) need the Noto fonts of an Ubuntu desktop, `fonts-noto-core` and `fonts-noto-color-emoji`; without them, they show as empty squares on the screenshots.
- **Waiting**: each screen has one minute to fill, waveforms included; beyond, the command stops with an error, rather than delivering an incomplete screenshot.
- **Review** the images before delivering them: a screenshot is a screen as the user will see it, defects included.

## Measuring the hangs of GStreamer

Some defects of GStreamer, above all on AIFF, called for workarounds: decoding retried at start ([#280](https://github.com/dascritch/machincast/issues/280)), stuck channel replaced ([#281](https://github.com/dascritch/machincast/issues/281)), `playbin3` player ([#284](https://github.com/dascritch/machincast/issues/284)). Their frequency is measured outside the code of MachinCast, to be redone at each update of GStreamer, before writing or removing a workaround:

```bash
.venv/bin/python -m tests.gstreamer_measures                  # 1,000 attempts per pipeline and per format
.venv/bin/python -m tests.gstreamer_measures -n 200 -j 4      # four measurements at once, under load
.venv/bin/python -m tests.gstreamer_measures --synchronous --pipelines playbin playbin3 --formats aiff   # in real time
```

Each attempt decodes a file of `tests/fichiers-sonores`, through the pipeline of the check (`decodebin`), its variants (`queue ! decodebin`, `decodebin3`) or a player (`playbin`, `playbin3`). The summary gives the computer and the version of GStreamer, then a Markdown table of the attempts that were sound, stuck at start, stuck while running, in error, or that never return; then, for each pipeline, whether it returns on a file whose reading hangs (named pipe). The table can be copied as is into a ticket.

Measurements on Ubuntu 26.04 LTS, GStreamer 1.28.2 ([#284](https://github.com/dascritch/machincast/issues/284)), in AIFF, the other formats not hanging at start:

| Pipeline | Stuck at start | Remark | Decision |
| --- | --- | --- | --- |
| `decodebin` | 44 out of 1,000 | returns on a pipe | kept for the check, with its six attempts |
| `queue ! decodebin` | 0 out of 1,000 | stuck while running: 9 WAV, 1 M4A and 1 AIFF out of 1,000 | discarded |
| `decodebin3` | 0 out of 1,000 | does not return on a pipe | discarded |
| `playbin` | 62 out of 1,000; 36 out of 300 in real time | | replaced |
| `playbin3` | 0 out of 1,000; 0 out of 300 in real time | | player of the air and of the pre-listen |

In view of these measurements, **AIFF is no longer supported** ([#284](https://github.com/dascritch/machincast/issues/284)): indexing ignores it, the documentation no longer cites it among the formats, and the test suite no longer decodes it. `tests/fichiers-sonores/sain.aiff` only serves these measurements. The workarounds remain, for the AIFF files already in the database. If a version of GStreamer no longer hangs on AIFF, these measurements will show it: its return will go through a ticket.

### State of the reports

As of 27 October 2026, the defect is referenced in the tracker of MachinCast: [#236](https://github.com/dascritch/machincast/issues/236) (AIFF examples of the tests set aside under GStreamer 1.24), [#280](https://github.com/dascritch/machincast/issues/280) (decoding retried), [#281](https://github.com/dascritch/machincast/issues/281) (stuck channel replaced) and [#284](https://github.com/dascritch/machincast/issues/284) (measurements on 1.28 and switch to `playbin3`).

**No report of this precise defect**, an AIFF start stuck in `decodebin` or `playbin`, was found at GStreamer, at a distribution or in an application. The searches covered the GStreamer tracker, Launchpad (Ubuntu), Red Hat's Bugzilla (Fedora) and the repositories of GStreamer applications. The neighbouring reports:

- **Same family of defect, other elements**: the music player [Ferrous](https://github.com/Tiaxi/ferrous) (KDE, Rust and Qt 6) sees random stuck starts, under load, in `parsebin`, hence through `uridecodebin3` and `playbin3`, on MP3 files: 49 out of 3,600 attempts with GStreamer 1.24.2, 10 out of 600 with 1.28.8 ([Ferrous ticket 223](https://github.com/Tiaxi/ferrous/issues/223)). It works around them by restarting the track ([Ferrous PR 228](https://github.com/Tiaxi/ferrous/pull/228)). The fix of GStreamer is on the main branch ([commit 51cb58de](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/commit/51cb58deb133e1b7ffca69189377684d81666068), [MR !12700](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/12700)), and on the 1.28 branch after 1.28.8 ([commit 228f1734](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/commit/228f1734cd1f89039ef46706750e3e1af0629983), [MR !12716](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/12716)): Ubuntu 26.04, with 1.28.2, does not have it. Another race of `parsebin` and `decodebin3`, fixed for GStreamer 1.26 ([MR !7609](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/7609)), also affected Ubuntu 24.04 ([Ferrous PR 222](https://github.com/Tiaxi/ferrous/pull/222)). Our measurements do not hang `playbin3`: nothing shows that it is the same defect.
- **`aiffparse`, older**: `aiffparse` is among the « bad » plugins, those that GStreamer still considers little tested. Several of its defects were fixed in 2013, for gst-plugins-bad 1.1.4 ([release notes](https://gstreamer.freedesktop.org/releases/gst-plugins-bad/1.1.4.html): GNOME [705674](https://bugzilla.gnome.org/show_bug.cgi?id=705674) « aiffparse broken », [705675](https://bugzilla.gnome.org/show_bug.cgi?id=705675), [705993](https://bugzilla.gnome.org/show_bug.cgi?id=705993)). The SoundConverter converter reported the same year « AIFF and FLAC break GStreamer pipeline » ([Launchpad, bug 1121132](https://bugs.launchpad.net/soundconverter/+bug/1121132)). These defects are different: they did not hang one start in twenty-five.
- **Release notes of GStreamer 1.28.3 to 1.28.8**: none fixes `aiffparse`, nor a hang at the start of `decodebin` or `playbin`.

The defect remains to be reported to GStreamer, with `tests/gstreamer_measures.py` to reproduce it. A report opened since, at GStreamer or elsewhere, is added to this list.

## Measuring the rate of the on-air VU meter

After listening to the air on the pre-listen, the VU meter of the On air tab refreshed less often ([#627](https://github.com/dascritch/machincast/issues/627)). On the computer, with its configuration, the measurement opens the on-air monitor, then listens to the air on the pre-listen, like the pre-listen window does, stops it and starts again. For each phase, it gives the readings of the monitor per second (20 expected), the delay of a 50 ms Qt timer, the threads of the process, the PipeWire nodes of MachinCast and the state of the monitor; nothing plays on air. The control runs the same phases without listening to the air: a rate that drops anyway comes from the monitor alone. Under PipeWire, `--facon` only does one part of the listening: the `pw-link` links alone (`lien`), the second capture of the monitoring port alone (`mesure`), or, without a link, the pipeline that plays this port on the pre-listen (`relais`); the dropouts column reads the ERR column of `pw-top`, and the monitor does not reopen a slowed port:

```bash
.venv/bin/python -m tests.vu_measures                        # machincast.toml, 3 listenings, phases of 5 seconds
.venv/bin/python -m tests.vu_measures --config <file> --ecoutes 5 --duree 10
.venv/bin/python -m tests.vu_measures --temoin               # the same phases, without listening: the control
.venv/bin/python -m tests.vu_measures --facon lien          # a single part of the listening: lien, mesure or relais
```

## Measuring the list of audio devices

With GStreamer 1.28.2, that of Ubuntu 26.04, listing the audio devices sometimes killed the process ([#289](https://github.com/dascritch/machincast/issues/289)): the interface closed suddenly on opening the pre-listen or the audio preferences. The cause is in GStreamer:

- since 1.28.0, `gst_device_monitor_start()` starts the device providers in a thread, which announces the end with a `DEVICE_MONITOR_STARTED` message on the bus of the monitor;
- in 1.28.2, `gst_device_monitor_get_devices()` does not wait for this thread. The list read immediately is incomplete, and `gst_device_monitor_stop()` called during the start corrupts a GLib linked list when a provider could not start. The process then dies in `g_slist_delete_link`, on an `abort()` or a segmentation fault, or never returns;
- GStreamer 1.28.3 makes `gst_device_monitor_get_devices()` wait ([commit 85b37b18](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/commit/85b37b18ba4d8a215d9bf5220110401c134128f4), [MR !11554](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/11554), « devicemonitor: Wait for start thread to finish when listing devices »). The start thread interrupted by `stop()` keeps its defect, even in 1.28.8; it is no longer reached when the start is awaited.

`machincast.audio.appliances` therefore waited for the start message, at most 5 seconds (`MONITOR_STARTUP`), before reading and stopping the monitor. That was not enough: with PipeWire 1.6.2, stopping a monitor while outputs appear or disappear also kills the process, in a PipeWire thread ([#305](https://github.com/dascritch/machincast/issues/305)), as when the session is locked or when a screen carrying an HDMI output goes to sleep. Since [#305](https://github.com/dascritch/machincast/issues/305), the process keeps **a single monitor, never stopped**: the first list starts it and waits for the start message; the following ones read it. Before GStreamer 1.28, without this message, there is nothing to wait for. The measurement, outside the code of MachinCast, compares the ways of listing; `--switch` makes an output appear and disappear during the measurement, through `pactl`:

```bash
.venv/bin/python -m tests.device_measures                    # 20 processes of 50 lists, each way
.venv/bin/python -m tests.device_measures -n 40 --ways moniteur moniteur-attendu
.venv/bin/python -m tests.device_measures -n 20 -r 300 --switch   # outputs come and go
```

Measurements of 28 October 2026:

| Computer | Way | Processes killed |
| --- | --- | --- |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, no audio server | `moniteur`: started, read, stopped, as before [#289](https://github.com/dascritch/machincast/issues/289) | 8 out of 20, then 8 out of 40 |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, no audio server | `moniteur-attendu`: waits for the start, as since [#289](https://github.com/dascritch/machincast/issues/289) | 0 out of 40 |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, no audio server | `moniteur-sans-arret`, `moniteur-unique`, `sondage` | 0 out of 20 each |
| Ubuntu 26.04.1 LTS, GStreamer 1.28.2, PipeWire active (on-air computer) | `moniteur`, `moniteur-attendu` | 0 out of 40 each |
| Ubuntu 24.04 LTS, GStreamer 1.24.2, no audio server | `moniteur`, `moniteur-attendu` | 0 out of 20 each |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, PipeWire 1.6.2 and WirePlumber, 300 lists per process, `--switch` | `moniteur` | 6 out of 20 |
| same | `moniteur-attendu`, as from [#289](https://github.com/dascritch/machincast/issues/289) to [#305](https://github.com/dascritch/machincast/issues/305) | 5 out of 20 |
| same | `moniteur-unique`: a single monitor, never stopped, as since [#305](https://github.com/dascritch/machincast/issues/305) | 0 out of 20 |
| same | `sondage` | 1 out of 20 |
| same, without `--switch` | `moniteur-attendu`, `moniteur-unique` | 0 out of 20 each |

With PipeWire active, on the on-air computer, no process fell as long as the outputs do not change. When they come and go, the stop of the monitor falls in a PipeWire thread (`libgstpipewire.so`, `libpipewire-module-protocol-native.so`, `libpipewire-module-metadata.so`), like the crash of the interface of 26 October 2026 noted in [#305](https://github.com/dascritch/machincast/issues/305). The monitor kept open follows these changes, and its list is up to date.

**Reproducing on a computer without an audio session**, like the Ubuntu 26.04 development root: install `pipewire`, `wireplumber`, `pipewire-pulse` and `pulseaudio-utils`, then, in `dbus-run-session`, launch `pipewire`, `wireplumber` and `pipewire-pulse` with an `XDG_RUNTIME_DIR` of one's own, and create a null output (`pactl load-module module-null-sink sink_name=antenne`). The scenario « La liste des périphériques du poste, en boucle, ne fait jamais tomber son processus » (`tests/features/device_list.feature`) replays it at each run of the tests.
