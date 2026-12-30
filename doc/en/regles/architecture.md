# Architecture rules

To read before any change to `src/` or `plugins/` ([#738](https://github.com/dascritch/machincast/issues/738)).
These rules take up the decisions already applied since [#773](https://github.com/dascritch/machincast/issues/773).
The why and the examples are in the [port, adapters and contract suite pattern](../developpement/motif-port-adaptateur.md) and the [decoupling memo](../developpement/memo-decouplage-ports-adaptateurs.md).

The existing code does not follow these rules everywhere yet.
A change must not widen the gap: the architecture check of the harness counts the gaps and refuses a PR that adds one.
An example of existing code is not a permission.

## Vocabulary

| Term | What it is | Where |
| --- | --- | --- |
| Entry point | The module that starts a binary, reads the configuration, opens the connections and builds the objects | `__main__.py` of each binary |
| Port | A typed `Protocol`, limited to the operations the code needs | `*_repository.py`, next to the code that uses it |
| Adapter | The implementation of a port on a technology: PostgreSQL, GStreamer, Qt, file system | `*_postgres.py`, `queries.py`, `queries/` |
| Fake | An in-memory adapter, for the tests | `tests/doubles/` |
| Business rule | A function or a class that decides, without input-output | `shared/*_rules.py`, `rule.py` of a plugin, or a business module |

## Database

1. **Only the adapters and the entry points touch the database.** A module imports `psycopg`, `machincast.database` or a `queries` module only if it is an adapter or an entry point.
2. **Business code receives a port, never a connection.** A new function outside the adapters takes no `connection` parameter. It receives the port it needs, through its constructor or its parameters.
3. **No optional connection.** No `if connection is not None`, no `assert connection is not None`, no double path between a port and a direct access. The port replaces the connection, in production as in test.
4. **A new access to the data creates or extends a port.** The port comes with three pieces: its PostgreSQL adapter, its fake in `tests/doubles/` and a contract suite in `tests/contrat/`, played on the fake and on PostgreSQL through Testcontainers. The existing repositories are incomplete: creating one or extending one is first discussed with the author of the ticket ([repositories and ports](base-de-donnees.md#repositories-and-ports)).
5. **The SQL stays in the adapters.** An adapter holds no business rule: it reads, writes, and returns typed values.
6. **A transaction belongs to the highest-level caller.** That is the entry point, or the service that coordinates an action. A port does not open it without its caller knowing.
7. **The tests of a business rule do without PostgreSQL.** They use the fake. A test that asks for `empty_database` checks an adapter or a complete path, never a rule.

## Dependencies and global state

8. **Dependencies are injected.** A class receives its collaborators through its constructor: ports, clock, `points` of the plugins, state of the plugins. It does not read them in a module variable.
9. **`plugins.active()` is only read in the entry points.** A window, a service or the scheduler receives `points` or the state of the plugins as a parameter.
10. **A virtual plugin is tested through an injected object**, never through an `enabled("…")` call in the code of a window ([#374](https://github.com/dascritch/machincast/issues/374)).
11. **The clock and chance are injected** (`machincast.clock`, `machincast.randomness`), for the tests in virtual time.

## Layers

12. **Business code imports neither Qt nor GStreamer.** Qt is only imported in `interface/`, GStreamer only in the modules that read or play sound. A business rule imports neither.
13. **Binaries do not import each other.** `player/`, `indexer/` and `webserver/` do not import `interface/`, and conversely. Shared code goes in `shared/`.
14. **`shared/` depends on no binary.**
15. **A plugin depends on the extension points and on ports, not on the internal modules of the core.** It receives in the payload the values it needs, or a limited read function, such as `last_play`. The connection in a payload is a legacy, not to be extended ([plugins and ports](../developpement/plugins-et-ports.md)).

## Documentation

16. **A code example in a guide follows these rules.** If a guide shows existing code that does not follow them, it says so, and points to this page.

## Verification

`python -m harness.architecture` counts the gaps to these rules and compares them to the reference of `preprod`.
The check is played by the CI and by `bin/Machin dev-test`.
This check is to come ([#906](https://github.com/dascritch/machincast/issues/906)).

A PR that adds a gap fails.
If the gap is unavoidable, the PR updates the reference and explains why in its description.

Starting point on 16 December 2026, outside adapters and entry points, in `src/machincast`:

| Gap | Number |
| --- | --- |
| Files that import the database | 82 |
| Functions that take a `connection` parameter | 262 |
| `connection is None` or `is not None` tests | 15 |
| `enabled("…")` calls | 5 |
| Files of a binary that import another binary | 17 |
