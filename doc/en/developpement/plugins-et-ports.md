# Plugins and ports: coupling and testability

Report of 15 December 2026, on the epic [#738](https://github.com/dascritch/machincast/issues/738).
Question asked: are plugins in tension with the [port, adapters and contract suite](motif-port-adaptateur.md) pattern, and do they make the code harder to test?

## Answer

Yes, on four precise points. The principle of plugins and that of ports pursue the same goal: the core does not depend on what is plugged into it. The tension comes from the way plugins are connected to the core today.

1. A global registry, `plugins.active()`, which the code reads directly.
2. A PostgreSQL connection passed in the payload of several extension points.
3. Plugins that import the core widely, Qt interface included, and that are tested on a real database.
4. Virtual plugins ([#374](https://github.com/dascritch/machincast/issues/374)) that repeat the same state test at each place of use.

Each of these points partly undoes what [#848](https://github.com/dascritch/machincast/issues/848) and [#772](https://github.com/dascritch/machincast/issues/772) obtain for the broadcast core.

## What already goes in the right direction

- The core never imports a plugin. It publishes named extension points (`machincast.plugins.points.CORE`) and plugins subscribe to them. The dependency is inverted.
- `Broadcast` receives its `points` through its constructor (`points: Points | None = None`). A test gives it a new `Points()`: `tests/lecture/test_sound_gain.py` and `test_sound_effects.py` do so.
- `Points.notify` calls each subscriber in a separate thread and records its exceptions. A failing plugin does not block the broadcast.
- The `player.before_choice` point gives the plugin a `last_play(banks)` function instead of an access to the history. This is the pattern to generalise.

## The four tensions

### 1. The global registry

`machincast.plugins` keeps its state in a module variable, `_active`, which `load` replaces (`global _active`). The code reaches it through `plugins.active()`.

- In the player, `__main__.py` reads the registry once and passes `points` to `Broadcast`. `Scheduler._before_choice` (`rundown.py`, line 1165) reads `plugins.active().points` again. Two paths for the same thing: a test that injects `points` into `Broadcast` changes nothing for the scheduler.
- In the interface, `window.py` calls `plugins.active().enabled("feed")`, `enabled("api")` and, since [PR #896](https://github.com/dascritch/machincast/pull/896), `enabled("simulation")`.
- The interface tests compensate with a flag per plugin in the context (`tests/interface_steps.py`: `feed_plugin`, `api_plugin`, `simulation_plugin`) and with `plugins.load_late`. Each virtual plugin adds a flag.

The census by `git grep` (approximate pattern) finds calls to the plugin API in 23 files of `src/machincast`, four of them in the player: `broadcast.py`, `rundown.py`, `plugin_points.py` and `__main__.py`.

### 2. The connection in the payload

Several points pass `connection` to the plugin: `player.before_choice`, `player.sound_gain`, `player.sound_effects`, and most of the `interface.*` points.

- To prepare this payload, `plugin_points.py` reads the database: `event_data` and `sequence_data` open a transaction, `_sound_data` reads `queries.sound_properties`.
- `rundown.py` keeps three `assert connection is not None` (lines 421, 432 and 518), and `_before_choice` requires a connection to read `queries.playing_parameters`.
- The review of [PR #862](https://github.com/dascritch/machincast/pull/862) on [#848](https://github.com/dascritch/machincast/issues/848) noted other `assert connection is not None` in `broadcast.py` (`_public_text`, `event_data`). They no longer appear in `preprod` on 15 December; I did not look for which commit removed them.

Ticket [#848](https://github.com/dascritch/machincast/issues/848) leaves the connection relayed to the plugins. The test without PostgreSQL therefore stops where a plugin is subscribed to a point that passes the connection. The ports remove the database from the core, the payload of the points puts it back.

### 3. Plugins tied to the core and to the database

- Plugins import a lot of `machincast.database`, `machincast.configuration`, `machincast.clock` and `machincast.interface` (among them `interface.card`, `interface.event_card`, `interface.lists`). These imports cover sources and tests.
- A plugin keeps its SQL in a `queries.py` that takes a `connection` (`alternation`, `breaking_feed`). No port separates the rule from the access there.
- Their tests start from `tests.conftest`, from the `empty_database` fixture and from `open_connection`, hence from a real database. Some add the `src/` of another plugin to `sys.path` (`rerun` loads `alternation` and `push`).
- There are 66 test files under `plugins/*/tests`. The `tests/integration_ci/lancer.sh` script plays them folder by folder in the `plugins` group.

The [work plan](plan-de-travail-refactorisation.md) states that no PostgreSQL service enters the jobs of the PRs. The `plugins` group only plays in the full suite, triggered by hand, which installs PostgreSQL in its container (`tests/integration_ci/preparer.sh`). No plugin test plays in the jobs of the PRs.

### 4. Virtual plugins

A virtual plugin keeps its function in the core, which reads the state of the plugin before offering it ([plugins.md](plugins.md)).

- The `plugins.active().enabled(name)` test is repeated at each point of use: menu, tab reopening, startup.
- There is no port for this test, hence no fake: the test context simulates the state with a flag.
- The cost of a virtual plugin is low in complexity (+1 for [PR #896](https://github.com/dascritch/machincast/pull/896)). It grows with their number: feed, api, web, simulation, public titling.

## Why this makes tests harder

| Situation | What is missing |
| --- | --- |
| Testing the broadcast with a plugin subscribed to `player.event_start` | The payload requires a connection. |
| Testing `Scheduler` with a plugin on `before_choice` | The global registry answers, not the injected `points`. |
| Testing a window of the interface with or without a plugin | One more flag in `Context`, plus `load_late`. |
| Testing the rule of a plugin | The PostgreSQL test database. |

## Leads

They follow the existing pattern. I propose them in this order.

1. **Inject the state of the plugins.** The constructor of `Scheduler` receives `points`, like `Broadcast`. The interface receives an `Offered` object (or an equivalent `Protocol`) that answers `feed`, `api`, `simulation`, built once from `plugins.active()`. The test context replaces the flags per plugin with this object.
2. **Remove `connection` from the payloads of the player.** Each point receives values already read, or a read function limited to its need, like `last_play`. Plugins that read the database do so through their own context (`plugin.context`). Compatible step: add the values, keep `connection` while the plugins migrate, then remove it.
3. **Separate the rule from the access in a plugin.** `machincast_loudness_normalization.rule` and `machincast_push.model` are examples: a rule tested without a database, a thin `queries.py` behind. A plugin that keeps SQL takes up the pattern: `Protocol`, fake, contract suite.
4. **Test the points themselves.** A contract suite for `Points`: a fake subscriber receives the expected payload for each point of `CORE`, with and without a real plugin. A point whose payload changes breaks a test.
5. **Watch through the harness.** A metric ratchet on the number of calls to `plugins.active()` outside `plugins/`, and on `connection` in the payloads of `plugin_points.py`. [#848](https://github.com/dascritch/machincast/issues/848) leaves it out of scope.

## Where this fits

- The leads form [slice 7](plan-de-travail-refactorisation.md#slice-7-decoupling-of-the-plugins) of the work plan. The next section cuts it into batches.
- Leads 1 and 2 touch the files of [#848](https://github.com/dascritch/machincast/issues/848) (`rundown.py`, `broadcast.py`, `plugin_points.py`). Their batches wait for this ticket.
- A rule can be written right now: every new virtual plugin of [#374](https://github.com/dascritch/machincast/issues/374) reads its state through an injected object, never through `plugins.active()` in the code of a window. [PR #896](https://github.com/dascritch/machincast/pull/896) is merged with the direct call. The [plugin guide](plugins.md) gives the rules to follow in the meantime.

## Work plan of slice 7

This plan cuts the leads into batches, to entrust them to agents working in parallel. A batch gives a ticket, a branch and a PR. The inventory comes from `preprod` on 15 December 2026.

### Rules common to each batch

1. **Ticket.** Each batch has its GitHub ticket, attached to [#738](https://github.com/dascritch/machincast/issues/738). If the ticket does not exist, the agent writes the user story and waits for it to be accepted.
2. **Branch.** `dev/<ticket>-<subject>`, taken from `preprod`, in a worktree. It is pushed to `upstream`, and the PR goes to `preprod`. A fix is a new commit. The update is done by `git rebase` on `preprod`.
3. **Reserved files.** A batch only changes the files of its line. A shared file belongs to the first batch that names it, and the other batches wait for its merge. The [table of conflicts](#shared-files) says so for each file.
4. **Unchanged behaviour.** No existing scenario changes what it expects. A batch adds tests, it only removes some if they are replaced by an equivalent faster test, with the list of replacements in the PR.
5. **Local tests before the PR.** `ruff check . && ruff format --check .`, `mypy --strict src/` and the `mypy` of the plugin, `pytest plugins/<name>/tests`, the touched contract suite, and the targeted scenarios of the core (`bin/Machin dev-test --scenarios …`). The PR lists what was played.
6. **Metrics.** The total complexity and the counter of the ratchet (batch A0) do not go up. A batch that makes them go up explains why in the PR.
7. **Documentation.** A batch that changes an extension point updates its description in `machincast.plugins.points.CORE` and the section of the [plugin guide](plugins.md) that speaks of it.
8. **Merge.** It belongs to the maintainer. An agent does not merge its PR.

### Phase A: the foundation, in the core

| Batch | Object | Files | Waits for | Parallel with |
| --- | --- | --- | --- | --- |
| A0 | Ratchet of the harness | `harness/`, `harness/tests/`, [metriques.md](metriques.md) | nothing | all |
| A1 | `points` injected in `Scheduler` | `player/rundown.py`, `player/__main__.py`, `tests/lecture/` | [#848](https://github.com/dascritch/machincast/issues/848), scheduler step | A0, A2, A3, A5 |
| A2 | State of the virtual plugins injected in the interface | `interface/offered.py` (new), `interface/window.py`, `tests/interface_steps.py`, tests of `api`, `feed`, `simulation`, `web_space` | nothing | A0, A1, A3, A5 |
| A3 | Contract suite of the points | `tests/doubles/points.py`, `tests/contrat/test_points.py` | nothing | all |
| A4 | Payloads of the player without a connection | `player/plugin_points.py`, `player/rundown.py`, `plugins/points.py`, two plugins | A1, A3 | phase B, except B03 and B04 |
| A5 | Tests of the plugins without `sys.path` | `plugins/*/tests/conftest.py`, `tests/plugins_support.py` (new) | nothing | A0 to A3 |
| A6 | CI job of the tests of the plugins without a database | `.github/workflows/tests-ci.yml`, `tests/integration_ci/test_ci_reports.py` | A5 | A0 to A4 |

#### A0: ratchet of the harness

Two counters, published in the metrics comment of each PR, with the value of `preprod` as a reference:

- the calls to `plugins.active()` in `src/machincast`, outside `src/machincast/plugins/` (33 on 15 December);
- the `"connection"` keys in the payloads built by `player/plugin_points.py`, `indexer/plugin_points.py` and the calls to `points.collect` of the interface.

Acceptance criterion: a PR that adds a call sees the counter go up in its comment. The harness has its tests in `harness/tests/`.

#### A1: `points` injected in `Scheduler`

- The constructor of `Scheduler` receives `points: Points | None`, like `Broadcast`.
- `_before_choice` reads `self.points`, and the reading of `plugins.active()` in `rundown.py` disappears.
- `player/__main__.py` passes the same `points` to `Broadcast` and to `Scheduler`.
- Test: a `Scheduler` built with a new `Points()` and a test subscriber on `player.before_choice` sees the subscriber consulted. The global registry stays empty during the test.

#### A2: state of the virtual plugins injected in the interface

- An `Offered` object (frozen dataclass) answers `feed`, `api`, `simulation` and the virtual plugins to come. `Offered.from_loaded(plugins.active())` builds it at startup.
- `window.py` receives `Offered` and no longer reads `plugins.active().enabled(...)`.
- `tests/interface_steps.py` replaces the `feed_plugin`, `api_plugin` and `simulation_plugin` flags with an `Offered`, and its « without the plugin … » steps build an `Offered` without this plugin.
- `plugins.load_late` stays for the tests that load a real plugin.
- Acceptance criterion: no more `enabled("…")` in `interface/window.py`, and the scenarios of the four virtual plugins pass without changing what they expect.

#### A3: contract suite of the points

- `tests/doubles/points.py`: a recording subscriber that keeps each payload received.
- `tests/contrat/test_points.py`: for each point of the player and of the indexer, the list of the keys of the payload. The test triggers the point through the code of the core (`plugin_points.py`) and compares the keys received to the expected list.
- The expected list comes from the descriptions of `CORE`. A point whose payload changes breaks the test, which refers to its description.
- Acceptance criterion: the suite plays without PostgreSQL in the « Contract » job.

#### A4: payloads of the player without a connection

Two plugins read the connection of a point of the player:

| Point | Plugin | What it reads through the connection | Replacement |
| --- | --- | --- | --- |
| `player.sound_gain`, `player.sound_effects` | `loudness_normalization` (`gain.py`) | `queries.bank_properties(bank)` | a `bank_properties` key, read by the core with the properties of the sound in `_sound_data` |
| `player.before_choice` | `timely_station_id` (`station.py`) | `queries.chosen(event)`, `queries.banks(names)` | an `event_properties` key, and a `bank_identifiers(names)` function, on the model of `last_play` |

Steps, in a single PR:

1. The core adds the new keys, and keeps `connection` in the payload.
2. The two plugins read the new keys. Their rule tests do without a database.
3. The A3 suite fixes the new keys.
4. `connection` stays in the payloads of the player until phase C, for possible third-party plugins. Its description in `CORE` marks it as deprecated.

Acceptance criterion: the A0 counter of the payloads of the player only counts the deprecated keys, and no plugin of the repository reads them.

#### A5: tests of the plugins without `sys.path`

- `tests/plugins_support.py`: a `plugin_paths(*names)` function that adds the `src/` of the tested plugin and of those it requires. The required plugins are read in `requires.plugins` of the manifest, or in a list declared by the `conftest.py`.
- The 18 `conftest.py` of `plugins/*/tests` call this function instead of their `sys.path.insert`.
- `rerun` (which loads `alternation` and `push`) and `calendar` (which loads `alternation` and `rerun`) declare their test plugins. No plugin source imports another plugin: only the tests depend on them.
- This batch touches all the `conftest.py` of the plugins. It comes before phase B.

#### A6: CI job of the tests of the plugins without a database

- The tests of plugins only play today in the full suite (`plugins` group of `tests/integration_ci/lancer.sh`, triggered by hand). None plays in the jobs of the PRs.
- A « Plugins (rules and contracts) » job plays `plugins/*/tests/regles/` without PostgreSQL, and `plugins/*/tests/contrat/` with Testcontainers, like the « Contract » job.
- It depends on the `changements` guard, like the other jobs of the PRs.
- `tests/integration_ci/test_ci_reports.py` knows the new job.
- Acceptance criterion: the job runs, empty or nearly so, before phase B; each batch B adds its tests to it.

### Phase B: one batch per plugin

#### The recipe

Each batch applies the same steps to a plugin. An agent takes only one batch at a time.

1. **Inventory.** List in the PR the functions of `queries.py`, those that read the connection of a payload (`data["connection"]`), and the tests that ask for `empty_database` or `open_connection`.
2. **Rule.** Extract the decisions of the plugin into a module without a connection or Qt (`rule.py` or a business name), on the model of `machincast_loudness_normalization.rule` and `machincast_push.model`.
3. **Port.** Declare in `ports.py` a `Protocol` limited to what the rule and the sections ask of the database. `queries.py` becomes the PostgreSQL adapter of this port.
4. **Fake.** `plugins/<name>/tests/doubles.py`, an in-memory repository that satisfies the port.
5. **Contract.** `plugins/<name>/tests/contrat/`, a suite played on the fake and on PostgreSQL through Testcontainers, on the model of `tests/contrat/test_schedule_repository.py`. A plugin that has `migrations/` applies them to the container after those of the core.
6. **Rules in CI.** The tests of the rule go in `plugins/<name>/tests/regles/`, played by the A6 job. The BDD scenarios stay where they are, on the real database, in the full suite.
7. **Sections and windows.** The card sections and the windows receive the port, or a factory, instead of the connection, when the point allows it. For the points of the interface that still pass the connection, the section builds the adapter from it, in a single place, in `__init__.py`.
8. **Measure.** The PR gives, before and after: the number of tests without a database, the number of tests on a database, the duration of `pytest plugins/<name>/tests`.

Common acceptance criterion: the rule and the contract play in the A6 job, and `data["connection"]` only appears in a single place of the plugin, at the connection.

#### The batches

Size in lines of Python of `src/`. « Connection received »: the points for which the plugin reads the connection of the payload.

| Batch | Plugin | Size | Points it subscribes to | Connection received | `queries.py` | Waits for | Wave |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B01 | `spectrum_wave` | 65 | `interface.wave_tint` | none | no | A5, A6 | 1 |
| B02 | `bank_as_an_emoji` | 362 | `interface.bank_card` | none | no | A5, A6 | 1 |
| B03 | `loudness_normalization` | 1,029 | `player.sound_gain`, `indexer.sound_detailed`, `interface.sound_card`, `interface.bank_card`, `interface.plugin_window` | gain, two cards | yes | A4, A5, A6 | 1 |
| B04 | `timely_station_id` | 609 | `player.before_choice`, `interface.event_card`, `interface.plugin_window` | choice, card | yes | A4, A5, A6 | 1 |
| B05 | `rotation_audit` | 730 | `interface.bank_card`, `interface.plugin_window` | card | yes | A5, A6 | 1 |
| B06 | `color_the_shows` | 743 | `grid.event_colour`, `interface.event_card`, `interface.list_columns`, `interface.plugin_window` | card | yes, and migrations | A5, A6 | 1 |
| B07 | `metadata` | 910 | `grid.event_metadata`, `interface.event_card`, `interface.plugin_window` | card | yes | A5, A6 | 1 |
| B08 | `cartwall` | 769 | `intranet.extensions`, `interface.plugin_window` | none, own connection | yes, and migrations | A5, A6 | 1 |
| B09 | `breaking_feed` | 703 | `interface.cut_menu`, `player.event_start`, `player.event_stop`, `player.service_stop` | Cut menu | yes, and migrations | A5, A6 | 1 |
| B10 | `streaming` | 2,473 | `interface.plugin_window`, `player.service_start`, `player.service_stop`, `player.sound_start` | none, own connection | no, SQL spread out | A5, A6 | 1 |
| B11 | `push` | 3,697 | `interface.plugin_notice`, `interface.plugin_window`, `player.event_start`, `player.grid_reread`, `player.service_start`, `player.service_stop`, `player.sound_start` | none, own connection | yes | A5, A6 | 1 |
| B12 | `alternation` | 1,672 | `grid.substitutions`, `interface.event_card`, `interface.events_list`, `interface.grid_check` | card, list, check of the grid | yes | A5, A6 | 1 |
| B13 | `rerun` | 756 | `grid.substitutions`, `interface.event_card`, `interface.events_list` | card, list | yes | B11, B12 | 2 |
| B14 | `calendar` | 1,051 | `interface.plugin_window` | none, own connection | no | B12, B13 | 2 |

The virtual plugins `api`, `feed`, `simulation` and `web_space` have no `src/`: batch A2 covers their tests.

Advised order in wave 1: B01 and B02 first, as pilots of the recipe without a database; B03 next, which already has its rule; then the others, in the order that the available agents allow. B10 and B11 are the biggest: an agent can cut them into two PRs, the rule then the port.

### Phase C: the closing

| Batch | Object | Waits for |
| --- | --- | --- |
| C1 | ADR: the unit of work of the cards. A card section saves in the transaction of the card, hence the connection in `interface.*_card`. The ADR chooses between a unit of work passed to the section, or a saving through the port of the plugin after that of the card. | A3 |
| C2 | Removal of `connection` from the payloads of the interface (`interface.*_card`, `interface.events_list`, `interface.grid_check`, `interface.cut_menu`, `interface.menu`), according to the ADR. | C1, all the batches B that read these payloads |
| C3 | Removal of `connection` from the payloads of the player, deprecated by A4. | A4, B03, B04 |
| C4 | Update of the [plugin guide](plugins.md): the port, the fake, the contract and `tests/regles/` become the way to write a plugin. The warning at the top disappears. | C2, C3 |

Acceptance criterion of the slice: the A0 counter of the payloads is at zero, that of the calls to `plugins.active()` outside the package only counts the startup of each binary, and each plugin has tests that play in the jobs of the PRs.

### Shared files

| File | Owner batch | Batches that wait |
| --- | --- | --- |
| `player/rundown.py` | [#848](https://github.com/dascritch/machincast/issues/848), then A1 | A4 |
| `player/plugin_points.py` | A4 | C3 |
| `plugins/points.py` (descriptions of `CORE`) | A4 | C2, C3 |
| `interface/window.py` | A2 | no batch of this slice |
| `tests/interface_steps.py` | A2 | none |
| `plugins/*/tests/conftest.py` | A5 | all the batches B |
| `.github/workflows/tests-ci.yml` | A6 | none, the batches B add test folders without touching the workflow |
| `plugins/loudness_normalization/`, `plugins/timely_station_id/` | A4 for `gain.py` and `station.py` | B03, B04 |

### What is given to an agent

For each batch, the starting message contains:

1. the number of the ticket and the link to this section;
2. the line of the batch in the table, with its reserved files;
3. for a batch B, the recipe and the line of the plugin;
4. the common rules above;
5. the instruction to stop and report if a file outside its line must change.

The agent returns: the branch, the PR, the list of the tests played locally with their result, and the measure of step 8 of the recipe.

## Limits of this report

- The counts come from `git grep` on `upstream/preprod` on 15 December 2026. The patterns are approximate.
- I did not reread the body of each plugin, only the registry, `points.py`, `plugin_points.py`, the call points of the player, a few test files and `lancer.sh`.
- I did not measure the time or the reliability of the tests of plugins in CI.
- The inventory of the batches (sizes, subscriptions, readings of the connection) comes from `grep` on the sources of the plugins. Each batch checks it at step 1 of the recipe.

## References

- [Pattern: port, adapters and contract suite](motif-port-adaptateur.md)
- [Work plan of the refactoring](plan-de-travail-refactorisation.md)
- [Writing a plugin](plugins.md)
- [Decoupling memo, ports and adapters](memo-decouplage-ports-adaptateurs.md)
