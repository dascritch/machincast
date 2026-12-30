# Work plan of the refactoring

This plan orders the first wave of the epic [#738](https://github.com/dascritch/machincast/issues/738). Slices 1 to 5 follow the tickets [#771](https://github.com/dascritch/machincast/issues/771) to [#775](https://github.com/dascritch/machincast/issues/775), whose acceptance criteria are authoritative.

## Order of work

| Order | Slice | Ticket | Waits for | State on 14 December 2026 |
|-------|---------|--------|--------|--------------------------|
| 0 | Separate the tests playable in CI | to open | nothing | Merged, [PR #833](https://github.com/dascritch/machincast/pull/833) |
| 1 | GStreamer decoding DSL | [#771](https://github.com/dascritch/machincast/issues/771) | nothing | Ticket closed; smoke test on a computer and removal of the broad scenario in qualification |
| 2 | First repository of the scheduler and contract tests | [#773](https://github.com/dascritch/machincast/issues/773) | slice 0 | Merged, [PR #836](https://github.com/dascritch/machincast/pull/836) |
| 3 | Broadcast with a simulated engine and a virtual clock | [#772](https://github.com/dascritch/machincast/issues/772), then [#848](https://github.com/dascritch/machincast/issues/848) | [#773](https://github.com/dascritch/machincast/issues/773) | [#772](https://github.com/dascritch/machincast/issues/772) merged, [PR #862](https://github.com/dascritch/machincast/pull/862); [#848](https://github.com/dascritch/machincast/issues/848) to do from `preprod` |
| 4 | First event-driven transition of the player | [#774](https://github.com/dascritch/machincast/issues/774) | [#848](https://github.com/dascritch/machincast/issues/848) | To do |
| 5 | First Qt path decoupled from the business | [#775](https://github.com/dascritch/machincast/issues/775) | [#773](https://github.com/dascritch/machincast/issues/773) | Working file, draft [PR #838](https://github.com/dascritch/machincast/pull/838) |
| 6 | Precision of the contract measured by mutation | [#842](https://github.com/dascritch/machincast/issues/842) | [#773](https://github.com/dascritch/machincast/issues/773) | To do |
| 7 | Decoupling of the plugins and their tests | to open, one per batch | [#773](https://github.com/dascritch/machincast/issues/773); [#848](https://github.com/dascritch/machincast/issues/848) for the batches of the player | To do, [detailed plan](plugins-et-ports.md#work-plan-of-slice-7) |

Each slice starts from `preprod` and comes back to it through a PR, checked by the CI.
Slices 0 and 2 are merged: the following PRs start from `preprod`.
The full suite does not play as long as the refactoring is not finished; each slice is checked by `tests/integration_ci/` and its targeted scenarios.
Each slice moves into `tests/integration_ci/` the scenarios that no longer need the database once its port is set; the others stay in the full suite, which has PostgreSQL.
No PostgreSQL service enters the jobs of the PRs: only the contract suite touches a real PostgreSQL, through Testcontainers.

## Slice 0: separate the tests playable in CI

Part of the suite needs an audio interface and stays out of reach of a GitHub runner. This slice comes first: it gives the following ones a place where their tests play in CI.

1. An `integration-CI` category, in `tests/integration_ci/`, with the decoding DSL and the integration tests to come.
2. A GitHub Action dedicated to this category, in place of `gstreamer-decoding.yml`.
3. The separation between the tests played in CI and the smoke tests played on a development computer.
4. The sorting of the rest of `tests/` into large families.

[PR #833](https://github.com/dascritch/machincast/pull/833) deals with the four points.
The failures noted on the GitHub runner are followed by [#835](https://github.com/dascritch/machincast/issues/835).

## Slice 1: GStreamer decoding DSL

Ticket [#771](https://github.com/dascritch/machincast/issues/771). The DSL and its CI job are in `preprod` since [PR #779](https://github.com/dascritch/machincast/pull/779), the replacement coverage since [PR #830](https://github.com/dascritch/machincast/pull/830). The ticket is closed; [PR #866](https://github.com/dascritch/machincast/pull/866) shows the version of GStreamer in the job.

Left to do, in qualification:

- play the smoke test on a real computer;
- then remove the broad scenario of `audio_engine.feature`, during the qualification.

## Slice 2: first repository of the scheduler

Ticket [#773](https://github.com/dascritch/machincast/issues/773). An operation of the scheduler goes through a port limited to its needs. An in-memory repository and the PostgreSQL adapter pass the same contract suite.
This ticket sets the pattern that slices 3 and 5 take up: a `Protocol`, an in-memory fake, a PostgreSQL facade, and a contract suite played on both, PostgreSQL through Testcontainers.

## Slice 3: broadcast with a simulated engine and a virtual clock

Ticket [#772](https://github.com/dascritch/machincast/issues/772). A simulated engine conforming to the `Engine` protocol reproduces a channel blocked at start. The test advances a virtual clock and observes the next sound after the deadline. The production broadcast loop stays unchanged.

This scenario is the safety net of slice 4.
The net must go through the same code as production: no branch depends on the absence of a connection.
[PR #837](https://github.com/dascritch/machincast/pull/837) was closed without merging: its fixes showed that the core remained coupled to the database, through `if connection is not None` branches that bypassed the ports.
[PR #862](https://github.com/dascritch/machincast/pull/862), merged, delivers [#772](https://github.com/dascritch/machincast/issues/772) with the regressions of [PR #837](https://github.com/dascritch/machincast/pull/837) fixed. The in-memory fakes of the ports are in `tests/doubles/`.
The total cyclomatic complexity remains up by 128 compared with `preprod` from before the PR, of which about 72 for the double path of port and direct access.
Ticket [#848](https://github.com/dascritch/machincast/issues/848) starts from `preprod`, in three steps: the scheduler, the interruptions, then the broadcast. Removing the double path must lower this total.
At its end, `rundown.py` and `broadcast.py` have no more branch on the connection for the broadcast logic, and only the outputs and the plugins keep the connection.
The net of slice 4 comes with [#848](https://github.com/dascritch/machincast/issues/848).

## Slice 4: first event-driven transition

Ticket [#774](https://github.com/dascritch/machincast/issues/774). A short ADR chooses the transition, the order of the events, the handling of deadlines and the owner of the state. A transition is then driven by a typed event, checked in virtual time. The fate of the polling loop will be decided on the results of this pilot.

## Slice 5: first Qt path decoupled

Ticket [#775](https://github.com/dascritch/machincast/issues/775). A Qt card calls a service in pure Python, which returns a typed refusal. The Qt adapter translates its notifications into signals. The ticket asks to start with a native union; the `result` library is evaluated if the chaining of the validations justifies it.

## Slice 6: precision of the contract measured by mutation

Ticket [#842](https://github.com/dascritch/machincast/issues/842). `mutmut` mutates the pure code, `InMemoryRepository` and `repetition_of`, against its fast tests only.
A mutant that survives the contract suite shows a behaviour that the contract does not fix.
The fakes of [#772](https://github.com/dascritch/machincast/issues/772) enter the scope when their code is stabilised.

## Slice 7: decoupling of the plugins

Ticket to open for each batch. The plugins apply the pattern of slices 2 and 3: their state is injected, their payloads do without the connection, their rule is tested without a database and their SQL passes a contract suite.
The [report on plugins and ports](plugins-et-ports.md) analyses it and gives the detailed plan, batch by batch, for parallel work.

1. **Phase A, the foundation in the core.** The ratchet of the harness, `points` injected in `Scheduler`, the state of the virtual plugins injected in the interface, the contract suite of the points, the payloads of the player without a connection, the tests of the plugins without `sys.path` and a CI job for the tests of the plugins without a database.
2. **Phase B, one batch per plugin.** Fourteen plugins, one recipe, in two waves: twelve plugins without a test dependency, then `rerun` and `calendar`.
3. **Phase C, the closing.** The connection leaves the payloads of the interface, once the decision is taken on the unit of work of the cards, and the documentation of the plugins follows.

The batches of the player wait for [#848](https://github.com/dascritch/machincast/issues/848), which changes the same files.

## Decisions taken

- **PostgreSQL in the broadcast.** The test of [#772](https://github.com/dascritch/machincast/issues/772) does without PostgreSQL thanks to the extracted ports, their fakes and their contracts. [#773](https://github.com/dascritch/machincast/issues/773) therefore comes first.

## Points to settle

1. **Ticket of slice 0.** It does not have one yet.
2. **`result` library.** The [comparison](comparatif-bibliotheques-result.md) retains it. [#775](https://github.com/dascritch/machincast/issues/775) starts with a native union, and the repository of `result` is archived. The ticket prevails as long as the comparison is not reviewed.

## Outside this wave

- The separation of the player and of the analysis of the monitor is under study, [discussion 829](https://github.com/dascritch/machincast/discussions/829).
- Storage and system adapters belong to wave 2, [discussion 776](https://github.com/dascritch/machincast/discussions/776). The plugins enter this wave through slice 7.

## References

- [Decoupling memo, ports and adapters](memo-decouplage-ports-adaptateurs.md)
- [Events and test strategy](refactoring-evenements-et-tests.md)
- [Architecture of the services](architecture-services.md)
- [Comparison of the Result libraries](comparatif-bibliotheques-result.md)
- [Plugins and ports: coupling and testability](plugins-et-ports.md)
