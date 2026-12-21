# Refactoring: event-driven architecture, decoupling and testing strategy

This document describes the architectural target of MachinCast, the decoupling between the business domain and the Qt interface, and the refactoring path of the tests.

---

## 1. Rationalising the event-driven approach

### 1.1 Limits of the current sequential model
The playout engine (`broadcast.py`) currently works by periodic polling. An infinite loop runs the `step()` method every 50 milliseconds. This polling imposes:
* A constant consumption of processor cycles to query unchanged states.
* Risks of time drift when the load rises.
* The insertion of fixed real waits (`time.sleep`, `quiet()`, `settle()`) in the test suite to observe the changes of state.

### 1.2 Targeted reactive model
The event-driven approach structures the broadcast around a finite-state machine driven by discrete events.

The domain defines immutable and strongly typed events:
* `TrackStarted`: actual start of the playback of a track.
* `CrossfadeThresholdReached`: crossing of the transition point.
* `TrackCompleted`: normal end of a file or of a stream.
* `DeadAirDetected`: detection of a prolonged silence under the configured threshold.
* `StreamInterrupted`: loss of the network stream on a remote input.
* `ScheduleCutRequested`: priority start of a scheduled event.

The audio engine and the timers emit these events into an ordered queue. The broadcast manager consumes each event and applies the associated on-air transitions.

---

## 2. Qt / domain decoupling

### 2.1 Isolating the domain
The business domain gathers the on-air rules, the scheduling of the grid (`rundown`), the management of the rotations of the banks and the computation of the crossfades.

Technical constraints of the domain:
* Pure Python code.
* No import at all of graphical frameworks (`PySide6`).
* No direct infrastructure drivers (`psycopg`, `gi.repository.Gst`).
* Outbound communication made exclusively through ports (`Protocol` interfaces).

### 2.2 Role of the Qt adapter
The Qt graphical interface acts as a peripheral input/output adapter:
* **User → domain direction**: the graphical actions (clicks, shortcuts) call commands of the domain.
* **Domain → interface direction**: a technical adapter listens to the events of the domain and converts them into Qt signals (`Signal`).
* The Qt widgets bind only to the Qt signals. The presentation logic stays independent of the audio loop.

---

## 3. Impact on the testing strategy

### 3.1 Removing the blocking waits
The event-driven architecture transforms the execution of the tests:
* **Removal of `quiet()`**: the time assertions run on a virtual event queue. The test moves the simulated clock to the target point and checks the absence of an event immediately.
* **Removal of `settle()`**: the tests of the domain handle synchronous queues. The result is available as soon as the event is processed.
* **Precise interface tests**: the Qt scenarios use `qtbot.waitSignal()`, resuming as soon as the graphical signal is actually emitted.

### 3.2 Hierarchy of the tests
1. **Unit and sociable tests of the domain**:
   * Pure in-memory execution.
   * Use of an `InMemoryAudioStub` and of an `InMemoryRepository`.
   * Execution speed: less than two seconds for all the business scenarios.
2. **Contract tests**:
   * A same test suite validates the interface contract for the in-memory stub and for the real adapter.
3. **Infrastructure integration tests**:
   * Validation of the PostgreSQL adapter through Testcontainers.
   * Validation of the GStreamer adapter through a dedicated, isolated suite.
4. **Graphical interface tests**:
   * Validation of the PySide6 windows with `pytest-qt` on a mocked state.

---

## 4. Refactoring plan: what to do first?

To make the code safer and quickly unblock the CI, the refactoring follows a strict order of dependencies.

### Priority 1: extracting the domain and creating the stubs
This step brings the fastest return on investment without modifying the production playout engine.
1. Define the data ports (`ScheduleRepository`, `SoundRepository`, `AirplayRepository`) as `typing.Protocol`.
2. Develop the `InMemoryRepository` implementation.
3. Write the contract test suite for these repositories.
4. Extract the scheduler (`rundown.py`) so that it consumes these repositories instead of the `psycopg` connection.
5. Validate the scheduling tests with the in-memory stub: instant execution without a database.

### Priority 2: virtual time and AudioStub
1. Formalise the `AudioPort` port.
2. Enrich the existing simulated engine into an `InMemoryAudioStub` able to record the orders of crossfade and of playback.
3. Replace the inheritance of `AudioEngine` in `tests/broadcast_steps.py` by the injection of this audio stub.
4. Remove the real time waits in the broadcast scenarios.
5. Integrate this fast suite into a first GitHub Actions workflow.

### Priority 3: event-driven state machine in the domain
1. Define the internal event bus and the event types of the domain.
2. Convert the logic of `Broadcast.step()` into event handlers.
3. Replace the loop clocked at 50 ms by a blocking wait on the event queue in the execution thread.

### Priority 4: decoupling the Qt interface
1. Create the ViewModel / Presenter layer between the PySide6 views and the domain.
2. Replace the direct SQL queries of the cards by calls to the repositories.
3. Migrate the graphical tests to `qtbot.waitSignal()`.

### Priority 5: complete continuous integration with Testcontainers
1. Create the PostgreSQL test container to validate `PostgresRepository`.
2. Configure the integration test job in the CI.
