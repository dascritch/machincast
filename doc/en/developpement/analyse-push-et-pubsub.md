# Push module and Pub/Sub libraries

[Development guide](README.md) › Push module and Pub/Sub libraries

This document analyses the architecture of the [`push`](../../../plugins/push/README.en.md) plugin after its move into `Machin_cast` ([#936](https://github.com/dascritch/machincast/issues/936), [#1124](https://github.com/dascritch/machincast/issues/1124)) and the extraction of the sending-mode port ([#1138](https://github.com/dascritch/machincast/issues/1138)).
It then compares this design with open-source publish/subscribe (*Pub/Sub*) libraries and brokers.

## 1. Architectural role in MachinCast

Broadcasting on-air information relies on two distinct stages:

1. **An upstream internal event bus.**
	`Machin_player` publishes its Protobuf state on its Unix socket.
	`Machin_cast` ([#1120](https://github.com/dascritch/machincast/issues/1120), [§ 14.25](../spec/14-plugins/14.25-points-extension-cast.md)) reads this continuous stream, detects transitions (`cast.air_start`, `cast.event_start`, `cast.sound_start`, `cast.grid_reread`, `cast.air_stop`) and notifies subscribers through `machincast.plugins.points.Points.notify` on a dedicated thread.
2. **A downstream materialised-state exporter (`machincast_push`).**
	Subscribed to the `cast.*` points, the plugin computes a complete snapshot of the antenna or schedule, renders formatted files through Jinja2 and delivers them to passive partners ([§ 14.14](../spec/14-plugins/14.14-push.md)).

```mermaid
flowchart LR
	player["Machin_player"] -- "Unix socket (Protobuf)" --> cast["Machin_cast"]
	cast -- "Points.notify (cast.*)" --> pusher["Pusher (2 s debounce)"]
	pusher -- "AirRepository" --> antenna["Antenna + sandboxed Jinja2"]
	antenna -- "byte diff (Pusher.sent)" --> worker["Worker per destination (last-value)"]
	worker -- "Transport port" --> http["Http / Local / php_implant…"]
```

## 2. Internal operation of `machincast_push`

### Model and storage (`model.py`, `push_repository.py`, `push_postgres.py`)

Two immutable entities persist as JSON in the core `parameters` table, behind the `PushRepository` port ([#916](https://github.com/dascritch/machincast/issues/916)):

- **`Publication`**: binds a trigger (`on_air` or `grid`), a list of documents (Jinja2 `template` or local `file` path up to 10 MiB, MIME type, target encoding, XML escaping level) and a static list of destination keys.
- **`Destination`**: defines the sending mode (`transport`), the address, the retry count (`1` to `10`, `3` by default), the fixed delay between attempts (`0` to `300` s, `10` s by default), an open `settings` mapping specific to the mode, and `secrets` encrypted by `pgcrypto` with the `parameters.key` key from `machincast.toml`.

### Scheduling, deduplication and queues (`pushing.py`, `sending.py`)

- **Temporal debouncing.**
	`Pusher._schedule` starts a 2-second `threading.Timer` (`SETTLE`) per trigger.
	An event start immediately followed by its first sound triggers a single database read and a single rendering pass.
	A clock thread also triggers `grid` every hour (`GRID_REFRESH = 3600` s) ([#303](https://github.com/dascritch/machincast/issues/303)).
- **State-fingerprint filtering.**
	`Pusher.sent` keeps in memory the `(content, destination)` pair for each `(publication, destination, filename)` triplet.
	Only documents whose rendered bytes or destination settings have changed enter the sending queue.
- **One thread per destination and intermediate-state overwriting (*last-value queue*).**
	Each destination runs its own daemon `Worker` thread.
	Its `waiting` queue is indexed by publication name (`dict[str, Work]`).
	When a new batch arrives for a publication already waiting, `merged()` replaces each queued file with its latest version ([#788](https://github.com/dascritch/machincast/issues/788)).
	Queue depth remains bounded by the number of active publications.
- **Hot reload and retries.**
	`sending.deliver` repeats delivery at a fixed interval until the first success.
	Before each attempt, `deliver_queued` reloads the destination from the database via `current()`: an address or secret updated in the interface applies on the next attempt, and deleting the destination aborts delivery cleanly (`Withdrawn`).
	After final failure, `deliver` removes the files from `Pusher.sent` so they are sent again on the next trigger, and `Incidents` logs at most one `push failed` entry per hour and per subject.

### Domain rendering and `Transport` port (`rendering.py`, `charsets.py`, `transport.py`)

- **Sandboxed rendering and broadcast formats.**
	`rendering.py` runs Jinja2 inside `SandboxedEnvironment` with `StrictUndefined` over the `Antenna` aggregate.
	It applies public-hiding rules, folds `text/calendar` lines at 75 UTF-8 bytes per RFC 5545, and encodes outputs into hardware character sets (`iso-8859-15`, `ucs-2`, `utf-16`, `windows-1252`, `cp437`, with or without BOM, [#826](https://github.com/dascritch/machincast/issues/826)).
- **Extensible `Transport` port.**
	`machincast_push.transport.Transport` exposes delivery (`attempt`), the Qt settings form (`panel`), filename validation (`refusal`), trial diagnostics (`advice`) and menu warnings (`notice`).
	The plugin ships `Http` (`urllib.request`, 10 s timeout, 3xx redirection refusal [#1143](https://github.com/dascritch/machincast/issues/1143), Basic, Bearer or custom-header authentication) and `Local` (atomic write via `os.replace` in `/tmp`).
	Other plugins register additional modes on `push.transports`, such as [`php_implant`](../../../plugins/php_implant/README.en.md) ([§ 14.26](../spec/14-plugins/14.26-implant-php.md)), which sends all documents of a publication in a single Ed25519-signed request.

## 3. Comparison with an open-source Pub/Sub library

Two open-source families serve as reference points in the Python ecosystem:

- **In-memory event buses** (`blinker`, `PyPubSub`): cover the same scope as `machincast.plugins.points.Points` inside a single process.
- **Network brokers and messaging engines** (`pyzmq` / ZeroMQ, `nats-py`, Redis Pub/Sub and Streams, `aio-pika` / RabbitMQ, or outbound webhook engines such as Svix).

| Criterion | `machincast_push` | Open-source Pub/Sub library or broker |
| --- | --- | --- |
| **Subscription declaration** | Centralised: the team configures publication-destination pairs in PostgreSQL. | Decentralised: each consumer connects and subscribes to its topics (`SUBSCRIBE`). |
| **Message semantics** | Complete state materialised at time T (ready-to-serve XML, HTML, JSON, ICS, JPEG files). | Timestamped discrete event carrying a raw payload (JSON, Protobuf, bytes). |
| **Recovery after network outage** | State compaction (*last-value*): intermediate versions overwrite each other in `Worker.waiting`; only the current live state is sent upon recovery. | FIFO log (Streams, JetStream, AMQP) replaying every missed event in order, or total loss (unpersisted Redis Pub/Sub). |
| **Routing and deduplication** | Static destination list per publication and strict byte comparison (`Pusher.sent`). | Hierarchical wildcard topics (`cast.sound.*`), automatic *fan-out* and consumer load-balancing groups. |
| **Queue persistence** | `Machin_cast` process RAM only. | Optional disk write-ahead log (WAL) surviving sender restarts. |
| **Retry policy** | Bounded retry count with constant period (`delay`), incident logs capped at 1 per hour. | Exponential backoff with jitter, `ACK`/`NACK` acknowledgements, Dead Letter Queue and replay. |
| **I/O model** | Outbound push to passive servers, one thread per destination, synchronous `urllib` requests without TCP/TLS pooling. | Persistent TCP or WebSocket connections, asynchronous multiplexing (`asyncio`), high throughput. |
| **Domain transformation** | Built-in: sandboxed Jinja2 templates, on-air hiding, RDS/DAB+ encodings, RFC 5545 folding, encrypted secrets and Qt window. | Out of scope: transports opaque bytes. |

## 4. Fit with radio broadcasting and technical limits

### Needs addressed directly by `machincast_push`

- **Passive receivers and broadcast hardware.**
	An RDS encoder, a DAB+ multiplexer or shared web hosting expects an active file upload encoded in its target character set (`iso-8859-15`, `ucs-2`), with no client daemon able to subscribe to a broker.
- **Freshness of on-air display.**
	After a twenty-minute network outage, sending only the current track avoids displaying already finished songs one after another to listeners.
- **Isolation of real-time audio.**
	Separating `Machin_player` from `Machin_cast`, combined with one `Worker` thread per destination, ensures that a slow or unreachable partner leaves audio playback untouched.

### Technical limits compared with a dedicated Pub/Sub component

1. **Volatile state across `Machin_cast` restarts.**
	`Pusher.sent` and `Worker.waiting` live in RAM.
	Restarting `Machin_cast` resends active publications once even when partners already hold identical bytes, and drops pending retries.
2. **Head-of-line sharing across publications for the same destination.**
	A single `Worker` handles all publications targeting a given destination.
	A `grid` publication stuck in a long retry cycle delays an `on_air` update to that same destination until its attempts finish.
3. **Constant-delay retries and ephemeral HTTP connections.**
	Each HTTP document opens a fresh TCP/TLS connection via `urllib.request`, and retries run at a fixed interval without exponential backoff or jitter.
4. **Sequential multi-document HTTP delivery.**
	`Http.attempt` sends a publication's documents one by one and stops at the first failure; the next attempt resends the entire sequence from the first file (whereas `php_implant` bundles all files in one request).
5. **No exhaustive event log.**
	The 2-second debounce window and `merged()` compaction discard rapid or outage-time intermediate transitions.
	Exhaustive track-by-track archiving to an external system requires a persistent queue with *at-least-once* event delivery.
