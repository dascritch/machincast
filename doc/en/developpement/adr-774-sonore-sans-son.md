# ADR 774: an on-air sound that no longer gives any sound

- **Status**: proposed on 30 December 2026, accepted by the merge of its PR.
- **Ticket**: [#774](https://github.com/dascritch/machincast/issues/774), fourth slice of [#738](https://github.com/dascritch/machincast/issues/738).
- **Discussions**: [architecture decisions](https://github.com/dascritch/machincast/discussions/739), [event-driven architecture](https://github.com/dascritch/machincast/discussions/741), [threads and locks](https://github.com/dascritch/machincast/discussions/743).

## Context

The broadcast moves forward in steps, twenty times per second. At each step, `Broadcast` looks at the state of the tracks, decides and acts in the same methods.
So a decision cannot be checked without running a broadcast, and the order of the events of one step can only be read in the order of the lines.

A first transition driven by an explicit event is needed, small enough to be reviewed, and already protected by tests.

## Decision

### The transition

**The on-air sound no longer gives any sound.** Three events lead to it:

| Event | What happened | What becomes of the sound |
| --- | --- | --- |
| `Blocked` | The player of a file did not start within the guard delay | It leaves the air to the next sound |
| `Frozen` | A stream has given no sound since the guard delay | It leaves the air to its fallback, and will be reconnected |
| `DeadAir` | A dead air, in a file or a stream | It stays on air, and the incident is noted; with the switch to the fallback, it leaves, and the track of a stream keeps listening |

It was chosen for four reasons:

- it already has its safety net in virtual time, the blocked track of [#772](https://github.com/dascritch/machincast/issues/772);
- its three causes can fall in the same step: the order matters, and can be checked;
- two of its events are deadlines;
- it touches no direct access to the database: no port has to be created.

`machincast.player.loss_rules` holds the rule, in pure Python and without state:

- `observed(playback)` reads the track, and gives at most one event;
- `transition(loss, parameters, fallback=…)` returns what follows, a frozen value: `Leaves` (the sound leaves the air) or `Stays` (it stays on air).

`Broadcast._follow_loss` makes the link: it asks for the event, then applies the transition.

### The order of the events

Within one step, from first to last:

1. the messages of the engine, and the tracks finished or in error: a sound that ends in this step is not lost;
2. the loss of the on-air sound, a single event per step:
   1. `Blocked` for a file, `Frozen` for a stream;
   2. `DeadAir`, only if the track is neither blocked nor frozen: a lost track cannot keep listening;
3. the requests of the interface and of the intranet: an interruption was aimed at the sound that has just left, so it is refused, and the next sound is not interrupted in its place;
4. the decision of the schedule: an event that starts in this step takes the air, and the lost play keeps its incident, without a clean cut.

This is the order the broadcast already had. It is now written down, and each line has its test.

### The deadlines

- The guard delay, ten seconds, is a constant of the rule (`loss_rules.GUARD_DELAY`).
- The engine measures it, with the monotonic clock of the workstation: a change of time does nothing to it.
- A deadline is noticed at the first step that follows it. The event takes the time of that step, never the theoretical time of the deadline.
- If the loop is late, the event comes late, once only. Nothing is caught up.

### Who owns the state

- The thread of the broadcast loop alone owns the state of the air: the current sound, the probe, the planned sounds.
- For this transition, `Broadcast._leave_air` is the only one to write it. The requests of the interface write it too, through `Interruptions`, in the same thread.
- The rule receives nothing to modify: it reads, and returns a frozen value.
- The engine keeps the state of its tracks. The threads of GStreamer do not touch it: they post messages, which `handle_messages` reads in the thread of the loop.
- This slice adds, removes and moves no lock: there is none on this path.

## Consequences

- The air does not change: same incidents, same texts, same times.
- A transition is checked without a broadcast, a database or GStreamer (`tests/integration_ci/test_loss_rule.py`); the order and the deadlines, in virtual time (`tests/integration_ci/test_loss_simulated.py`).
- The architecture check refuses Qt and GStreamer in `loss_rules`, even through another module ([rule 12](../regles/architecture.md#layers)).
- A new cause of loss is added to the `Loss` type: `mypy` then refuses a transition that forgets it.

## What the pilot says about the polling loop

The fate of the loop remains a separate decision. The pilot brings three findings to it:

- **Source and rule are separated.** Replacing the loop with an event queue would change who calls `observed`, not the rule nor its tests.
- **Two events out of three are absences.** Nothing signals a player that does not start, or a stream that goes silent: without a loop, each track would need a timer, to arm and to cancel.
- **The order comes from the loop.** It handles everything in a single thread, in a fixed order. A queue would have to guarantee the same order for events that fall together.

Nothing here calls for removing the loop. The question will come back once other transitions have followed the same path.
