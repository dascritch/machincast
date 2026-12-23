# 2. Components

| Component | Executable | Role |
| --- | --- | --- |
| Wrapper | `Machin` | Single command-line entry point for all the binaries, and following of the logs of the service. |
| Playing binary | `Machin_player` | Plays the events, writes the airplay and the log. Runs as a systemd service. |
| Indexing binary | `Machin_indexer` | Checks the sounds and indexes the directories of the banks. |
| Graphical interface | `Machin_interface` | Supervision, editing, simulation, control of the service. |
| Database maintenance | `Machin_maintenance-db` | Backs up, checks the schema and the roles, and optimises the production database ([#127](https://github.com/dascritch/machincast/issues/127)). |
| Export and reimport of the database | `Machin_backup-db`, `Machin_restore-db` | Backs up the production database; reimports a backup into a new, empty database ([#347](https://github.com/dascritch/machincast/issues/347)). |
| Purge of the database | `Machin_purge` | Erases from the production database what goes beyond the expiry duration ([#268](https://github.com/dascritch/machincast/issues/268)); every day at the time of `schedule.daily` with the service ([#455](https://github.com/dascritch/machincast/issues/455)). |
| Intranet server | `Machin_webserver` | Serves the intranet and its API, in HTTPS only, once switched on ([#524](https://github.com/dascritch/machincast/issues/524), [§ 13](13-intranet-et-api.md)). |
| State of the station | `Machin_status` | Says in one line, for a script, the state of the server, the name of the radio, the current event and the next one ([#518](https://github.com/dascritch/machincast/issues/518)). |

All the executables start with `Machin_`.
The binaries without a graphical interface are launched by convention through `Machin` (see [§ 7](7-wrapper.md)): it is not a technical constraint, but a way to have only one command to remember.

## Communication between components

- **Database**: PostgreSQL, accessed through a local Unix socket.
- **State of the playing binary** (running, current sound, progress, next sound): Unix socket exposed by `Machin_player`, read by the interface.
	The interface also sends its manual interruption requests there ([#104](https://github.com/dascritch/machincast/issues/104), [§ 4.9](4-ordonnancement.md#49-manual-interruption)).
- **Levels of the VU meter**: monitoring port of the audio output (PulseAudio or PipeWire).
	With the ALSA output, which exposes none, the VU meter does not work.
	It is accepted.
- **Control of the service**: systemd, through a polkit rule (see [§ 10](10-installation.md)).

## Crash reports

The log first: the messages of each binary go to its error output, which systemd collects for the service, and also, when `/var/log/machincast` exists and is writable, into `/var/log/machincast/<binary>.log`, preceded by their level ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.log`, `MACHINCAST_LOG_DIRECTORY` for the scenarios), created as 0660: the `machincast` group reads them.
Every binary launched by `machincast.cli.launch` is watched ([#342](https://github.com/dascritch/machincast/issues/342), `machincast.crash.watch`).
A crash leaves a timestamped file in `/var/log/machincast/crash-dump/` ([#381](https://github.com/dascritch/machincast/issues/381), `crash.DIRECTORY`), otherwise in `crash-dump/`, at the root of the code repository (`crash.REPOSITORY`), `<binary>-<start>-<pid>.txt` (`Machin_player-2026-11-09T14-03-12-4242.txt`, start in the time of the computer); if none is writable, in `/tmp/machincast/crash-dump/` (`crash.FALLBACK`), emptied when the computer restarts, and the `MACHINCAST_CRASH_DUMP` environment variable designates another one, that of the scenarios.
`crash-dump/` is not versioned.

- **Content**: the binary, its version, its pid, its options, its start and the time of the crash; the Python stack, chained causes included; the errors coming from elsewhere (`crash.external`): PostgreSQL (class, SQLSTATE, severity, message, detail, hint, context, schema, table, column, constraint, position), GLib and GStreamer (domain, code, message), the system (errno, file), a launched program (command, code, error output); the versions of Python, of MachinCast, of the system, of psycopg and libpq, of PyGObject and GStreamer, of PySide6 and Qt, for those that are loaded.
- **What each binary adds to it** (`crash.note`, `crash.provide`): `Machin_indexer`, the file being analysed, during the scan of the directories and the check of each sound; `Machin_interface`, its sound cards (on air and pre-listen, read again in the configuration file), the output of `wpctl status`, the displayed tab and the sound being pre-listened; `Machin_player`, its on-air sound card, the output of `wpctl status`, and the previous sound, the one on air and the 5 next ones announced, each with its event (and the one that lends it its name), its sequence, its bank, its artist and its title, its file (`Broadcast._note_for_crash`, at each start of a sound).
	All this stays in memory, for the report of an exception: nothing is written on the disk before the crash ([#413](https://github.com/dascritch/machincast/issues/413)).
- **Three kinds of crash**: an exception that goes up to `cli.launch`: the report is written at once, and the log reports it (`crash report written: <path>`); an exception that does not stop the binary, that of a thread or the one that a function called by Qt lets through, is not a crash: the log shows it, without a report; a fatal signal (SIGSEGV, SIGABRT, SIGBUS, SIGFPE, SIGILL), often in GStreamer or Qt: `faulthandler` writes the stack of each thread into the ongoing report, `.<binary>-<start>-<pid>.en-cours`, opened at start with only its header, never rewritten; a stop without a word (`kill -9`, out of memory, power cut): the ongoing report stays alone.
	A launch that ends erases its ongoing report.
	Those of the processes that no longer run are completed (`crash.finish_leftovers`): by `bin/Machin`, which no longer calls the binary through `exec`, as soon as it dies of a signal (code 129 to 159: `python -m machincast.crash <binary> [--config …]`, with the Python of the binary), otherwise at the next launch of the same binary ([#413](https://github.com/dascritch/machincast/issues/413)).
	The completion (`crash.completion`) adds the time of last write, the versions, and, for `Machin_player` and `Machin_interface`, their sound cards according to the configuration file and the output of `wpctl status`; then, for all, the last 40 lines of the systemd journal of this pid (`journalctl _PID=…`), which stand in for what was only in memory: the broadcasting notes there each sound on air, the indexing each file whose analysis it begins (`<path>: analysis…`), the interface the displayed tab (`tab shown: …`) and each pre-listen (`pre-listen: …`).
	A launch in a terminal does not write into the journal: these lines are then missing.
	The `signal` module is not used: it only runs between two Python instructions.
- **Link with the log**: the pid and the start time are those of the `start` line; the probable crash of the previous launch gives the path of its report (`runs.CRASH_WITH_REPORT`, `crash.report_of`, within 5 minutes).

## Language of the messages

Each component speaks the language of the session that launches it ([#360](https://github.com/dascritch/machincast/issues/360)): that of `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` then `LANG`, the first one filled in, like gettext.
MachinCast speaks English and French; another language, or `C`, gives English.
The language applies to the messages of the log, the help of the binaries and of the wrapper, `install.sh`, the screens of the interface and the texts of Qt, the documents they produce (audit document, exports, public page, simulation).
The broadcast service takes that of the system, which `localectl status` shows.

Do not depend on the language: the database, whose log ([§ 3.1](3-base-de-donnees.md#log)) keeps its texts in English, translated at display; the configuration; the state socket; the CSVs of the airplay and of the simulation, with fixed headers; the systemd units and the polkit rule, in English.
