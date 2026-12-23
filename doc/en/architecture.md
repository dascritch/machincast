# arc42 architecture document

This document describes the architecture of MachinCast following the [arc42](https://arc42.org/overview) template ([#446](https://github.com/dascritch/machincast/issues/446)). Its diagrams follow the levels of the [C4 model](https://c4model.com/): context (§ 3), containers (§ 5.1) and components (§ 5.2). The detailed behaviour, ticket by ticket, is in the [functional specification](spec.md); this document gives its overview and its reasons.

The passages marked **To be confirmed** are proposals to validate. Those marked **Planned** describe an intention that is not in the code yet.

## 1. Introduction and goals

What MachinCast does: produce a non-stop broadcast of a musical stream 24/7 and reruns of prerecorded programmes, with a preparation of the metadata for public broadcasting (FM RDS, DAB+, DVB Radio, stream).
It produces a continuous sound stream on a sound card, while allowing another sound card to be used for monitoring.

Ideally, this software should be installed on a dedicated physical PC in kiosk mode.

The software was designed in the scenario of a community radio with an editorialised musical stream.

### 1.1 Requirements overview

| Requirement | What MachinCast does | Detail |
| --- | --- | --- |
| Continuous broadcast | A background programming runs as long as no event of higher priority is active; it is guaranteed by the interface. | [spec § 4.1](spec/4-ordonnancement.md#41-choice-of-the-active-event), [§ 8.10](spec/8-interface-graphique/8.10-fil-musical-garanti.md) |
| Time grid | Events, recurring or not, with five priorities: fallback, background programming, show, special, breaking. The highest priority holds the air. | [spec § 4](spec/4-ordonnancement.md) |
| Editorialised programming | Banks, of which a single sound is drawn at each call, and reusable sequences, for example an advertising break. | [spec § 1](spec/1-vocabulaire.md), [§ 4.4](spec/4-ordonnancement.md#44-choice-of-a-sound-in-a-bank) |
| Files and streams | A sound is an audio file or a stream; a source stream that falls is retried while it is replaced by a fallback programme. | [spec § 4.7](spec/4-ordonnancement.md#47-streams) |
| Transitions | Start and end crossfades, start and end silences detected by analysis or human editing, removed at broadcast. | [spec § 5.1](spec/5-binaire-lecture.md#51-audio-playing) |
| Sounds checked before the antenna | The indexing checks each file, measures its duration and its silences, and sets aside what is not playable. | [spec § 6](spec/6-binaire-indexation.md) |
| Public metadata | Public page, airplay exports, RDS metadata, hiding of the artist and of the title according to the configuration and the programme on air. | [spec § 4.8](spec/4-ordonnancement.md#48-public-metadata-and-hiding), [§ 5.3](spec/5-binaire-lecture.md#53-output-modules) |
| Supervision and editing | A graphical interface on the computer: current on-air, grid, cards, incidents, simulation, pre-listen. | [spec § 8](spec/8-interface-graphique/README.md) |
| Recovery without intervention | The service restarts on its own at the start of the computer or after a crash, and resumes the grid where it is. | [spec § 10](spec/10-installation.md) |
| No vendor lock-in | The software is under the GPL licence, the system autonomous on an isolated PC | [licence of the software](../../LICENSE) |

### 1.2 Quality goals

By order of priority. Each goal has its scenario and its solution in [§ 4](#4-solution-strategy), and its measurable criteria in [§ 10](#10-quality-requirements).

1. **Reliability**: the broadcast does not stop, and starts again on its own after a power cut.
2. **Functional conformity**: what goes on air is what the grid says.
3. **Stability**: the computer remains frugal, restricted and predictable over time.
4. **Ease of adoption**: a radio technician installs and runs the computer without being a system administrator.
5. **Maintainability**: the project is open, transferable, and a radio can have its source code extended.

### 1.3 Stakeholders

MachinCast team:

- Developers: the development team of MachinCast, aka Da Scritch as lead, [Guillaume St Étienne](https://fr.linkedin.com/in/guillaumese/fr) as co-author, Claude AI as co-developer.

Radio team working with MachinCast:

| Role | Who | What they expect from MachinCast |
| --- | --- | --- |
| Antenna coordinator | Legal officer in charge of the relation between the radio team and the legal authorities, and editor-in-chief across the various shows. They set up the grid and the partnerships and advertisements broadcast on air. | A controlled broadcast, a reliable broadcast history, compliant public metadata, a grid that is easy to change. |
| Music programmer | Person in charge of the musical selection, of the configuration of the playlist and of the relations with the labels and rights holders. | Banks and a grid that are simple to compose, a simulation of what will go on air. |
| Radio technician | Person in charge of keeping the audio production and broadcasting equipment operational, often also a producer in the control room, with useful computer knowledge. | A guided installation, a service that gets back up on its own, readable logs. |

## 2. Architecture constraints

| Constraint | Detail |
| --- | --- |
| Dedicated hardware and system | An autonomous PC, dedicated to broadcasting, with at least one quality sound card, 2 GB of memory at least and at least 50 GB of disk available. A second sound card serves for monitoring. |
| Documented and widespread system distribution | Ubuntu. |
| Reliable, predictable and standard system | Ubuntu, LTS versions only; current target: 26.04 LTS. |
| Open and extensible language | Python, interpreted, so that a radio can have the code adapted without a compilation toolchain. |
| Offline operation | No licence key, no remote service needed for broadcasting. The network only serves the installation and the streams. |
| Immutable sounds | MachinCast never writes, moves, renames or deletes a sound file ([#96](https://github.com/dascritch/machincast/issues/96)). |
| Rights of the computer respected | The permissions of a home directory or of a system tree never change ([#381](https://github.com/dascritch/machincast/issues/381)). |
| Free licence | GPL 3.0 or later; [code, documentation and tickets on an open forge.](https://github.com/dascritch/) |
| Method | TDD with BDD scenarios in French, protected branches, one commit per ticket, `mypy --strict`, `ruff` ([development rules](regles/developpement.md)). |

## 3. Context and scope

### 3.1 Business context

A radio that broadcasts 24/7 needs an automation to guarantee the broadcasting of a programme outside the hours of activity and as a fallback solution available at any moment.

Other use cases were imagined in ticket [#372](https://github.com/dascritch/machincast/issues/372):

- sound system for a venue;
- radio syndication;
- transmitter modulation.

```mermaid
flowchart LR
	programmateur(["Music programmer"])
	technicien(["Radio technician"])
	coordinateur(["Antenna coordinator"])
	machincast["MachinCast<br/>broadcast automation,<br/>on a dedicated PC"]
	console["Mixing desk<br/>and broadcasting chain<br/>FM, DAB+, stream"]
	sonores[("Sound files<br/>of the computer")]
	streams["Remote streams"]
	publics["Tools of the radio<br/>website, RDS, DAB+"]

	programmateur -->|"composes banks, sequences and grid"| machincast
	technicien -->|"installs, supervises, pre-listens"| machincast
	coordinateur -->|"consults the airplay and its exports"| machincast
	sonores -->|"read, never modified"| machincast
	streams -->|"relayed at the given time"| machincast
	machincast -->|"audio, on the on-air sound card"| console
	machincast -->|"public page, CSV, .pls: files"| publics
```

MachinCast takes **one input of the mixing desk**: mixing, dynamics processing, encoding and transmission are downstream, out of its scope. What it is not is detailed in [§ 9.1](#91-what-machincast-is-not).

### 3.2 Technical context

Several solutions were considered. Either they were too complex, or they became online SaaS solutions, like AirTime.

The system, because of the obligation to control the broadcast and of obligations such as those of the OIV (in France: Operators of Vital Importance), must be secure by default and must be able to work offline.
The obligation of connectivity for a licence key or a SaaS service is absolutely not an option.

| External interface | Direction | Channel | Remark |
| --- | --- | --- | --- |
| On-air sound card | output | PipeWire (preferred) or ALSA, through GStreamer | Reserved for the broadcasting service when it is installed. |
| On-air audio inputs | input | PipeWire (preferred) or ALSA | A studio, for example, put on air like a stream ([#622](https://github.com/dascritch/machincast/issues/622)); reserved for the service, like the on-air card. |
| Pre-listen sound card | output | PipeWire (preferred) or PulseAudio of the session | Pre-listen of a sound, and monitoring of the antenna. |
| Sound files | input | file system, read only | Outside the home directories for the service. |
| Streams | input | HTTP(S), through GStreamer | Only need for the network during broadcasting. |
| Public page, CSV, .pls | output | files written on the computer | No server: another tool publishes them if needed. |
| Administration | input | local shell, `Machin` wrapper and `install.sh` | Scriptable, for example with Ansible. |
| Log | output | systemd journal and `/var/log/machincast` | Readable by the supervision tools of the computer. |

There is **no incoming network interface by default**: neither API, nor open port.
Machin webserver, off by default, is only switched on at the administrator's request, through the « API » plugin ([security](administration/securite.md)).

## 4. Solution strategy

| Quality goal | Scenario | Approach | Detail |
| --- | --- | --- | --- |
| Ease of administration | The radio technician is often the only person able to manage the computers, and their knowledge of a PC is that of an informed user, not of a system administrator. | A single installer that can be run again, which does the software updates and the configuration of the system, and suggests the software configuration. Integration into the system and graphical environment. | [INSTALL](../../INSTALL.md), [spec § 10](spec/10-installation.md) |
| Securing the audio output | A manipulation in the user desktop cannot disturb the broadcast. | The playing service cannot be stopped without a polkit check. It reserves an exclusive audio output on an application user. The sound setting can only be done through the graphical interface via polkit. | [§ 8.4](#84-audio), [spec § 5.1](spec/5-binaire-lecture.md#51-audio-playing) |
| Stability | The host system must be frugal, with a minimal installation, restricted by default, widespread, with multilingual support; it must not require an antivirus, nor be tied to operations carried out remotely by a non-European company. | POSIX infrastructure. Linux environment. In LTS (Long Term Support). Ubuntu distribution. PostgreSQL database. Code in TDD, BDD and end-to-end tests. | [§ 7](#7-deployment-view), [test rules](regles/tests.md) |
| Isolated | Host PC not reachable from outside the internal network, or even able to work offline. Reduction of the attack surface. | Control interface as a native application. No API in the core of the code: it is offered by the « API » plugin, off by default. All communications go through Unix sockets, database included, which excludes the IP layer. | [§ 5.1](#51-system-overview), [spec § 2](spec/2-composants.md#communication-between-components) |
| Fail-safe | In case of a power cut, the system must restart without human intervention. | Each trade is a binary independent of the others. The player is a system service, which starts on its own when the PC starts. Easy recovery from a backup of the settings. | [§ 6.1](#61-restart-after-a-power-cut), [broadcasting guide](administration/diffusion.md) |
| Open | A radio keeps control, has neither licence to pay, nor dongle, nor serial number. The project must be transferable and maintainable by other people. | GPL licence. Code, documentation and ticket tracking on an open software forge. | <https://github.com/dascritch/machincast/> |
| Observability | The installers and the services are commanded from a shell, for example with Ansible; the service is supervised with the tools of the computer. | A single shell command, the `Machin` wrapper. Logs in the systemd journal and in `/var/log/machincast`, crash reports. **Planned**: an exposure for Grafana and the like; today, only the logs and the state socket exist. | [commands](administration/commandes.md), [spec § 2](spec/2-composants.md#crash-reports) |
| Extensible by the user | A radio can have a specific broadcasting infrastructure, notably for the metadata, and commission a developer so that MachinCast connects to it. | Minimal development stack, hence an interpreted language: Python. A plug-in architecture, with call points, exists in the code ([writing a plugin](developpement/plugins.md)). | [§ 11.2](#112-ease-of-adoption-and-modularity), [`plugin`](https://github.com/dascritch/machincast/issues?q=is%3Aissue+label%3Aplugin) tickets |
| Immutability of the sounds | The sounds installed on the PC must not be modified. | No audio preprocessing to conform the sources. The software is forbidden to write in the sounds. Audio processing after the source, before or after the mixing. | [§ 8.1](#81-immutability-of-the-sounds) |
| Monitor of the live as exact as possible | The pre-listen of the live must not be a reconstruction of the stream, but a direct redirection/copy of the audio stream produced. | PipeWire as the preferred audio engine: the interface listens to the monitoring port of the on-air card. The crossfades are done by the GStreamer engine of `Machin_player`. | [§ 8.4](#84-audio), [spec § 5.1](spec/5-binaire-lecture.md#51-audio-playing) |
| Plasticity of the on-air grid | A live show is planned to shake up the normal shows of the grid over half a day. | Events with priorities: a « special » event has priority over a normal « show » event. | [spec § 4.1](spec/4-ordonnancement.md#41-choice-of-the-active-event) |

## 5. Building block view

### 5.1 System overview

« Containers » level of the C4 model: what runs and what keeps the data, on the single on-air PC.

```mermaid
flowchart TB
	equipe(["Radio team"])
	admin(["Radio technician"])

	subgraph poste["on-air PC"]
		interface["Machin_interface<br/>Python, Qt 6<br/>supervision, editing, pre-listen"]
		wrapper["Machin and install.sh<br/>bash<br/>entry point, installation"]
		player["Machin_player<br/>Python, GStreamer<br/>systemd service: plays the grid"]
		indexer["Machin_indexer<br/>Python, GStreamer<br/>checks and indexes the sounds"]
		outils["Machin_maintenance-db<br/>Machin_backup-db<br/>Machin_restore-db<br/>Machin_purge<br/>Machin_grant-read<br/>Machin_status<br/>Machin_webserver"]
		base[("PostgreSQL<br/>machincast database")]
		fichiers[("Sound files")]
		sorties[/"Public page,<br/>CSV, .pls"/]
		pipewire["PipeWire of the service<br/>on-air sound card"]
	end

	equipe --> interface
	admin --> wrapper
	wrapper -->|"launches"| indexer
	wrapper -->|"launches"| outils
	interface -->|"state, control"| player
	interface -->|"launches"| indexer
	interface -->|"monitoring"| pipewire
	interface --> base
	player --> base
	indexer --> base
	outils --> base
	player -->|"audio"| pipewire
	player -->|"reads"| fichiers
	indexer -->|"reads"| fichiers
	player -->|"writes"| sorties
```

Each binary reads `machincast.toml` at its launch and reaches the database through a Unix socket, with its own role. The interface follows the player through its state socket and controls it through systemd and polkit; on the command line, `Machin player` also launches the player, for a trial.

| Block | Responsibility | Interfaces |
| --- | --- | --- |
| `Machin_player` | Read the grid and play it; write the airplay and the log; produce the outputs. It decides nothing editorial and only modifies the information in the database concerning a sound. | Database (`machincast_player` role), state socket, sound card, output files. |
| `Machin_indexer` | Check the known sounds, scan the directories of the banks, measure durations and silences. | Database (`machincast_indexer` role), sound files read only. |
| `Machin_interface` | Supervise the air, edit banks, sequences and events, simulate, pre-listen, control the service. | Database (`machincast_interface` role), state socket, systemd through polkit, PipeWire. |
| `Machin` | Single command-line entry point; following the logs; development tools. | Shell, systemd journal. |
| `install.sh` | Install, update, install or remove the service; can be run again. | `sudo` for the only steps that require it. |
| Tools | `Machin_maintenance-db`: backup, schema and roles, optimisation. `Machin_backup-db` and `Machin_restore-db`: export of the database, and reimport into a new database ([#347](https://github.com/dascritch/machincast/issues/347)). `Machin_purge`: expiry of the airplay and of the log, every day at the time of `schedule.daily` with the service. `Machin_grant-read`: reading of the sounds by the service. `Machin_status`: state of the player, of the server, name of the radio, current and next event, on one line ([#518](https://github.com/dascritch/machincast/issues/518)). `Machin_webserver`: the intranet and its API, in HTTPS only, off by default ([#538](https://github.com/dascritch/machincast/issues/538)). | Database, ACLs of the sound directories. |
| PostgreSQL | All the durable state: sounds, banks, sequences, events, airplay, log. | Unix socket, peer authentication. |
| `machincast.toml` | Configuration of the computer: audio, outputs, hiding, thresholds. Never versioned. | Read by each binary at its launch; written by the preferences of the interface. |

Three rules hold the whole together:

- **the binaries do not talk directly to each other**, except the interface to the player, through the state socket: everything else goes through the database;
- **one PostgreSQL role per binary**, with minimal privileges ([spec § 3.2](spec/3-base-de-donnees.md#32-roles-and-privileges)): the player cannot modify the grid, the indexing cannot touch the events;
- **the playlist does not exist in the database**: the player computes it on the fly, from the grid and the airplay.

### 5.2 Level 2

#### Machin_player

```mermaid
flowchart LR
	base[("PostgreSQL")]
	grid["grid<br/>occurrences and priorities"]
	rundown["rundown<br/>scheduler: what to play"]
	broadcast["broadcast<br/>broadcasting loop, 50 ms"]
	engine["engine<br/>GStreamer channels, crossfades"]
	history["history, saving<br/>airplay and log"]
	outputs["outputs<br/>CSV, .pls, public page"]
	state["state<br/>state socket"]
	carte["On-air sound card"]
	interface["Machin_interface"]

	base --> grid
	grid --> rundown
	rundown --> broadcast
	broadcast --> engine
	engine --> carte
	broadcast --> history
	history --> base
	broadcast --> outputs
	broadcast --> state
	state <--> interface
```

| Module (`machincast.player`) | Role |
| --- | --- |
| `grid` | The occurrences of the events, their priorities, the skipped sessions, the next change of the grid. |
| `rundown` | The scheduler: at each instant, continue, cut short, play a sound or fall silent; the draw in a bank, the position in a sequence. |
| `broadcast` | The broadcasting loop: one step about every 50 ms, which queries the scheduler and drives the engine. |
| `engine`, `fades` | The GStreamer channels: two channels overlap during a crossfade; silences removed; dead air detected. |
| `history`, `saving` | The writes: plays in the airplay, alerts and incidents in the log. |
| `outputs` | The output modules, private (stdout, CSV, .pls) and public (HTML page, with hiding). |
| `state` | The state socket: what is playing, what is coming, and the interruption requests of the interface. |
| `simulation` | The same grid and the same scheduler, on a simulated clock and without sound, for the simulation screen. |

#### Machin_indexer

| Module (`machincast.indexer`) | Role |
| --- | --- |
| `directories` | Scans the directories of the banks, creates the sounds as previews, attaches and detaches according to the durations of the bank. |
| `check` | Checks each known sound: presence, type, decoding, duration, tags; moves its state forward. |
| `decoding` | Decodes through GStreamer, within a limited time; measures the start and end silences. |
| `audit` | The audit document of a full indexing. |

Two modes ([spec § 6.0](spec/6-binaire-indexation.md#60-indexing-modes)): the quick indexing, where only the sounds in preview are decoded, and the full audit.

#### Machin_interface

| Family (`machincast.interface`) | Modules | Role |
| --- | --- | --- |
| Window | `window`, `application` | The tabs, the menus, the control of the service, the preferences. |
| Antenna | `default_screen`, `vu_meter`, `airplay_tab`, `incidents` | What is playing, what is coming, the levels, the history, the incidents. |
| Grid | `calendar`, `event_card`, `sessions` | The calendar, the card of an event, its skipped sessions. |
| Catalogue | `lists`, `sound_card`, `bank_card`, `sequence_card`, `feed_card`, `items`, `search` | The lists, the cards, the elements of a playlist, the search. |
| Listening | `preview`, `timeline` | The pre-listen of a sound, its waveform, its fades. |
| Forecast | `simulation`, `suggestions` | What the grid will play; the sounds to suggest. |
| Computer | `preferences`, `sound_cards`, `service_access`, `indexing_status`, `control` | Settings, sound cards, reading of the sounds by the service, indexings, control of the service. |

The screens are described in `.ui` files, compiled by `pyside6-uic` and never modified by hand.

The interface reuses modules of the player (`grid`, `rundown`, `fades`, `simulation`) to compute like it does: it is a known dependency, to be moved into a common package ([#442](https://github.com/dascritch/machincast/issues/442)).

## 6. Runtime view

### 6.1 Restart after a power cut

```mermaid
sequenceDiagram
	participant systemd
	participant pipewire as PipeWire of the service
	participant player as Machin_player
	participant base as PostgreSQL
	participant carte as On-air sound card

	Note over systemd: power comes back, the PC starts, with no session open
	systemd->>base: starts postgresql
	systemd->>pipewire: starts machincast-pipewire and machincast-wireplumber
	systemd->>player: starts machincast.service, under the machincast account
	player->>base: connects, takes on machincast_player
	player->>base: notes its start, and the probable crash of the previous launch
	player->>base: reads the grid and the last play of the airplay
	player->>pipewire: opens the on-air card
	player->>carte: plays the sound that follows the last one played
	Note over player: a crash: systemd restarts it after 5 seconds
```

Nothing is kept in memory from one launch to the next: the player finds its place again from the grid, the time and the airplay.

### 6.2 Chaining two sounds

1. During a sound, at each step, `broadcast` asks `rundown` whether to cut short: has an event of higher priority started?
2. At the start of the end crossfade of the current sound, `rundown` gives the next one: the next element of the playlist, and, for a bank, a single one of its playable sounds.
3. `engine` starts the next one on the second channel; the two overlap during the crossfade.
4. `history` ends the play of the first in the airplay and begins that of the second; `outputs` rewrites the public page and the .pls; `state` announces the new sound to the interface.

### 6.3 A priority event takes the air

1. `grid` announces the next change of the grid: the start of a show.
2. At the given time, `rundown` answers « cut short »: the current sound stops, without crossfade, and the first element of the show starts.
3. A show with nothing playable cuts nothing: the event below keeps the air.
4. At the end of the show, its last sound goes to the end if nothing follows, then the background programming resumes at the element that follows its last one played.

The interface can also request a manual interruption through the state socket ([spec § 4.9](spec/4-ordonnancement.md#49-manual-interruption)).

### 6.4 Indexing a directory

1. The programmer adds a directory to a bank, in its card; the interface checks that the service will be able to read it.
2. The indexing, launched from the interface or by `Machin indexer`, scans the directory and creates a sound in preview per file.
3. Each preview is decoded: duration, tags, silences. Sound, it becomes active; otherwise, it carries its anomaly, and will not go on air.
4. The player only draws playable sounds from the bank ([spec § 4.5](spec/4-ordonnancement.md#45-playable-sound)).

### 6.5 Nothing to broadcast

Without a playable sound, the player falls silent, and notes a `blanc` alert in the log, only once per dead air. The dead air stops as soon as a sound becomes playable again or another event begins. The interface guarantees that a background programming exists, so that this case remains an anomaly.

## 7. Deployment view

### 7.1 Infrastructure, level 1

A single node: the on-air PC. Nothing is distributed.

```mermaid
flowchart LR
	subgraph pc["on-air PC, Ubuntu 26.04 LTS"]
		machincast["MachinCast<br/>service and interface"]
		postgres[("PostgreSQL 16 or later")]
		carte_antenne["On-air sound card"]
		carte_ecoute["Pre-listen sound card"]
	end
	table["Mixing desk"]
	casque["Headphones or control room speakers"]
	reseau["Internal network<br/>optional: installation, streams"]

	carte_antenne --> table
	carte_ecoute --> casque
	pc -.- reseau
```

Two ways to use the computer:

- **on trial**: without the service, `Machin player` is launched by hand or from the interface, under the account of the user;
- **in production**: `./install.sh --service` dedicates the computer to broadcasting. It is this mode that level 2 describes.

### 7.2 Infrastructure, level 2

| Element | Where | Account and permissions |
| --- | --- | --- |
| Code and Python environment | `/opt/machincast` (a link, or the directory itself if it was moved out of a home directory), with its isolated `.venv` | Account that installs |
| `Machin` command | `/usr/local/bin/Machin`, bash completion | Link |
| Configuration | `machincast.toml`, in the MachinCast directory | Account that installs; read by the service |
| Broadcasting service | `/etc/systemd/system/machincast.service` | `machincast` system account, without password nor shell |
| PipeWire of the service | `machincast-pipewire.service`, `machincast-wireplumber.service` | `machincast` account, `audio` group; the on-air card is hidden from the sessions of the computer |
| Sockets | `/run/machincast`: PipeWire, state socket | `machincast` group, which the account that installs joins |
| Logs and crash reports | `/var/log/machincast`, weekly rotation | `machincast` group |
| Sounds | `/home/machincast` by default, or any directory that the service already reads | Read for the `machincast` group; `Machin grant-read` to open it |
| Tasks | `machincast-indexing.timer`, the quick indexing every hour; `machincast-tasks.timer`, `Machin tasks` every quarter of an hour: the purge then the full audit, every day at the time of `schedule.daily`; except with `--no-timers` | Account that installs, owner of the database |
| Control | polkit rule: start, stop, restart `machincast.service` | The only MachinCast account, with the authentication of an administrator; never `sudo` |
| Database | Local PostgreSQL, Unix socket, peer authentication | `machincast` role of the service, which only takes on `machincast_player` |

`./install.sh --remove-service` removes all that, except the logs and any directory that contains sounds ([#430](https://github.com/dascritch/machincast/issues/430)). The detail is in [spec § 10](spec/10-installation.md) and the [broadcasting guide](administration/diffusion.md).

## 8. Crosscutting concepts

### 8.1 Immutability of the sounds

A sound file is never deleted, renamed, moved, replaced or written by MachinCast, whatever the changes to its entry in the database ([#96](https://github.com/dascritch/machincast/issues/96)). Deleting a sound or a bank only deletes its entry ([#33](https://github.com/dascritch/machincast/issues/33)). Only exception: the move out of a home directory, explicitly accepted at the installation of the service ([#381](https://github.com/dascritch/machincast/issues/381)). In the code, every file deletion carries a comment that says why it does not target a sound, and a scenario checks it.

### 8.2 Security and least privilege

- **No network surface by default**: no API, no port as long as the « API » plugin and Machin webserver are not switched on; PostgreSQL through a Unix socket only. A plugin can send outward, like « push » towards the partners of the station ([#123](https://github.com/dascritch/machincast/issues/123)), without listening to anything.
- **One role per binary**, taken on at connection, without inheritance: a compromised or faulty binary can only write what its trade requires.
- **A system account for the service**, distinct from that of the user, which never reads a home directory.
- **Never `sudo` day to day**: polkit allows three verbs on a single unit.
- **Permissions of the computer untouched**: neither the installation nor `Machin grant-read` change the permissions of a home directory or of a system tree (`machincast.access.sensitive_tree`).
- **Secrets of the plugins encrypted in the database** ([#123](https://github.com/dascritch/machincast/issues/123)): the `parameters` table keeps the settings of the plugins in plain text, and their secrets encrypted by pgcrypto, with the `parameters.key` key of `machincast.toml`, which the database never keeps. A deployment by Ansible puts its secrets in `machincast.toml`; `./install.sh` encrypts them in the database, then removes them from the file ([Security, secrets of the plugins](administration/securite.md#secrets-of-the-plugins)).

### 8.3 Persistence

All the durable state is in PostgreSQL; the schema evolves through yoyo migrations. A deletion from the interface is deferred: the element stays in the database, marked `deleted_at`, restorable, until the purge erases it after the expiry duration. The airplay is only written by the player, and the interface only reads the airplay and the log ([database rules](regles/base-de-donnees.md)).

### 8.4 Audio

GStreamer decodes, mixes and applies the fades; PipeWire carries. In service mode, the on-air card belongs to the PipeWire of the service: the interface reaches it through its socket for the VU meter, the on-air monitoring, the level and the mute. With the ALSA output, without a monitoring port, the VU meter does not work: it is accepted.

### 8.5 Time

The computer works in local time. The grid is computed in wall-clock time: an event keeps its time when the clocks change. All the code reads the time through `machincast.clock`, which lets the scenarios and the simulation fix the clock.

### 8.6 Log, incidents and crash reports

Three levels in the log in the database: information, alert, incident; the interface shows them in its incidents tab. The messages also go to the systemd journal and into `/var/log/machincast`. Any crash of a binary leaves a timestamped report, with the stack, the versions and the business context ([spec § 2](spec/2-composants.md#crash-reports)).

### 8.7 Language

The code and its messages are written in English and translated by a single gettext catalogue, for Python, the Qt screens and bash. Each component speaks the language of its session: English or French today. The database, the configuration and the exports keep fixed terms.

### 8.8 Configuration

A single file, `machincast.toml`, read at the launch of each binary. The preferences of the interface write it keeping its comments; a change of the service settings restarts the service, and goes back if the restart fails ([#389](https://github.com/dascritch/machincast/issues/389)).

### 8.9 Tests and style

No feature without a scenario: pytest-bdd in French for Python and Qt, bats for bash. The scenarios run on a test database, never on the production database. The style is checked by the tests themselves: tabs, neither `elif`, nor conditional expression, nor comprehension, parenthesised conditions ([development rules](regles/developpement.md), [test rules](regles/tests.md)).

### 8.10 Accessibility of the interface

Keyboard shortcuts for the tabs and the common actions, monochrome icons in the text colour of the theme, light and dark themes, contrasts compliant with the RGAA down to the alternating rows of the tables ([#412](https://github.com/dascritch/machincast/issues/412)).

## 9. Architecture decisions

### 9.1 What MachinCast is not

**MachinCast is not a cartwall.** It continuously provides a musical stream that must not stop, in order to guarantee a fallback source in case of an on-air incident. The [Cartwall](../../plugins/cartwall/doc/cartouchier.en.md) plugin gives buttons that act on this continuity, skipping, inserting, cutting; it does not play a sound on demand over it.

**MachinCast is not an on-demand advertising space server.** For exactly the same reasons.

**MachinCast is not an airchecking tool nor a legal recorder.** A legal recorder must be on another system, physically different, in order to guarantee its independence, and which can be sealed or seized during a legal procedure.

**MachinCast is not an editing or DJing tool.** Audacity and Mixxx, for example, do this job very well.

**MachinCast is not a stream server.** The [Stream broadcast](../../plugins/streaming/doc/stream.en.md) plugin sends the air to Icecast relays, which serve the listeners; nobody connects to the computer. It is ideally isolated from the internet, in order to guarantee the control of the broadcast (in France, the radios licensed for terrestrial broadcasting are OIV, operators of vital importance).

**MachinCast cannot be controlled remotely by default**, precisely for reasons of security by design. It is programmed and set on the computer where it was installed, in order to reduce the number of people involved and the threat model. The intranet and the API, off by default, are consulted read-only from the radio's network ([spec § 13](spec/13-intranet-et-api.md)). A plugin can add actions to them: the buttons of the [Cartwall](../../plugins/cartwall/doc/cartouchier.en.md) act on the air, for the « API actions » accounts only, and each action is logged with its account.

**MachinCast is not a mixing desk.** Mixing is the job of a console, on which MachinCast takes an input. It can put a sound card input on air, a studio for example, like a stream, with its fallback event ([#622](https://github.com/dascritch/machincast/issues/622), [#623](https://github.com/dascritch/machincast/issues/623)); it does not mix it with another sound.

**MachinCast is not a documentary collection**, a record library, and is not designed to ingest more than 30,000 sound extracts. We do it as load tests, in order to work on the performance of the service.

**MachinCast is not designed to run under Windows.** Reliability, predictability and simplicity of maintenance come first.

### 9.2 Decisions made

The discarded alternatives and their reasons are those that the code and the tickets let one read: **to be confirmed** and completed.

| Decision | Reason | Discarded alternative | Consequence |
| --- | --- | --- | --- |
| Native Qt interface, on the computer | No network surface; integration into the desktop. | A web interface, which requires a server and a port. | The programming is done on the computer; the intranet, off by default, only shows the air and the calendar, except with a plugin. |
| PostgreSQL through a Unix socket, peer authentication | Roles and privileges per binary, integrity, no password to manage. | MySQL/MariaDB are too unstable and rebuild a redundant filesystem logic. | One more service on the computer; PostgreSQL 16 at least. |
| One binary per trade | A crash of the interface or of the indexing does not stop the broadcast; each has its privileges. | A single program. | The binaries only talk through the database and the state socket. |
| The playlist does not exist in the database | The grid remains the only source; a restart finds its place from the airplay. | A recorded queue. | The player recomputes; the interface shows a forecast, not a commitment. |
| GStreamer for audio and mixing | Decoding of all formats, fades, streams. | An ad-hoc audio engine. | Dependence on the versions of the distribution: GStreamer 1.28 checked. |
| PipeWire for audio transport | Monitoring by direct redirection of the stream produced. | PulseAudio alone. | Dependence on the versions of the distribution. |
| Service under its own account, with its PipeWire ([#381](https://github.com/dascritch/machincast/issues/381)) | The broadcast starts without an open session; the on-air card is sheltered from the other applications. | A service of the session of the user. | The computer is dedicated; the sounds live outside the home directories. |
| Isolated Python environment, never the packages of the system ([#51](https://github.com/dascritch/machincast/issues/51)) | Follow the libraries without depending on the distribution, be able to raise or pin their version. | The apt packages of Python. | The installation requires the network; versions pinned at each release ([§ 11.4](#114-updating-the-external-libraries)). |
| No conformation of the sounds | Immutability; no copy of the record library. Saving of the disk space used. | Convert each file at ingestion. | Malformed files are discovered at indexing ([§ 11.5](#115-immutability-of-the-sounds-no-replication-of-the-source-files)). |
| Secrets of the plugins encrypted by pgcrypto, the key in `machincast.toml` ([#123](https://github.com/dascritch/machincast/issues/123)) | No plain secret in the database, nor in the file after the installation; a backup of the database alone does not give them; a deployment by Ansible puts them in the file, which the installation empties. | An external secrets vault (Vault), or the secrets in plain text in `machincast.toml`. | The key is kept with the configuration; lost, the secrets are entered again. |
| First migrations merged into a single one, then added one by one; until the end of the alpha, another merge remains possible, on request | Start from a readable schema, then update the installed computers without losing their data. | Keep the history of the first migrations. | No going back to the old split. |
| Code and messages in English, translated; scenarios and documentation in French ([#368](https://github.com/dascritch/machincast/issues/368), [#360](https://github.com/dascritch/machincast/issues/360)) | Transferable code; business described in the language of the team. | Everything in French. | A translation catalogue to maintain. |
| Style without `elif`, conditional expression nor comprehension ([#340](https://github.com/dascritch/machincast/issues/340)); tabs | Readability for an occasional reviewer; accessibility. | The idiomatic style of Python. | Longer loops, checked by the tests and reusable. |

## 10. Quality requirements

### 10.1 Overview

Code written in TDD and BDD. A set of end-to-end tests. Fail-safe application, immediate restart of the playing service. Stress tests on a physical computer for a week before each release.

Critical review of the code during sprints focused on quality and performance ([#437](https://github.com/dascritch/machincast/issues/437)).

### 10.2 Quality scenarios

| Goal | Scenario | Measure |
| --- | --- | --- |
| Reliability | The power is cut then restored, nobody is there. | The broadcast resumes without intervention, in less than 30 seconds after the start of the system. |
| Reliability | `Machin_player` crashes during a sound. | systemd restarts it after 5 seconds; a crash report is written; the crash is noted in the log. |
| Reliability | A file is unreadable. | The sound is skipped, an incident is noted, the broadcast continues. |
| Reliability | A stream falls. | The broadcast switches to a fallback programming, and tries to reconnect to the stream in the background, an incident is noted, the broadcast continues. |
| Reliability | The computer broadcasts for a week without intervention. | No unwanted dead air, no restart; stable memory. |
| Conformity | A show begins at 20:00:00. | It takes the air within the step of the loop, about 50 ms. |
| Conformity | The programmer wants to know what will go on air tomorrow. | The simulation gives the same sequence as the player, through the same scheduler. |
| Stability | A record library of 30,000 sounds. | Lists and cards remain usable; saving a bank of 30,000 sounds takes less than a second ([#383](https://github.com/dascritch/machincast/issues/383)). |
| Adoption | A technician installs a new computer. | A command that can be run again, `./install.sh`; a second one, `./install.sh --service`, to dedicate the computer to broadcasting. |
| Maintainability | A contributor modifies the code. | `ruff`, `mypy --strict`, `shellcheck` and the full suite pass: more than 2,500 tests in less than 10 minutes, 93 % coverage (November 2026). |
| Security | A computer of the internal network scans the on-air PC. | No port opened by MachinCast by default; Machin webserver, if switched on, listens in TLS only ([security](administration/securite.md)). |

## 11. Risks and technical debt

### 11.1 Performance of the code

Interpreted code may not be fast enough for a light computer such as a Raspberry Pi 4.

For now, on a mid-range no-brand laptop, sold more than 10 years ago, playing works without trouble. This platform serves as our long-duration usage test (one-week cycle). A Raspberry Pi 4 has been set aside for field experiments.

### 11.2 Ease of adoption and modularity

Building with plug-ins will not simplify adoption, for writing the manual as for running several computers.

It is a choice, but we think it will also allow the interface to be lightened according to the uses.

### 11.3 Responsibility for the code

Development by *vibe-coding* may not be optimal.

We make sure to do critical reviews and to harden our harness. This project was started as a technical experiment and is proving rather satisfying, and just as imperfect as if it were entirely coded by a human. Reviews and audits by engines with a greater effort and/or from other AI providers are regularly carried out.

### 11.4 Updating the external libraries

The exact versions of the Python libraries from PyPI are pinned in `constraints.txt`, which the installation passes to pip ([#438](https://github.com/dascritch/machincast/issues/438)). They are updated at each release, in a new environment, with the full suite.

Between two releases, a flaw fixed upstream therefore only reaches the computers with the next version of MachinCast.

### 11.5 Immutability of the sounds, no replication of the source files

The lack of conformation can cause trouble with malformed sounds, or sounds whose support has not been made reliable (such as AIFF in the version of GStreamer of Ubuntu 26.04 LTS).

The analysis of the sounds before broadcasting is supposed to limit this kind of incident on air.

### 11.6 Complex business interface

Too many features clutter the interface, or make the application *overkill* for some imagined use cases.

We try to reduce this clutter by considering moving functions into plug-ins.

### 11.7 Project carried by a single person

Lead, review and merges rest on a single maintainer.

Indeed, our bus factor is `1`. The project was started as a personal initiative. The documentation by audience, the written rules, the scenarios in French and this document aim to make the project transferable. The situation is temporary while the project settles, and it is under an open licence anyway.

### 11.8 Partial continuous integration

At each PR, GitHub Actions checks the style, the types, the documentation and the harness, and, if the PR touches them, the GStreamer decoding and the contract suite of the scheduler ([tests-ci.yml](../../.github/workflows/tests-ci.yml), [metriques.yml](../../.github/workflows/metriques.yml)). The full suite, which costs runner minutes, only runs there by hand: for a ticket, its checks are run through `bin/Machin dev-test`, targeted; the full suite runs every ten tickets and at each release candidate. A regression can therefore reach `preprod`.

A release candidate spends a week in qualification, on a real computer, before `main` ([Branches](regles/developpement.md#branches)).

### 11.9 Concentration points of the code

The analysis of November 2026 ([#437](https://github.com/dascritch/machincast/issues/437)) notes a few classes and functions that are too big (`MainWindow`, `Broadcast`, `_check_sound`, `plan`), SQL written in the classes of the interface, and a dependency of the interface on the modules of the player. No import cycle, little duplication, 93 % coverage.

Tickets are open to that end, the project instructions are under continuous improvement.

### 11.10 Dependence on the audio system of the distribution

The behaviour depends on the versions of GStreamer, PipeWire and WirePlumber of Ubuntu: only 26.04 LTS is checked.

For now, for the start, we have simplified the domain and set a target configuration. An upgrade of the distribution requires a test campaign on a physical computer.

### 11.11 Single computer, without redundancy

A single PC carries the broadcasting, the database and the sounds. A hardware failure is only covered by the backup (`Machin backup-db`, `Machin maintenance-db`), which `install.sh` reimports on a new computer ([#347](https://github.com/dascritch/machincast/issues/347)), and by the fallback source of the control room.

The policy and procedure for recovery on a second computer is up to the user, according to their budget (double source PC controlled in the control room, double PC plugged into an audio switch with automatic monitoring, [a modulation absence detector](https://www.comequip.eu/produit/db8008-detecteur-dabsence-de-modulation-avec-secours-ip-mp3/) or fallback service at the transmitter level).

### 11.12 Remote control

The policy of a minimal access surface blocks the possibility of controlling the service from another secured computer.

It is possible to take control of the graphical interface remotely from another PC on the same intranet subnet, through SSH with X Forwarding. The command would be `ssh -X <user account of the broadcasting PC>@<IP of the broadcasting PC> Machin interface`. For example: `ssh -X antenne@192.168.0.57 Machin interface`. Another possibility, much less advisable, would be remote access through online services such as TeamViewer or AnyDesk, but it greatly increases the risks of attacks.

## 12. Glossary

The business vocabulary is defined in the [specification, § 1](spec/1-vocabulaire.md). The essentials:

| Term | Meaning |
| --- | --- |
| Sound | An audio file or a stream; the basic unit of broadcasting. |
| Bank | A set of sounds, of which only one is drawn when the bank is played. |
| Sequence | A series of sounds and banks, played in full like a single sound. |
| Event | A time slot, possibly recurring, with a priority and a playlist. |
| Background programming | The background event, which runs when nothing of higher priority is active. |
| Grid | All the events, over time. |
| Airplay | The history of what was actually broadcast. |
| Feed | A recorded stream address, reusable for several events. |
| Dead air | The absence of any sound on air. |
| Silence | A passage below the threshold, at the start or at the end of a sound file, that the broadcasting can remove. |
| On air | The broadcast output; by extension, the sound card that carries it. |
| Pre-listen | Listening to a sound, or to the air, on another sound card. |
| OIV | Operator of vital importance. |
