# Commands and messages

[Administration guide](README.md) › Commands and messages

- [Launching the programs: Machin](#launching-the-programs-machin)
- [Graphical interface: Machin interface](#graphical-interface-machin-interface)
- [Database maintenance: Machin maintenance-db](#database-maintenance-machin-maintenance-db)
- [Database export and reimport: Machin backup-db, Machin restore-db](#database-export-and-reimport-machin-backup-db-machin-restore-db)
- [Database purge: Machin purge](#database-purge-machin-purge)
- [Regular tasks: Machin tasks](#regular-tasks-machin-tasks)
- [Reading by the broadcast service: Machin grant-read](#reading-by-the-broadcast-service-machin-grant-read)
- [Station state: Machin status](#station-state-machin-status)
- [Intranet server: Machin webserver](#intranet-server-machin-webserver)
- [First steps of an installation: Machin prepare](#first-steps-of-an-installation-machin-prepare)
- [Banner: Machin banner](#banner-machin-banner)
- [Following the journal: Machin logs](#following-the-journal-machin-logs)
- [Messages and exit codes](#messages-and-exit-codes)
- [Starts and ends in the log](#starts-and-ends-in-the-log)
- [Crash reports](#crash-reports)

## Launching the programs: Machin

All the MachinCast programs are launched by a single command, `Machin`, installed by `install.sh` for the whole system. It is used from any directory, without activating a Python environment.

```bash
Machin indexer                     # launches Machin_indexer
Machin indexer --full-audit     # the options that follow the program are passed to it
Machin --help                         # full help
```

| Command | Role |
| --- | --- |
| `Machin player` | Broadcast of the air, normally launched as a service ([Broadcast service](../../../INSTALL.md#broadcast-service)). |
| `Machin indexer` | Recording of the files put in the directories of the banks, checking of the sound files and update of the database. |
| `Machin interface` | [Graphical interface](#graphical-interface-machin-interface) for supervision and programming: the air, the grid, the [lists](../utilisateur/listes.md#lists) and the cards, the simulation, the airplay and the incidents ([on-air guide](../utilisateur/README.md)). |
| `Machin maintenance-db` | [Maintenance of the production database](#database-maintenance-machin-maintenance-db): backup, check of the schema and the roles, optimisation. |
| `Machin backup-db` | [Export of the production database](#database-export-and-reimport-machin-backup-db-machin-restore-db): a dated backup, without changing anything. |
| `Machin restore-db FILE` | [Reimport of a backup](#database-export-and-reimport-machin-backup-db-machin-restore-db) into a new, empty database. |
| `Machin purge` | [Purge of the production database](#database-purge-machin-purge): erases what is past the expiry duration, never a file. |
| `Machin grant-read` | [Reading of the sounds by the broadcast service](#reading-by-the-broadcast-service-machin-grant-read), which runs under its own account. |
| `Machin status` | [Station state](#station-state-machin-status) in one line, for a script: Machin player, server, radio, current and next event. |
| `Machin webserver` | [Intranet server](#intranet-server-machin-webserver) and its API, for the other computers of the radio, over HTTPS only; off by default. |
| `Machin prepare` | [First steps](#first-steps-of-an-installation-machin-prepare): the first settings of a new installation, in graphical windows. |
| `Machin banner` | [MachinCast banner](#banner-machin-banner), with on its right the version and the state of the station. |
| `Machin logs` | Live following of the journal of the broadcast service. |
| `Machin tasks` | [Regular tasks](#regular-tasks-machin-tasks): what is due, launched every quarter of an hour by the service's timer. |

**Options of `Machin`**, placed before the name of the program:

| Option | Effect |
| --- | --- |
| `--config FILE` or `--config=FILE` | Configuration file to pass to the program, instead of `machincast.toml` (see [Configuration](configuration.md#configuration)). Placed after the name of the program, the option is passed to it as is, with the same effect. |
| `-h` | Minimal help, in two lines. |
| `--help` | Full help: programs, options, examples and exit codes. It also shows the path of the `machincast.toml` read by default. |
| `--binaries` | List of the programs, one per line. The completion uses it. |

**Options common to each program**, placed after its name:

| Option | Effect |
| --- | --- |
| `-h`, `--help` | Help of the program, for instance `Machin indexer --help`. |
| `--version` | Version of MachinCast, for instance `Machin_indexer (MachinCast) 0.9.4`. |
| `--config FILE` | Configuration file to read. |

**Completion.** In a bash terminal, the Tab key completes the names of the programs and `logs`, the options of `Machin`, the files after `--config`, the options of each program (read from its help) and the common options of `journalctl` after `logs`. It needs the `bash-completion` package, which `install.sh` installs. Without installation, `source bash-completion/Machin` loads it into the current terminal.

## Graphical interface: Machin interface

`Machin interface` opens the graphical interface of the on-air team; its use is described in the [on-air guide](../utilisateur/README.md), which its **Help → Documentation** menu opens in the web browser.

- **Database**: it connects to the production database (`database.production`), with the `machincast_interface` role ([Rights of each program in the database](configuration.md#rights-of-each-program-in-the-database)). Without a database, it opens an error window, « MachinCast: database unreachable », which leads to [When something goes wrong](../../../INSTALL.md#when-something-goes-wrong) and gives the PostgreSQL error in its details; when it closes, `Machin interface` stops with code 1. The message `database unreachable` (or `database error`, for an account without rights) is also shown on the error output. Without a graphical display, in an SSH session for instance, only this message is shown.
- **Same account and same configuration as the broadcast**: the On air tab follows the broadcast through its state socket, which, with the broadcast service, only the accounts of the `machincast` group open, and, without it, only the account that broadcasts ([State of the broadcast for the interface](diffusion.md#state-of-the-broadcast-for-the-interface)). The **Broadcast** menu controls the broadcast service, with the authentication of the service's polkit rule ([Broadcast service](../../../INSTALL.md#broadcast-service)), or, without a service, a trial broadcast launched in a terminal.
- **Settings**: **File → Interface preferences…** and **File → Broadcast service settings…** write to `machincast.toml` ([what sets what](configuration.md#sections-and-pages-of-the-interface)), which keeps its comments and its other settings; Machin prepare writes `service.language`, `metadata.public_text`, `plugins.enabled`, `audio.output`, `audio.device` and `audio.preview`. A file that cannot be written leaves the settings as they are, and the status bar says why. A new application icon (`interface.icon`, [#111](https://github.com/dascritch/machincast/issues/111)) also rewrites the `machincast.desktop` shortcuts already installed, in `~/.local/share/applications` and on the desktop, without creating any; the image itself is neither copied nor modified.
- **Your installation**: **Help → Your installation…** opens the team's document ([#451](https://github.com/dascritch/machincast/issues/451)) in the first text editor present among `kate`, `kwrite`, `gnome-text-editor`, `gedit`, `mousepad`, `xed`, `pluma` and `featherpad`; otherwise in the application the desktop associates with text files (`xdg-mime query default text/plain`), launched by `gio launch` (`libglib2.0-bin` package), never in that of `.md` files, often a viewer ([#491](https://github.com/dascritch/machincast/issues/491)). To impose another, associate it with text files: `xdg-mime default org.kde.kate.desktop text/plain`.
- **Indexing**: the **Maintenance** menu launches `Machin indexer --window`, with the configuration of the interface, in its own program ([Indexing: Machin indexer](indexation.md)).
- **Simulation**: the Simulation tab launches `Machin player --simulation`, with the configuration of the interface, its files in a temporary directory (`--directory`, `--temporary`) erased when the tab closes ([Simulating the broadcast](diffusion.md#simulating-the-broadcast)).

## Database maintenance: Machin maintenance-db

`Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127)) maintains the production database (`database.production`), in three steps, in order:

1. **Backup**: `pg_dump` copies the database into a new dated file, `<database>-<YYYY-MM-DDTHH-MM-SS>.sql`, in text SQL ([#922](https://github.com/dascritch/machincast/issues/922)): `psql` replays it, and a human can edit it before importing it again. It is written to the backup directory, `backup.directory`, the account's home directory by default ([#347](https://github.com/dascritch/machincast/issues/347)), or to that of `--backups`, created if needed. No backup is erased: old ones are deleted by hand. **A failed backup stops the maintenance**, without changing anything.
2. **Schema**: the missing migrations are applied, as `install.sh` does. A database that had received the fifteen old migrations, merged since into the single schema, keeps its data, and the maintenance announces it; a database left at an old intermediate migration is left as it is, with `schema impossible to update: …`, after its backup ([#314](https://github.com/dascritch/machincast/issues/314), [Updating](../../../INSTALL.md#updating)). Then each of the four MachinCast roles must be assumable by the account. A missing or unauthorised role is reported, with the two commands an administrator runs to authorise it.
3. **Optimisation**: `VACUUM (ANALYZE)` recovers the space of erased rows and updates the statistics that guide PostgreSQL. The broadcast can go on meanwhile.

The account that launches it must be that of MachinCast, owner of the database: it needs no particular right on the server. It is also launched from the interface, **Maintenance → Database maintenance…** menu. The interface first asks for confirmation, giving the directory where the backup will be saved (the backup directory of its configuration), which the « Choose the location… » button can change. It then opens it in a terminal window, with the configuration of the interface and this directory (`--backups`); the window stays open at the end, until it is closed.

```bash
Machin maintenance-db
Machin maintenance-db --backups /srv/sauvegardes/machincast
```

| Option | Effect |
| --- | --- |
| `--backups DIRECTORY` | Backup directory, instead of `backup.directory`. |
| `--keep-open` | Once the maintenance is finished, keeps the terminal open until it is closed (or `Ctrl-D`, `Ctrl-C`); Enter does nothing there. The interface uses it, so that the report stays readable. |

It ends with `maintenance finished` (code 0), or with `maintenance finished, with anomalies` (code 1) when a role is missing. An unreachable database, an impossible backup or a schema impossible to update also give code 1.

**Restoring a backup.** It is made by the `pg_dump` of the server's version, `/usr/lib/postgresql/<version>/bin/pg_dump` ([#384](https://github.com/dascritch/machincast/issues/384)), otherwise by that of the `PATH`: the `pg_dump` of the `PATH` is the most recent installed, and its backup would not replay on an older server. On a new computer, `./install.sh` offers to reimport it into the database it creates; by hand, `Machin restore-db` ([Export and reimport](#database-export-and-reimport-machin-backup-db-machin-restore-db)). To only look at it, it is replayed with `psql`, into a new database, to compare before replacing anything:

```bash
sudo -u postgres createdb --owner="$(id -un)" machincast_restauree
psql --dbname=machincast_restauree --single-transaction --set=ON_ERROR_STOP=1 --file=$HOME/machincast-2026-10-22T08-30-00.sql
```

## Database export and reimport: Machin backup-db, Machin restore-db

To start again quickly after a failure, on this computer or on another ([#347](https://github.com/dascritch/machincast/issues/347)):

1. **Export**: `Machin backup-db` backs up the production database, like the first step of the maintenance, without changing anything else: `pg_dump` of the server's version, in text SQL, into a new dated file, `<database>-<YYYY-MM-DDTHH-MM-SS>.sql`, of the backup directory (`backup.directory`, the account's home directory by default; `--backups DIRECTORY` for another). The interface also launches it, without a terminal, **Maintenance → Export the database…** menu; the status bar says where the backup is saved, or why it could not be. The directory is set in **File → Broadcast service settings…**, **Backup** page, which also copies `machincast.toml`, under a dated name, where it is chosen, such as a USB key.
2. **Reimport**: on the new computer, `./install.sh` creates the production database, then offers to reimport a backup ([Reimporting a backup](../../../INSTALL.md#reimporting-a-backup)). By hand, into an empty database:

```bash
Machin backup-db
Machin backup-db --backups /media/cle/radio
Machin restore-db /media/cle/radio/machincast-2026-11-17T10-00-00.sql
```

`Machin restore-db FILE` first checks the backup, and refuses:

- a file not found, or that is not a MachinCast backup: the MachinCast tables and the register of its migrations are missing from its script (an old `.dump` backup, in the PostgreSQL custom format, is no longer read);
- a backup of a newer version of MachinCast, some of whose migrations are unknown to the installed one: `… comes from a newer version of MachinCast (unknown migrations: …): update MachinCast first`;
- a production database that is not empty: **a database is never overwritten**. To start again from a backup on a computer already installed, the database is first deleted, after a last backup (`sudo -u postgres dropdb machincast`, with the name of `database.production`); `./install.sh` recreates it, then offers the reimport.

Then `psql` replays it in a single transaction: a failure leaves the database empty. A backup from before the renaming of Machin intranet into Machin webserver ([#654](https://github.com/dascritch/machincast/issues/654)) is reimported too: its rights, given to the former `machincast_intranet` role, go to `machincast_webserver`, and its data stay as they are. Its tables come back to the account that reimports it, with the rights of the MachinCast roles, which `./install.sh` has created on the server. A backup of an older version finally receives the migrations it lacks. Code 0 if everything is done, 1 otherwise; `Machin backup-db` likewise. The sound files are not in the backup: they are copied separately, to the same paths.

## Database purge: Machin purge

`Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268)) erases from the production database (`database.production`) what is past the **expiry duration**, `database.retention`, 60 days by default, counted from the time of the launch:

- the airplay plays finished before this limit; a play started before and finished after stays whole;
- the rows of the log from before this limit;
- the sounds, banks, sequences and events [deleted from the interface](../utilisateur/listes.md#deleting-an-element) for longer: they can no longer be restored;
- the sounds whose file the indexing found missing (`missing` state) for longer;
- the [skipped sessions](../utilisateur/grille.md#calendar) from before this limit ([#273](https://github.com/dascritch/machincast/issues/273)), which no longer serve any purpose; the report does not count them.

The more recent plays of an erased sound keep its location, its artist and its title, copied at the time of the play. **Only rows of the database are erased**: no sound file, no directory ([Sound files are never modified](configuration.md#sound-files-are-never-modified)). A file still present in the directory of a bank is indexed again, as a new sound. Everything is erased at once, or nothing: an error leaves the database as it is.

```bash
Machin purge
```

It says, and writes to the database log, `purge` row, what it has erased, for instance:

```text
2026-12-20T12:00:03+01:00 purge of database machincast, beyond 60 days (before 21/10/2026 12:00): 412 airplay plays, 37 log rows, 2 sounds, 1 bank, 0 sequences, 1 event erased
```

Code 0 when the purge is done; 1 if the database is unreachable, or on a database error: nothing is then erased. Like the maintenance, it is launched with the MachinCast account, owner of the database, which erases without assuming a role.

**The duration** is set in `machincast.toml` ([Configuration](configuration.md#expiry-duration)), or in the interface, **File → Interface preferences…**, **Database** page. **With the broadcast service** (`./install.sh --service`), a systemd timer launches it every day at the hour of `schedule.daily`, 10:00 by default, set in **File → Broadcast service settings…**, **Tasks** page, then the full audit ([Broadcast service](../../../INSTALL.md#broadcast-service), [#455](https://github.com/dascritch/machincast/issues/455)); its messages are read with `journalctl --unit=machincast-tasks.service`. Without a service, or with `--no-timers`, it is launched by hand.

## Regular tasks: Machin tasks

`Machin tasks` ([#455](https://github.com/dascritch/machincast/issues/455)) launches the regular tasks that are due, and nothing else. **With the broadcast service** (`./install.sh --service`, unless `--no-timers`), the systemd timer `machincast-tasks.timer` launches it every quarter of an hour, under the MachinCast account ([Broadcast service](../../../INSTALL.md#broadcast-service)). Today, one task:

- **the daily task**, once a day from the hour of `schedule.daily`, 10:00 by default, set in **File → Broadcast service settings…**, **Tasks** page: `Machin purge`, then `Machin indexer --full-audit`. It replaces the noon purge. `python -m machincast.schedule claim` says whether it is due, and notes its run in the service's state directory, `/var/lib/machincast-tasks`: a missed task, computer off, runs at the quarter of an hour that follows its start; a failed task is not retried before the next day.

What each run does is in the wrapper, not in the systemd unit: a task can be added there, or the timer change its period, without touching the other. `Machin tasks` takes no argument, except `--config FILE` before `tasks`, passed to each task. It is normally launched by its unit, which gives it its state directory; by hand, without it, it exits with code 2.

Code 0 when nothing was due, or everything that was succeeded: a full audit already running, launched from the interface, is not a failure; otherwise, that of the first failed task, which stops the daily task (a failed purge is not followed by the audit); 127 without the MachinCast venv. Its messages are read with `journalctl --unit=machincast-tasks.service`.

## Reading by the broadcast service: Machin grant-read

The broadcast service runs under its own account, `machincast` ([#381](https://github.com/dascritch/machincast/issues/381), [Broadcast service](../../../INSTALL.md#broadcast-service)): it only reads the sounds if the computer's rights allow it. It **never** reads a home directory, and MachinCast never changes the rights of a home directory, nor of a system tree (`/etc`, `/bin`, `/sbin`, `/usr`, `/boot`, `/media`, `/mnt`…): the sounds are put in `/home/machincast`, which it already reads. A library can also be below `/home/machincast`, `/opt`, `/srv` or `/var`, provided their root can already be crossed: `Machin grant-read` never changes it, nor the system directories of `/var` (`lib`, `log`, `cache`, `spool`…). For these directories, and any other outside the sensitive trees, `Machin grant-read` gives it the reading:

```bash
Machin grant-read                          # the bank directories and the added files of the production database
Machin grant-read /data/sonores/jingles    # only these paths
```

For each path, it gives the `machincast` account, through ACLs (`setfacl`, `acl` package):

- the **crossing** (`x`) of the parent directories that lack it, without the right to list their content;
- the **reading** (`r`, and `x` for directories) of the path, of everything it contains, and, through the default ACL of a directory, of the files that will be added to it.

Nothing else changes: neither the owner, nor the rights of its group or of the others, nor the content or the date of any file ([Sound files are never modified](configuration.md#sound-files-are-never-modified)). `ls -l` then shows a `+` after the rights, and `getfacl` details them. A path already readable is only announced. A change that would touch a sensitive tree is **refused**, and nothing is changed:

```text
/home/radio/sons: refused, it is in /home/radio, where MachinCast never changes any right
put the sound files in /home/machincast, which the broadcast service reads
```

`setfacl` only changes what belongs to the account that runs it. A directory of another account is reported, with the command an administrator runs, for instance:

```text
/data/partage: machincast cannot cross it, and it belongs to another account
an administrator can run: sudo setfacl --modify=u:machincast:x /data/partage
```

Code 0 when the service reads everything; 1 otherwise, or without a `machincast` account: the service is not installed, and `Machin player` reads with the account that launches it. From the interface, **Maintenance → Give the broadcast service the right to read the sound files…** launches it in a terminal, on the database of the interface; adding a directory to a bank, or files, always accepts what the service already reads, refuses what it does not read in a home directory, checks that the service reads the others, and otherwise offers to let it read them. During the broadcast, a file the service does not read is not played: the database log says so as a warning, `unreadable file`, with its path.

## Station state: Machin status

`Machin status` ([#518](https://github.com/dascritch/machincast/issues/518)) answers with one line on the standard output, for a script, a status bar or a monitoring. It only reads: the configuration, the running programs and the grid of the production database.

| Command | Answer | Code |
| --- | --- | --- |
| `Machin status`, or `Machin status player` | `running` when Machin player broadcasts, under any account, broadcast service or launched by hand; `stopped` otherwise. A simulation is not a broadcast. | 0 if it broadcasts, 1 otherwise |
| `Machin status server` | `service` when the broadcast service is installed, `test` otherwise. | 0 |
| `Machin status radio` | The name of the radio, `metadata.public_text` of the configuration. | 0 |
| `Machin status event`, or `Machin status event --now` | The current event, `09:00 → 11:00 : Morning show`: its hours, in those of the computer, and its private name. | 0; 1 without an event, without writing anything; 3 if the database is unreachable |
| `Machin status event --next` | The next event, in the same format. | Likewise |
| `Machin status summary` | All these answers, one line `key`, tab, `value` each: `server`, `radio`, `player` and, when Machin player broadcasts, `now` and `next`. It is what [`Machin banner`](#banner-machin-banner) reads. An unreachable database only removes `now` and `next`. | 0 |

A permanent background programming has neither start nor end: `Machin status event` gives the hour it took the air, at the end of the previous event, and the one when it will be interrupted, at the start of the next one, for instance `10:00 → 12:00 : Background programming`. These hours are looked for in the week before and the week after; `--:--` stands for the one not found there. The events are those of the grid: a skipped session is skipped here too, but an event moved forward or ended by hand from the air, which only Machin player knows, is not. An incorrect call, such as `Machin status event --soon`, returns code 2.

```bash
Machin status && echo "on air: $(Machin status event)"
```

## Intranet server: Machin webserver

`Machin webserver` ([#538](https://github.com/dascritch/machincast/issues/538)) serves the intranet and its API to the other computers of the network, **in HTTPS only**. It is **switched off by default**: as long as the `[intranet]` section of `machincast.toml` does not have `enabled = true`, it refuses to start and says so, code 4. It also needs its plugins, to tick in the **Plugins** page of the service settings ([#999](https://github.com/dascritch/machincast/issues/999)): **API**, without which it refuses to start, code 4 too, and **Web space**, without which it only opens the login and the API, with no page. The simplest is to switch it on in the interface, **File → Broadcast service settings…**, **Intranet** page, which also gives the port, the delay to validate a connection at the desk, and the address to give to the other computers.

- **With the broadcast service** (`./install.sh --service`), the `machincast-webserver.service` unit starts with the computer, under its own account, `machincast-webserver`, outside the group of the service: it reads neither the sounds, nor the PipeWire of the service, nor its logs, and only writes in `/var/lib/machincast-webserver` ([#549](https://github.com/dascritch/machincast/issues/549)); the **Intranet** page restarts or stops it, which asks for the password of an administrator, their own for an administrator, and says under the box whether the server really runs; if systemctl refuses, or if Machin webserver stops at once, a warning says so, with its exit code and the last line of its journal ([#558](https://github.com/dascritch/machincast/issues/558)). Its journal: `journalctl -u machincast-webserver`.
- **Without the service**, in test mode, the **Intranet** page launches `Machin webserver` in a terminal, under your account and without the partitioning of the service ([Security](securite.md#test-mode-without-the-service)), on the configuration of the interface, and stops it when it is switched off; a new setting launches it again ([#544](https://github.com/dascritch/machincast/issues/544)), and so does one of its plugins ticked or unticked ([#999](https://github.com/dascritch/machincast/issues/999)). If it stops on an error, its terminal stays open on the reason. It can also be launched by hand, in a terminal, and stopped with <kbd>Ctrl</kbd>+<kbd>C</kbd>.
- **Certificate**: without a certificate given (`intranet.certificate` and `intranet.key`, for instance those of the certificate authority of the radio), Machin webserver generates a self-signed one, in the name of the computer and of each of its IP addresses, and makes it again when an address changes. The browser of another computer warns at the first connection: the fingerprint of the certificate, which the journal gives at startup (`intranet on https://10.0.0.12:8443/, certificate 9B:21:…`), must be the one it shows.
- **Address**: without an internal domain name, even with DHCP, the intranet is reached by the IP address of the computer on the local network, such as `https://10.0.0.12:8443/`. A fixed address, reserved in the DHCP, avoids having to give it again.
- **Connection** ([#539](https://github.com/dascritch/machincast/issues/539)): from another computer, open the address of the intranet, then type the name and the password of an account of the **API** tab. The studio then sees, above the tabs of the interface, an orange banner naming the account, the address and the browser of the remote computer. **Accept** shows a **6-digit code** to give them, by phone for instance; this code is typed on the remote computer, within the set delay (30 minutes by default), and no code is tried before ([#547](https://github.com/dascritch/machincast/issues/547)). **Refuse**, in the banner, closes the door. The banner also tells the wrong codes already typed: several may be someone trying to guess the code. Five wrong codes from an account, or from an address, mean a quarter of an hour wait, and an account only has two connections waiting for validation at a time ([#547](https://github.com/dascritch/machincast/issues/547)). A validated session lasts `intranet.session` hours, 12 by default; **Disconnect** closes it earlier. The **Intranet** page of the service settings sets the **First connection** of a browser ([#600](https://github.com/dascritch/machincast/issues/600)): with a code, as above, by default; at the desk only, **Accept** is enough; or without validation, impossible in production. A validated browser is remembered, and then only goes through the **Second factor** ([#601](https://github.com/dascritch/machincast/issues/601)): none, by default; the code of the authenticator app of the account, set in the **API** tab; or the desk, at each connection.
- **Sessions**: the **API** tab shows, under the accounts, the sessions of the chosen account, and invalidates one. **➕ New API session…** generates one for a tool that reads the API: its token is given in the `Authorization: Bearer …` header, and is shown only once.
- **Home** ([#541](https://github.com/dascritch/machincast/issues/541)): once connected, the intranet shows, under a banner with the name of the radio and the state of the broadcast, the live air: the time, the public text, the current event and the next one, the current sound and the next one, side by side, with their durations and their countdowns in `HH:MM:SS` ([#579](https://github.com/dascritch/machincast/issues/579)), and the last sounds broadcast. The page reloads by itself every 5 seconds.
- **Calendar and documentation** ([#542](https://github.com/dascritch/machincast/issues/542)): the **Calendar** page shows a week as an hour grid, like the calendar of the interface ([#580](https://github.com/dascritch/machincast/issues/580)), its days starting at the hour of `grid.day_start`, midnight by default ([#787](https://github.com/dascritch/machincast/issues/787)), with the previous and the next one, a single day on a narrow screen, with « Previous day » and « Next day », « Whole week » stacking them, and at full width by clicking the name of a day ([#887](https://github.com/dascritch/machincast/issues/887)) ([#758](https://github.com/dascritch/machincast/issues/758)), even the shows covered by a special, faded and struck through; each block only tells the name of the show, and **Show the hours and the priorities** adds its hours and its priority ([#717](https://github.com/dascritch/machincast/issues/717)); **Documentation** leads to the on-air guide and to the specification of the intranet, at the installed version.
- **API** ([#540](https://github.com/dascritch/machincast/issues/540)): the same sessions read the API, under `/api/v1`, in JSON: `live` (the air: current sound, 5 next, 5 last, previous, current and next events), `calendar` (the calendar, in JSON or in hCalendar HTML with `?format=html`), `incidents`, and the lists and cards `events`, `sequences`, `banks` and `sounds`. For instance, with the token of a session generated in the **API** tab: `curl --cacert certificate.pem -H "Authorization: Bearer <token>" https://10.0.0.12:8443/api/v1/live`.
- The firewall of the computer, if there is one, must let in the chosen port (8443 by default) from the local network only: the intranet does not have to be reachable from the Internet.

## First steps of an installation: Machin prepare

`Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372)) is a graphical application, independent of the interface, which sets the first settings of a new installation in `machincast.toml`: the language of the services (`service.language`), the name of the radio (`metadata.public_text`) and the plugins that the usage scenario preselects (`plugins.enabled`, which keeps those already enabled).
- **Three pages**: the language, the name of the radio, then the scenario, with its description and its preselected plugins.
- **Plugins and sound outputs**: for every scenario except « Skip the installation », `Machin prepare` offers the plugins that the scenario does not preselect, except those already enabled, presented like the « Plugins » tab of the service settings (a box, the name and the version, and the description once the plugin is unfolded; ticking a plugin ticks those it requires, unticking one unticks those that require it), then the sound outputs: the output type, the on-air and pre-listen cards, with their « Test » button. The air can be on the virtual output when an enabled plugin allows it, like the streaming of the web radio.
- **Radio with a music thread and Webradio**: an options page precedes the directories. The night thread (22:30 to 6:30, every day, with its own « Music night rotation » bank) is unticked by default; the regular station ID is ticked by default, and enables the `timely_station_id` plugin on the « Station identifier » bank. Only the station identifier and the heavy rotation ask for a directory; the medium and low rotations fill up later. The banks are normalised to −5 LUFS, peak at −1 dBFS, silences removed, from 1 to 15 minutes (2 seconds to 1 minute for the station identifier). For the Webradio, `Machin prepare` opens no card: as long as the `streaming` plugin has no destination, the interface opens the card of a new destination at its launch.
- **Syndication**: a page asks for the address of each feed, then the directories. The « Antenna feed » background programming plays the first feed; if it is lost, the fallback event « Fallback feed when the first feed is lost » plays the second; if it is lost in turn, « Fallback music when the second feed is lost » plays the « Music » bank, with the regular station ID. The banks are normalised to −23 LUFS, peak at −1 dBFS, silences removed.
- **Scenarios with banks**: « Minimal configuration » and « Sound system for a venue » add a fourth page, which asks for the directory of each bank, all existing. `Machin prepare` then creates the banks, random, each on its directory, and a background programming that chains them: « Background programming » with the « Music » bank for the minimal configuration; « Ambiance » for the venue sound, with the banks « Musical mood », « Music to try » and « Announcements » (without repetition). The directories are only noted: no file is read or touched there. A directory chosen in your home directory is flagged: the broadcast service will never read it. Put it elsewhere, for example in `/home/machincast`, or let `./install.sh --service` move it there, with your agreement; `Machin prepare` moves no sound. If the database cannot be reached, nothing is written, `machincast.toml` included: run `Machin prepare` again once the database is ready.
- **Resuming an installation**: on a new installation, without any bank, event, sequence or sound, a page follows the language and asks for the `machincast.toml` file and the backup of the database (`.sql`) of an installation to resume; both empty, the installation is done anew. `Machin prepare` resets the schema of the database, restores the backup into it and installs the file, keeping the `[database]` section of the computer. If active sounds are missing on the disk, a page lists the bank directories concerned and the number of missing sounds: it does not block and moves nothing (to put them back, change the directory of the bank in the interface). The name of the radio, the scenarios and the banks are then not asked again; the extra plugins and the sound outputs are. « Previous » allows to resume from another backup, « Cancel the preparation » to interrupt.
- **`--reset`**: `Machin prepare --reset` empties the database and keeps of `machincast.toml` only its `[database]` section, before the questions. If the service is installed, the password of the installer is asked (`sudo`); without it, nothing is touched. Nothing is kept: only run it to start again from zero.
- **`--test`**: `Machin prepare --test` runs through the questions without changing anything: neither the database nor `machincast.toml` is written, and the end of the assistant only says the banks and events that would be created. The resume page is offered even on an installation already prepared, and reads the chosen file without restoring the backup. `--test` does not go with `--reset`, which changes the database.
- **Scenarios**: « Skip the installation » (which writes nothing), « Minimal configuration », « Radio with a music thread », « Webradio », « Sound system for a venue » and « Radio syndication or transmitter modulation ».
- **After the installation**: `./install.sh` runs `Machin prepare --if-new` right after the installation, when a graphical display is available and outside simulation; `--if-new` shows nothing if the installation has already been prepared (a database that holds banks, events, sequences or sounds), so a reinstallation does not run it again. It also announces `Machin prepare` (« First steps ») in its conclusion, to run it by hand.
- **Without a graphical display**, it stops with code 1.
- The scenarios are described in `src/machincast/prepare/scenarios.py`, which is edited by hand.

## Banner: Machin banner

`Machin banner` ([#517](https://github.com/dascritch/machincast/issues/517)) shows the MachinCast logo, its diamond in orange. On its right: the version number, then, from [`Machin status summary`](#station-state-machin-status), the radio and the server (`Radio FMR · service`), `Machin player: running` or `Machin player: stopped` and, when it broadcasts, `Now: …` and `Next: …`. Without the MachinCast venv, only the version is on the right, and the state of the broadcast service, if installed, is written under the logo. It takes no argument (code 2 otherwise) and returns code 0.

`./install.sh` starts with it. **With the broadcast service** (`./install.sh --service`), `/etc/profile.d/machincast.sh` launches it at each new interactive shell, on a terminal, for all the accounts of the computer; `./install.sh --remove-service` removes it ([Broadcast service](../../../INSTALL.md#broadcast-service)). The colours only come on a terminal, never with the `NO_COLOR` variable.

This same script also starts the bash prompt with the state of `Machin player` ([#707](https://github.com/dascritch/machincast/issues/707)): `[ON AIR] ` when it plays, `[stopped] ` when it is stopped, in bold bright white on a red background, brackets included, so as not to mistake the computer or the command. It is read again at each prompt, without changing the rest of the prompt; without the service installed, nothing is added. With `NO_COLOR`, the indicator has no colour.

## Following the journal: Machin logs

Each program also writes its messages to its file in `/var/log/machincast/`, `Machin_player.log`, `Machin_indexer.log`, `Machin_interface.log`…, each line preceded by its time and its level, `INFO`, `WARNING` or `ERROR` ([#381](https://github.com/dascritch/machincast/issues/381)). An unexpected error, such as a page of the intranet answering 500, keeps its traceback under its line, on the error output as in this file, and so in `journalctl` for a service ([#574](https://github.com/dascritch/machincast/issues/574)). `install.sh` creates this directory, owned by the `machincast` group, shared by the account of the broadcast service and yours: each reads what the other writes there. `logrotate` rotates these files every week.

`Machin logs` follows live the journal of the broadcast service, `machincast.service`. The options that follow are passed to `journalctl`, for instance:

```bash
Machin logs --since "1 hour ago" --priority=warning
```

Reading this journal requires belonging to the `systemd-journal` group, which `install.sh` does, effective after the computer restarts. As long as the broadcast service is not installed ([#22](https://github.com/dascritch/machincast/issues/22), [Broadcast service](../../../INSTALL.md#broadcast-service)), the journal is empty: `Machin player`, launched by hand, writes in its terminal. `Ctrl-C` stops the following.

## Messages and exit codes

Each message starts with its time, in ISO 8601, to the second, with the computer's time offset, for instance `2026-10-23T07:55:19+02:00 on air: Frédéric Galliano – Multiples Un (Fil musical)` ([#253](https://github.com/dascritch/machincast/issues/253)); it replaces the name of the program, which preceded it. The service journal (`Machin logs`) adds its own time in front. Information, such as the summary of an indexing, goes to the standard output; anomalies and errors, to the error output. A script can thus keep them separately.

| Code | Meaning |
| --- | --- |
| 0 | The program went to its end. For the indexing, even if sounds changed state: these are anomalies, not errors. |
| 1 | Database unreachable or lost (for `Machin interface`, at launch), missing GStreamer decoder, `Machin indexer --window` without a graphical display, audio output unavailable, another `Machin player` already broadcasting, database maintenance unfinished or with a missing role, database purge impossible, or function not written yet. |
| 2 | Invalid configuration, or incorrect call (unknown option, `--config` without a file, option refused with another). |
| 3 | `Machin indexer`: another indexing of the same mode is already running on the database; this one stops at once, without touching anything. Not a failure for the timers of the tasks ([#455](https://github.com/dascritch/machincast/issues/455)). |
| 4 | `Machin webserver`: the intranet is off, `intranet.enabled` is not true. |
| 127 | Program or `journalctl` not found, reported by `Machin`. |

The common error messages and their solution are in the [When something goes wrong](../../../INSTALL.md#when-something-goes-wrong) table of `INSTALL.md`.

## Starts and ends in the log

`Machin player`, `Machin indexer`, `Machin maintenance-db` and `Machin purge` each note their launches in their journal and in the database log, which the interface shows ([#341](https://github.com/dascritch/machincast/issues/341), [#342](https://github.com/dascritch/machincast/issues/342) for `Machin player`, outside simulation). A wrong move or a crash can be found there, with the time:

```text
2026-11-04T03:00:02+01:00 start: Machin_indexer 0.9.4, pid 4812: --full-audit
2026-11-04T03:12:47+01:00 end: Machin_indexer, pid 4812: exit code 0
```

- **The start**, kind `start`, at the information level: the program, its version, its process number (pid) and its options.
- **The end**, kind `end`: the same pid, and the [exit code](#messages-and-exit-codes). It is at the information level for code 0, as an **incident** for any other code, such as the 2 of a refused option, and can then be read in the **Incidents** tab of the interface.
- **A probable crash**, kind `probable crash`, as an incident: at the next launch of a program, if its previous start did not note an end and its process no longer runs. The program was killed, stopped by a signal, or the computer turned off along the way: `Machin_purge, pid 3920, started on 03/11/2026 at 12:00, did not log its end`. If it left a [crash report](#crash-reports), the message ends with its path: `; crash report /var/log/machincast/crash-dump/Machin_purge-2026-11-03T12-00-00-3920.txt`. A previous launch still running is not one. The broadcast service stopped by `systemctl stop`, or by the button of the interface, notes its end; killed or deprived of power, it notes the probable crash at its restart.

`Machin indexer --sound N`, which `Machin player` launches before each sound it is going to play, notes neither start nor end. `Machin maintenance-db --keep-open`, launched from the interface, notes its end before its window stays open: closing it is not a crash. An invalid configuration does not say which database to reach: only the journal talks about it. An unreachable database does not prevent the program from running: the journal says its start was not noted in the database.

## Crash reports

When a MachinCast program crashes, it leaves a **crash report** in `/var/log/machincast/crash-dump/`, with the logs ([#381](https://github.com/dascritch/machincast/issues/381)), or, on a computer where this directory does not exist, in `crash-dump/` of the MachinCast directory; if it cannot write in either, in `/tmp/machincast/crash-dump/`, emptied when the computer restarts ([#342](https://github.com/dascritch/machincast/issues/342)). The journal reports it: `crash report written: /var/log/machincast/crash-dump/Machin_player-2026-11-09T14-03-12-4242.txt`. The name gives the program, the time of its start and its process number, the same as in the log.

This report is made for the developers: **attach it to the ticket** that reports the problem. It contains:

- the program, its version, its options, the time of its start and that of the crash;
- the Python stack;
- what PostgreSQL, GStreamer or the system answered, if they are involved, and the versions of the tools;
- for `Machin indexer`, the file it was examining;
- for `Machin interface`, the on-air and pre-listen sound cards, the output of `wpctl status`, the tab shown and the sound in pre-listen;
- for `Machin player`, the on-air sound card, the output of `wpctl status`, and the previous sounds, the one on air and the next 5 announced: event, sequence, bank, artist and title, file.

A program that stops suddenly, on a GStreamer or Qt error, or killed by `kill -9`, cannot write its whole report: it only leaves the stack of its threads. `Machin` completes it right after ([#413](https://github.com/dascritch/machincast/issues/413)); deprived of power, its **next launch** completes it. Its end then says `End: unknown`, and it gives what can still be found: the versions, the sound cards of the configuration file and the output of `wpctl status` for the broadcast and the interface, then the last lines of the program's journal, which say what was playing, the file the indexing was analysing, the tab shown or the sound in pre-listen. Launched in a terminal, a program does not write to the journal: these lines are then missing. Reports pile up: erase them when the ticket is dealt with. A hidden file ending with `.en-cours` is the report of a program still running; do not erase it.
