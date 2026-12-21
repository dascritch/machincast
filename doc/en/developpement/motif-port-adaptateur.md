# Pattern: port, adapters and contract suite

This pattern describes how a piece of code decouples itself from its data source, as the scheduler does with its "do not repeat" banks ([#773](https://github.com/dascritch/machincast/issues/773)). The following slices of [#738](https://github.com/dascritch/machincast/issues/738) reuse it as is.

## The four parts

| Part | Where | Role |
| --- | --- | --- |
| **Port** | `src/machincast/player/schedule_repository.py` (`ScheduleRepository`) | A typed `Protocol`. It holds only the operations the code needs, one at a time. |
| **Fake** | `tests/doubles/schedule.py` (`InMemoryRepository`) | The in-memory adapter, outside `src/`: the contract and integration tests use it. It imports neither psycopg nor the database. |
| **PostgreSQL adapter** | `src/machincast/player/schedule_postgres.py` (`PostgresRepository`) | A façade: it delegates to the existing functions, without changing the SQL. It is the default in production. |
| **Contract suite** | `tests/contrat/` | A single suite, parametrised by adapter. It runs on the fake and on PostgreSQL. |

The business code receives values, never a database row: a read returns a name, an integer or a frozen object.

## Rules

- **One port per need.** It grows operation by operation, with no generic CRUD per table.
- **The default stays the database.** The constructor takes the repository as an optional parameter; without it, it uses the PostgreSQL adapter, and the binary does not change its behaviour.
- **A business rule is tested on the fake.** A pure function, such as `repetition_of`, receives the repository and the last play; it is tested without a server, in the `decodage` job.
- **A read is checked on both adapters.** Each case of the contract suite runs on the fake and on PostgreSQL. It includes at least one nominal case and one edge case.
- **PostgreSQL is tested against a real server.** Testcontainers starts a throwaway `postgres:18`, with the yoyo migrations and the reads under the `machincast_player` role, as in production.
- **Without Docker, the PostgreSQL part is skipped** with a message, never failed.

## How to add an operation

1. Write the case in `tests/contrat/` (it fails on the fake and on PostgreSQL).
2. Add the method to the protocol, then implement it in the fake.
3. Add the method to `PostgresRepository`, delegating to the existing function.
4. Make the business code go through the port, and test the rule on the fake.

## Status of the other reads

[#772](https://github.com/dascritch/machincast/issues/772) extends `ScheduleRepository` and adds `SoundRepository` and `AirplayRepository`, in the same form.

See also the [decoupling memo](memo-decouplage-ports-adaptateurs.md) and the [testing strategy](refactoring-evenements-et-tests.md), and the rules on [database](../regles/base-de-donnees.md) and [tests](../regles/tests.md).
