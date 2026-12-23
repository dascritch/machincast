# 7. Machin wrapper

Bash script `Machin` ([#6](https://github.com/dascritch/machincast/issues/6)):

```
Machin [--config FILE] BINARY [OPTIONS…]
Machin logs [journalctl OPTIONS…]
Machin [--config FILE] tasks
Machin dev | dev-test [--scenarios NAME…] | dev-screenshots [DIRECTORY]
Machin -h | --help | --binaries
```

- `Machin BINARY` calls `Machin_BINARY` (`player`, `indexer`, `interface`, `maintenance-db`, `backup-db`, `restore-db`, `purge`, `grant-read`, `status`, `webserver` or `prepare`; English names since [#356](https://github.com/dascritch/machincast/issues/356), without compatibility with `lecture` nor `indexation`, nor with `intranet`, which became `webserver` since [#654](https://github.com/dascritch/machincast/issues/654)) passing it all the options that follow, intact, and ends with its exit code.
	The binary is looked for first in the venv of the project (`.venv`, next to the `bin/` directory of the wrapper, even called through a symbolic link), then in the `PATH`: the wrapper thus prepares the environment, without any need to activate the venv.
- `--config FILE` (or `--config=FILE`), placed before the binary, is passed to it, notably for the tests.
	Placed after the binary, it is passed as is.
- `-h` shows a minimal two-line help, `--help` the full help.
	The help of a binary is obtained with `Machin BINARY --help`.
- `Machin logs` follows live the journal of the playing service, `machincast.service` (`journalctl --unit=machincast.service --follow`).
	The options that follow are passed to `journalctl`, for example `--since "1 hour ago"`.
	The journal of a system service is only readable by the `adm` (to which the first account created at the installation of Ubuntu belongs) and `systemd-journal` groups: the account that uses MachinCast must be able to read it, so `install.sh` adds it to the `systemd-journal` group, which gives the reading of the journal without the administration privileges of `adm` (see [§ 10](10-installation.md)).
- `Machin tasks` ([#455](https://github.com/dascritch/machincast/issues/455)) runs the due regular tasks, one after the other; the `machincast-tasks.timer` timer of the service runs it every quarter of an hour (see [§ 10](10-installation.md)).
	Today, the daily task: `python -m machincast.schedule claim`, with the configuration; code 0, `Machin purge` then `Machin indexer --full-audit`, the purge in failure stopping the task; code 1, nothing.
	Other tasks can be added to it, and the periodicity of the timer can change, without touching the systemd units.
	It takes no argument; `--config FILE`, placed before, is passed to each task.
- `--binaries` lists the binaries, one per line; the completion uses it.
- Development computer ([#77](https://github.com/dascritch/machincast/issues/77)): `Machin dev` opens an interactive subshell in the MachinCast directory, which reads the `.bashrc` of the account, activates the venv, sets `MACHINCAST_DEV=1` and prefixes the prompt with `(MachinCast dev)`; `exit` leaves it, with its code.
	`Machin dev-test` runs, in the MachinCast directory, with the venv at the head of the `PATH` and `VIRTUAL_ENV` set, `ruff check --no-cache .`, `ruff format --no-cache --check .`, `mypy --strict src/`, `shellcheck -x` on the bash scripts, `pytest` then `bats tests/wrapper`.
	It runs them all, even after a failure, then shows a summary per tool.
	Without cache, ruff does not keep the verdict of a file whose import order depends on another.
	A missing tool counts as a failure, with a message that suggests `./install.sh --dev`.
	`Machin dev` takes no argument.
	`Machin dev-test --scenarios NAME…` ([#408](https://github.com/dascritch/machincast/issues/408)) keeps ruff, mypy and shellcheck, but only gives pytest the modules of the named features, preceded by those of `base`, `language`, `documentation` and `guide`, always run, each only once; a name is that of a file of `tests/features`, with or without `.feature` and its directory, and its module is the `tests/test_*.py` that calls `scenarios("<name>.feature")`. bats is only run if one of the names is `wrapper`; otherwise the summary says it is not run.
	`Machin dev-screenshots [DIRECTORY]` ([#128](https://github.com/dascritch/machincast/issues/128)) redoes the screenshots of the on-air guide in each of its languages ([#766](https://github.com/dascritch/machincast/issues/766)), in `doc/fr/captures` and `doc/en/captures`, or in the `fr` and `en` subdirectories of the given directory: `tests/screenshots.py`, run by the Python of the venv from the MachinCast directory, fills the test database with a demonstration in the language of the screenshots, opens the interface off screen at a fixed time, and saves each screen as PNG; it refuses `--config`, and never opens the production database.
- Exit codes: that of the binary, of `journalctl` or of the subshell of `dev`; for `tasks`, 0 if nothing was due or if everything succeeded, the code 3 of the indexer (an audit already running) included, otherwise that of the first failed task, or of `machincast.schedule` (2 without a state directory); 1 for `dev-test` if a tool failed or is missing; 2 for an incorrect call of the wrapper (unknown binary or option, `--config` without a file, argument given to `dev` or to `tasks`, to `dev-test` other than `--scenarios`, `--scenarios` without a name or with an unknown feature, more than one to `dev-screenshots`, `--config` with `dev-screenshots`); 127 if the binary, `journalctl` or the venv is not found.

- `Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372), `machincast.prepare`) is the first-steps preparation of a new installation: a graphical application independent of the interface, which writes into `machincast.toml` (`created_files`) and, for the scenarios that have banks, into the production database.
	Its assistant has three pages: the language of the services (`service.language`), the name of the radio (`metadata.public_text`, required), then the usage scenario.
	A scenario that has banks adds a fourth page, the directories of its banks, one per bank, which must all exist.
	It then creates, in the production database and with the role of the interface, its random banks, each on its directory, then the events of the scenario, their elements in the order and with the repetitions of the scenario: a permanent background programming that chains the banks, or, for syndication, events of feeds and fallbacks.
	The directories are only noted: no file is read or touched there.
	A directory chosen in a home directory (`machincast.access.personal_home`), which the broadcast service never reads, is flagged under the list, with the banks concerned: the assistant offers to place it elsewhere, for example in the home directory of the sounds, or to let `install.sh --service` move it there with the agreement of the administrator (`machincast.personal`).
	This flag does not block: `Machin prepare` never moves a sound ([#96](https://github.com/dascritch/machincast/issues/96)).
	After the scenario page, the assistant shows, in this order, those that the scenario needs: its options, the addresses of its feeds, the directories of its banks, then, for every scenario except « Skip the installation », the plugins that the scenario does not preselect and that are not already enabled (one box each, unticked), and the sound outputs.
	The sound outputs are the sound cards block of the preferences (`machincast.interface.sound_cards`): the output type, the on-air and pre-listen cards, each with its « Test » button; they are written in `audio.output`, `audio.device` and `audio.preview`.
	The air can be on the virtual output when a chosen plugin allows it (`virtual_output`), like the streaming of the « Webradio ».
	The « Minimal configuration » creates the « Music » bank and the « Background programming » event that plays it.
	The « Radio with a music thread » and the « Webradio » offer the same banks, random, normalised to −5 LUFS with a peak at −1 dBFS (setting of the bank of the `loudness_normalization` plugin), silences removed, from 1 to 15 minutes: « Station identifier » (without repetition, from 2 seconds to 1 minute), « Music heavy rotation », « Music normal rotation » and « Music rare rotation ».
	Only the station identifier and the heavy rotation ask for a directory; the other two banks fill up later.
	The « Background programming » event chains the typical rotation of [#119](https://github.com/dascritch/machincast/issues/119): station identifier, heavy, normal, heavy, rare.
	An options page precedes the directories: the night thread, from 22:30 to 6:30 every day, with its own « Music night rotation » bank (unticked by default), and the regular station ID (ticked by default): without it, the `timely_station_id` plugin is not enabled; with it, `machincast.toml` has `[plugins.timely_station_id] bank` on the bank of the identifiers, and the background programming, like the night thread, has the regular station ID.
	The « Radio syndication or transmitter modulation » enables `feed`, `loudness_normalization`, `public_title` and `timely_station_id`.
	A feeds page asks for the address of each, with its protocol (`http://`…).
	It creates three events: the background programming « Antenna feed », whose only element is the stream of the first feed; the fallback event « Fallback feed when the first feed is lost », with the stream of the second feed; the fallback event « Fallback music when the second feed is lost », with the « Music » bank and the regular station ID.
	Each event designates the next one as a fallback when a stream of its list is lost (`stream_fallback_event`).
	Its banks « Music » and « Station identifier » (without repetition, from 2 seconds to 1 minute) are normalised to −23 LUFS, peak at −1 dBFS, silences removed, and ask for their directory.
	The « Sound system for a venue » creates the banks « Musical mood », « Music to try » and « Announcements » (without repetition), and the « Ambiance » background programming: one announcement, two musical moods, one music to try, then two musical moods.
	The database is reached before `machincast.toml` is written: if it cannot be reached, nothing is written, the exit code is 1, and the installer runs `Machin prepare` again.
	A scenario (`machincast.prepare.scenarios.Scenario`) has a key, a name, a description, the plugins it preselects, its banks and its background programming; they are described in a Python file, which the installer edits by hand, and which the assistant reads.
	The six scenarios are « Skip the installation » (which writes nothing), « Minimal configuration », « Radio with a music thread », « Webradio », « Sound system for a venue » and « Radio syndication or transmitter modulation ».
	`plugins.enabled` keeps the plugins already enabled, then receives those of the scenario, without duplicates.
	On a new installation (no bank, event, sequence or sound), a resume page follows the language: the `machincast.toml` file and the backup of the database (`machincast.prepare.recovery`).
	The resuming resets the schema, restores the backup (`machincast.backup.restore`) and installs the file keeping the `[database]` of the computer.
	A page lists the bank directories whose active sounds are missing on the disk, without moving anything: no sound file is touched ([#96](https://github.com/dascritch/machincast/issues/96)).
	`Machin prepare --reset` empties the database and `machincast.toml` (except `[database]`), after the password of the installer if the service is installed.
	`Machin prepare --test` runs through the questions without writing anything, neither the database nor `machincast.toml`: it only says what would be created, and the resuming is played dry (the file is read, the backup is not restored).
	`--test` does not go with `--reset`.
	Without a graphical display, the exit code is 1.
- `Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127), `machincast.maintenance`) maintains the production database, with the account that owns the database, without taking on a role: backup through `pg_dump --format=plain --no-owner`, in text SQL ([#922](https://github.com/dascritch/machincast/issues/922)), into a dated file of the backups directory, as `0600`, since it keeps the hashes of the passwords of the intranet ([#553](https://github.com/dascritch/machincast/issues/553)) (`backup.directory`, the home directory of the account by default, [#347](https://github.com/dascritch/machincast/issues/347); or `--backups`), which stops everything if it fails; missing migrations, then check that each role can be taken on (`pg_has_role(…, 'SET')`), a missing role being reported with the commands that authorise it; `VACUUM (ANALYZE)`.
	`--keep-open` keeps the terminal open once the maintenance is finished: the program reads the standard input until its end (closing of the terminal, `Ctrl-D`) or `Ctrl-C`, without reacting to Enter.
	Code 0 if everything is done, 1 otherwise.
	No backup is erased.
	The maintenance erases nothing from the database: that is the role of `Machin purge`.
- `Machin backup-db` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) does only the backup of the maintenance, `maintenance.back_up`, in the backups directory or that of `--backups`; code 0 if it is done, 1 otherwise.
- `Machin restore-db FILE` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) reimports a backup into the production database, with the account that owns the database, after three checks, which refuse it with code 1, without modifying anything:
	a present file, in text SQL, whose script creates the tables `_yoyo_migration`, `sounds` and `events` (`backup.recorded_migrations`), whether it was edited or not;
	no migration unknown to this version among those of the register of the backup, read in the `COPY` of this table: otherwise, a more recent version of MachinCast;
	an empty production database, without a relation in its `public` schema: a database is never overwritten.
	Then the script is replayed, translated line by line, by `psql --single-transaction --set=ON_ERROR_STOP=1`: a failure leaves the database empty; the objects go back to the account, with the privileges given to the MachinCast roles, which must exist on the server.
	A backup from before the renaming of Machin intranet as Machin webserver ([#654](https://github.com/dascritch/machincast/issues/654)) gives its privileges to `machincast_intranet`: only its privilege lines (`GRANT`, `REVOKE`, `ALTER DEFAULT PRIVILEGES`) go to `machincast_webserver` (`backup.Translation`, `admin_queries.FORMER_ROLES`), never the data of its `COPY`s.
	The migrations missing from an older backup are then applied (`maintenance.update_schema`).
	Code 0 if everything is done, 1 otherwise.
- `Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268), `machincast.purge`) erases from the production database, with the account that owns the database, without taking on a role, what precedes the limit: the time of the launch minus `database.retention` days.
	The plays of the airplay whose last row precedes it, a play straddling it staying whole; the rows of the log; the sounds, banks, sequences and events whose `deleted_at` precedes it; the sounds in the `missing` state whose `missing_at` precedes it; the skipped sessions of a day that precedes it ([#273](https://github.com/dascritch/machincast/issues/273)), without counting them in the summary.
	A single transaction, which also writes its summary in the log (`purge`), announced on the standard output: « purge of database machincast, beyond 60 days (before 2026-10-21 12:00): 412 plays of the airplay, 37 lines of the log, 2 sounds, 1 bank, 0 sequence, 1 event erased ».
	No file nor directory is touched.
	Code 0 if the purge is done, 1 if the database is unreachable or refuses, nothing being then erased.
- `Machin grant-read` ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.access`) gives the account of the broadcast service (`machincast.service.ACCOUNT`, `machincast`) the reading of the given paths, or, without a path, of the directories of the active banks and of the files added outside these directories, of the production database (`machincast_interface` role): through `setfacl`, `u:machincast:x` on the parent directories it does not cross, `u:machincast:rX` on the path, recursive with the default ACL `d:u:machincast:rX` for a directory.
	The permissions are computed like the kernel (`machincast.access.blocking`): owner, group and others of the mode, POSIX ACL (`system.posix_acl_access`), named entry of the account, groups of the account, mask.
	It refuses any change in a sensitive tree (`machincast.access.sensitive_tree`): a home directory (`personal_home`: `/home`, except `/home/machincast`, `/root`, that of any human account, links resolved) or a system tree (`SYSTEM_TREES`: `/etc`, `/bin`, `/sbin`, `/usr`, `/media`, `/mnt`, `/boot`…, and `/` itself); nothing is then changed.
	The home directory of the sounds, `/opt`, `/srv` and `/var` can receive a record library (`LIBRARY_TREES`): their root never changes and must already be crossable, and the system directories of `/var` (`VAR_SYSTEM`: `lib`, `log`, `cache`, `spool`…) stay sensitive; below, the reading is given.
	A directory of another account, elsewhere, is reported with the `sudo setfacl` command of an administrator.
	Code 0 when the service reads everything, 1 otherwise or without an account of the service.
	`--keep-open`, for the terminal that the interface opens.
	Nothing else changes: neither owner, nor permissions of the group and of the others, nor content ([#96](https://github.com/dascritch/machincast/issues/96)).
- `Machin banner` ([#517](https://github.com/dascritch/machincast/issues/517)) shows the banner of MachinCast: the logo in ASCII, its diamond in orange.
	On its right, on the first line, the version number; then, with the answers of `Machin status summary` ([#518](https://github.com/dascritch/machincast/issues/518)): the radio and the server (« Radio FMR · service »), « Machin player: running » or « stopped » and, when it broadcasts, « Now: … » and « Next: … », the current event and the next one.
	Without the `Machin_status` binary, only the version number is on the right, and the state of the service, read from its unit, is written under the logo.
	The colours only come on a terminal, never with `NO_COLOR`; `install.sh --service` installs `/etc/profile.d/machincast.sh` (`machincast.installation profile`), which runs it at each new interactive shell on a terminal, and `--remove-service` removes it.
	The same script puts, in bash, the state of Machin player at the head of the prompt ([#707](https://github.com/dascritch/machincast/issues/707)): « [ON AIR] » if it plays, « [stopped] » otherwise, brackets included in bright bold white on a red background, without colour with `NO_COLOR`.
	It is read again before each prompt (`PROMPT_COMMAND`, a single call to `systemctl show`) and does not change the rest of the prompt, which the `~/.bashrc` of the account sets after it; without the installed unit, the prompt stays that of the account.
- `Machin status` ([#518](https://github.com/dascritch/machincast/issues/518), `machincast.status`) answers with a line on the standard output, for a script, a status bar or a supervision.
	`Machin status`, alone, or `Machin status player`, says the state of Machin player: « running » when a broadcasting runs, under any account, « stopped » otherwise; a simulation is not a broadcasting.
	The exit code is 0 if it runs, 1 otherwise.
	`Machin status summary` ([#517](https://github.com/dascritch/machincast/issues/517)) gives, for the banner, a « key, tab, value » line per answer: `server`, `radio`, `player` and, when Machin player broadcasts, `now` and `next`; the unreachable database only removes these last two.
	`Machin status server` says « service » when the broadcast service is installed, « test » otherwise.
	`Machin status radio` gives the name of the radio, `metadata.public_text`.
	`Machin status event --now`, or `Machin status event` alone, and `Machin status event --next` give the current event and the next one, « {start} → {end}: {private name} », at the times of the computer in the `HH:MM` format.
	A permanent background programming has neither start nor end: the start time is the one at which it took the air, when the event before ended, and the end time the one at which it will be interrupted, by the start of the next one ([#518](https://github.com/dascritch/machincast/issues/518)).
	They are looked for in the week before and the week after; « `--:--` » says the one that is not there.
	The events come from the grid of the production database, read with the `machincast_interface` role: a skipped session is skipped, but an event advanced or ended by hand, which only the playing service knows, is not.
	Without an event, nothing is written and the exit code is 1; 3 if the database is unreachable; 2 for an incorrect call.

Bash completion (`bash-completion/Machin`): binaries, `logs`, `dev` and `dev-test`, `--scenarios` after `dev-test` then the features of `tests/features` and `wrapper`, options of the wrapper, files after `--config`, options of a binary read in its help, common options of `journalctl` after `logs`.

The wrapper is not copied into the venv: in development, it is called through `bin/Machin`.
`install.sh` installs the wrapper and the completion for the whole system (see [§ 10](10-installation.md)).
