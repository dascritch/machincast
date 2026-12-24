# Rules — Database

To read before touching the schema, the queries or the privileges.
Full model: [spec § 3](../spec/3-base-de-donnees.md).
Where the code touches the database: only in the adapters (`queries.py`, `queries/`, `*_postgres.py`) and the entry points, behind a port ([architecture rules](architecture.md#database)).

## Repositories and ports

The existing repositories, `ScheduleRepository`, `SoundRepository` and `AirplayRepository` (`player/*_repository.py`), cover the needs of the tickets that created them ([#772](https://github.com/dascritch/machincast/issues/772), [#773](https://github.com/dascritch/machincast/issues/773)).
They are incomplete, and may lack an operation for a new need.
The `PrepareRepository` port (`prepare/prepare_repository.py`, [#372](https://github.com/dascritch/machincast/issues/372)) gives Machin prepare the production database: the plan of what the scenario creates, the resuming of an activity and the reset.

- A need that no port covers allows extending an existing port or creating one.
	It never justifies a workaround through a `connection` or a direct query outside an adapter.
- **Before coding, it is discussed with the author of the ticket**, in the ticket or in the PR, before writing the adapter.
	The proposal gives the name of the port, its operations and their signatures, the caller that uses it, and the answers to the questions below.
	An agent makes the proposal, then waits for the answer.
- The questions to ask:
  - **Decoupling.** The port exposes nothing of PostgreSQL: no connection, no cursor, no raw row, only typed values.
	It only holds the operations that its caller needs.
  - **Consistency.** Does the operation belong in an existing port, of the same domain and the same caller?
	It takes up the naming, the return types and the way of reporting an absence (`None`, `Result`) of the neighbouring ports.
	A port answers the need of a caller; it does not copy a table.
  - **SOLID.**
    - Single responsibility: one port per role.
    - Open-closed: a new adapter is added without touching the caller.
    - Substitution: the fake and the PostgreSQL adapter pass the same contract suite.
    - Interface segregation: several small ports are better than one big repository, and a caller depends on no operation it does not use, like `SequenceNames` that `ScheduleRepository` inherits.
    - Dependency inversion: the port is declared next to its caller, and the adapter depends on it.
  - **Clean Code.** An operation bears a business name (`last_play_of_banks`, `played_via_bank`) and does one thing.
	It takes no boolean argument that changes its behaviour.
	The SQL and the business rule stay in separate modules.
- An extension or a new port comes with its three pieces: its PostgreSQL adapter, its fake in `tests/doubles/` and its contract suite in `tests/contrat/` ([pattern](../developpement/motif-port-adaptateur.md)).

## Principles

- PostgreSQL, access through a local Unix socket with psycopg 3.
- **Peer** authentication: each role corresponds to a system user.
- Two databases with a strictly identical schema: production and test.
- **Properties** ([#607](https://github.com/dascritch/machincast/issues/607)): a property of its own to an element, with no query that looks for it or sorts it on a large scale, goes into its `properties` column (`jsonb`, always an object) rather than into a new column.
  A reference to another element stored there keeps, through a trigger, the guarantee of a foreign key, and has its index (`events.properties` → `end_fallback_event`).
  A plugin stores its properties there under the key of its name; creating a table or a column for a plugin is first asked of the maintainer.
- **Volume** ([#390](https://github.com/dascritch/machincast/issues/390)): a processing that goes through sounds, plays or rows of the log must cost neither one query per row, nor the memory of all the rows at once, for 100,000 sounds as for 10.
  - One query per row in a loop is replaced by a single query: `DELETE … USING … RETURNING`, `INSERT … SELECT`, a count computed by the database (`count(DISTINCT …)`) rather than rows brought back to be counted.
  	What a loop must know of the database is read once before it (`directories._attached_files`).
  - `fetchall()` returns a list of all the rows; iterating the cursor on the client side changes nothing, psycopg having already received the whole result at the `execute`.
  	A result that grows with the database is read in batches, sorted by identifier, each in its transaction (`check._sounds`, `check.BATCH`, `WHERE id > %s ORDER BY id LIMIT %s`).
  	A named cursor, on the server side, does not fit when each row has its own transaction on the same connection: it closes at the first `COMMIT`.
  - A scenario checks it by counting the queries (`directories.feature`, « en comptant ses requêtes »).

## Where to write a query

([#442](https://github.com/dascritch/machincast/issues/442), [#583](https://github.com/dascritch/machincast/issues/583))

All the queries of a binary are in its queries module: what each role reads and writes can be reviewed at once, to compare with the matrix of [`roles.feature`](../../../tests/features/roles.feature).

| Binary | Module |
| --- | --- |
| `Machin_player` | `src/machincast/player/queries.py` |
| `Machin_indexer` | `src/machincast/indexer/queries.py` |
| `Machin_webserver` | `src/machincast/webserver/queries.py`: the API and the sessions |
| `Machin_interface` | the `src/machincast/interface/queries/` package, one module per entity |
| Administration: `Machin purge`, `Machin maintenance-db`, `Machin restore-db`, `Machin grant-read`, the personal sounds of `install.sh --service` | `src/machincast/admin_queries.py` |
| Common to several binaries: the grid, the previous start of a binary | `src/machincast/shared/queries.py` |

- Elsewhere, neither `execute`, nor SQL string; only `database.open_connection` takes on the role (`SET ROLE`).
	A scenario of `base.feature` checks it: it looks for each call to `execute` or `executemany`, and each string that starts with an SQL keyword in capitals (`SELECT`, `UPDATE`…); a docstring therefore does not start with one of them.
	The migrations are `.sql` files, outside this rule.
- These modules import neither Qt nor GStreamer: a function takes the connection and its parameters, runs a query, and returns its rows as they are, or what it changed; the caller builds its objects from them.
	They can be tried without opening a window or a pipeline.
- Transactions stay with the caller, which chains in the same transaction what must be (a `FOR UPDATE` reread then its write, an advisory lock then what it protects); only the reads of the API (`intranet/queries.py`, `_rows`) open their own.
- **Interface**: always in a `with connection.transaction()` block, even for a simple read ([#560](https://github.com/dascritch/machincast/issues/560)): the connection of the interface is not in autocommit, and a query outside a block opens a transaction that nothing commits; each following block is then only a savepoint in it, and what the interface writes is only committed when it closes.
	The scenarios of the interface check it by closing its connection (`database_fixtures.close_checked`).
	The modules of the interface (`deletion`, `groups`, `adding`, `airplay`, `background_programming`, `sessions`…) keep their logic, and call `interface/queries/`.
- **Broadcasting**: `broadcast` runs nothing itself, like the other modules of the binary.
- **Shared**: what the interface and the broadcasting compute the same way, without Qt nor GStreamer (`grid`, `fades`, `no_repeat`), and what the interface and the intranet draw the same way (`side_by_side`, [#580](https://github.com/dascritch/machincast/issues/580)), is in `src/machincast/shared/`.
	The interface imports neither `broadcast`, nor `engine`, nor `rundown` (`base.feature`).
- **Scheduler**: it reads its data through its port `ScheduleRepository` (`src/machincast/player/schedule_repository.py`), limited to the operation it calls.
	`PostgresRepository` (`schedule_postgres.py`), the default adapter, delegates to the existing functions without changing the SQL.
	A new read of the scheduler goes through the port, and the suite `tests/contrat/` checks it on each adapter.
- A table or column name that enters a query is a constant of the code, never an input; a value always goes as a parameter.

## Joins, views and indexes

([#780](https://github.com/dascritch/machincast/issues/780))

- A join is explicit: its condition is always written, in an `ON`, and a join without a condition is a `CROSS JOIN`, never a comma in `FROM`.
	Neither `NATURAL JOIN`, nor `JOIN … USING`: the join then depends on the names of the columns, and a column added or renamed later can change it without the query having been touched.
	A scenario of `base.feature` checks it in the whole repository, tests and migrations included.
- A join that comes back in three queries or more becomes a view, created by a migration.
	Look at the [views of the specification](../spec/3-base-de-donnees.md#views) before writing a join.
	What comes back is a rule: where the address of a sound is, what the list of an event plays, which event lends its name to a play.
	Following a foreign key for a few columns (`JOIN sounds s ON s.id = x.sound_id`) is not one, even written often: the view would be as long to call.
- A view is written `WITH (security_invoker = true)`, to read its tables with the privileges of whoever queries it, and its migration opens it to the roles that read all of its tables.
	A migration that drops a column read by a view, or changes its type, first drops the view, then creates it again, with its privileges.
- An index answers a measure: the PR gives the plan of the query (`EXPLAIN (ANALYZE, BUFFERS)`) before and after it, on a database with the volumes of a radio station, 100,000 sounds and a year of airplay.
	The condition of a partial index does not name `sounds.state`, which changes often: each change of state would rewrite every index of the sound.
- Thousands of rows are compared with a long list of identifiers by `= ANY(%s::bigint[])`.
	Without this type, psycopg sends shorter integers, which PostgreSQL compares one by one with each row instead of hashing them: saving a bank of 50,000 sounds took 5 seconds instead of a quarter of a second.

## Migrations

- Every change of schema goes through a **yoyo-migrations** migration versioned in `src/machincast/migrations/` (`NNNN.name.sql` and its rollback `NNNN.name.rollback.sql`).
	Never a manual change, never a change to an already merged migration: a new one is added.
- Only exception, before any going into production: the migrations were merged into a single one, the first four ([PR #70](https://github.com/dascritch/machincast/pull/70)), then the next three, among which the `fallback` priority ([PR #90](https://github.com/dascritch/machincast/pull/90)), then the next two, « do not repeat » bank and sequences ([PR #100](https://github.com/dascritch/machincast/pull/100)), then the next fourteen, from `0002` to `0015`, before the project was really in use ([#314](https://github.com/dascritch/machincast/issues/314)).
	This single migration was then rewritten with English names, under the name `0001.initial-schema` ([#358](https://github.com/dascritch/machincast/issues/358)).
	A database of the old schema, with French names, is no longer recognised ([#384](https://github.com/dascritch/machincast/issues/384)): none will be updated before 1.0.0, it is recreated.
	The migrations `0002` to `0007` then joined it, MachinCast being still in alpha ([#381](https://github.com/dascritch/machincast/issues/381)): a database where they were applied keeps the same schema, and they are no longer rolled back.
	Until the end of the alpha, such a merge remains possible, on request; afterwards, each change is a new migration.
- Enumerated values are PostgreSQL `ENUM` types.
	Adding a value is done by `ALTER TYPE … ADD VALUE` in a new migration; a value cannot be removed without recreating the type.
- The non-critical metadata of a sound go into the `music_metadata` JSON object, without migration; only the data used by the broadcasting or the filters become columns.
- Text typed by hand: `varchar(255)` (constant `SHORT_TEXT_LENGTH` of `machincast.database`).
	Path, URL or free message: `text`.
- Every new constraint comes with a scenario that checks that it refuses what it must refuse.
- A migration that transforms existing data comes with a scenario that applies the earlier migrations, inserts data, applies the migration and checks the conversion.
- Rolling back a migration also rolls back all those that follow it, which may depend on it.
- A migration must be able to apply to both databases without modification.

## Privileges

The table of the privileges per binary is in [spec § 3.2](../spec/3-base-de-donnees.md#32-roles-and-privileges).
It is applied twice:

1. in the database, by the `GRANT`s of the migrations, `0001.initial-schema` first, to the roles `machincast_player`, `machincast_indexer` and `machincast_interface`, then `0005.api-users` to `machincast_webserver`, the intranet server ([#537](https://github.com/dascritch/machincast/issues/537));
2. in the code: each binary only runs the queries allowed to its role.

Rules:

- A binary always opens its connection with `machincast.database.open_connection(socket, database, Role.…)`, never with `psycopg.connect` directly: without `SET ROLE`, the user has no privilege.
	Only exceptions, the operations of the owner of the database: the migrations (`machincast.installation`) and `Machin_maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127)), whose `VACUUM` and check of the roles require the account itself, and which neither read nor write any data of the tables, except their starts and their ends in the log ([#341](https://github.com/dascritch/machincast/issues/341)); `Machin_backup-db` and `Machin_restore-db` ([#347](https://github.com/dascritch/machincast/issues/347)), which back up and reimport the whole database, through `pg_dump` in text SQL, which `psql` replays ([#922](https://github.com/dascritch/machincast/issues/922)), into an empty database only; and `Machin_purge` ([#268](https://github.com/dascritch/machincast/issues/268)), the only program that erases rows of `airplay` and `log`, which no role can do.
- Every operation that modifies the database outside the on-air binaries (schema, optimisation) is preceded by a backup, and stops if it fails; a backup is never erased by MachinCast.
- Every connection is closed explicitly, through a `with`, including that of a yoyo backend: left to the garbage collector, it can exhaust the connections of the server ([#78](https://github.com/dascritch/machincast/issues/78)).
	Two scenarios of `schema.feature` check it for the migrations, with the garbage collector suspended.
- Every change of privileges goes through a new migration and through the matrix of [`tests/features/roles.feature`](../../../tests/features/roles.feature), which checks each operation of each role on each table.
- A new table is accessible to no role as long as a migration does not grant it privileges.

Sensitive points:

- `Machin_player` only writes the `state` field in `sounds`, to set it to `expired`.
	In `airplay` and `log`, it only does inserts.
	In `parameters`, it only writes at its start, the parameters of `machincast.toml` more recent than the database, without deleting any ([#123](https://github.com/dascritch/machincast/issues/123)).
- `Machin_indexer` only writes in `sounds` and `bank_sounds`, the single `scanned_at` column of `bank_directories` ([#392](https://github.com/dascritch/machincast/issues/392)), and in `log` only its starts, ends and probable crashes, without reading it: `machincast_previous_start`, `SECURITY DEFINER`, returns its previous start ([#341](https://github.com/dascritch/machincast/issues/341)); `Machin_player` too, for its own ([#342](https://github.com/dascritch/machincast/issues/342)).
	A `SECURITY DEFINER` function sets its `search_path`, only returns what the role needs, and is only executable by the roles that use it (`REVOKE ALL … FROM PUBLIC`).
	It only deletes rows of `bank_sounds`, to remove from a bank the sounds outside its durations ([#195](https://github.com/dascritch/machincast/issues/195)).
- In simulation mode, `Machin_player` writes **nothing** in the database: the whole simulation holds in a read-only transaction (`machincast.player.simulation.read_only`), where PostgreSQL refuses any write ([#21](https://github.com/dascritch/machincast/issues/21)).

## Integrity

- The `airplay` rows are only deleted by `Machin_purge`, past the expiry duration ([#268](https://github.com/dascritch/machincast/issues/268)), and always by whole play (start and end).
	They copy location, artist and title at the moment of the play: a recent play of an erased sound can still be read.
- The « exactly one of the two » constraints (stream: URL or feed; element of an event: bank or sound) are set in the database by `CHECK`s.
- A constraint that bears on another table goes through a trigger that raises a `check_violation`, like the fallback of a stream, always an event of `fallback` priority ([#16](https://github.com/dascritch/machincast/issues/16)).
	The query of the trigger is nested under the condition that makes it necessary, so that a role that has no right to read the other table can keep writing.
- A value added by `ALTER TYPE … ADD VALUE` cannot be used in the transaction that adds it, hence not in the same yoyo migration: the constraints that use it go into the next migration.
- The fields listed in `sounds.edited_fields` are never modified by the indexer.
- **Deleted elements** ([#267](https://github.com/dascritch/machincast/issues/267)): a sound, a bank, a sequence or an event deleted from the interface stays in the database, `deleted_at` filled in, until its expiry.
	Every query that **offers** elements (lists, search, choice, suggestions), that **plays** them (grid), that **indexes** them, or that looks for an element by its name or its file, sets them aside: `deleted_at IS NULL`.
	A query by identifier, on the other hand, reads them: the card, the airplay and the incidents name them.
	The internal name and the location are only unique among the elements that are not deleted (partial unique indexes).
