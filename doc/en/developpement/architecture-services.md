# Architecture of the Services: Player and Monitor

This document deals with the question of separating the `player` and `monitor` services in MachinCast, following the discussion opened in [discussion 738](https://github.com/dascritch/machincast/discussions/738).

## Context

The discussion _"Separate or not the player and monitor services?"_ asks whether having two distinct services is relevant:
- **Machin_player**: audio broadcast engine, management of events, sound output
- **Machin_interface**: graphical interface, administrative pillar, configuration

## Arguments for the separation

| Factor | Player | Monitor |
|---|---|---|
| **Responsibility** | Sound broadcast, management of the stream, hourly events | User interface, administration, configuration |
| **Deployment** | Can run on a dedicated, minimal computer | On an administration computer, with an interface |
| **Resources** | CPU/memory consumption for the audio | Light, mainly UI |
| **Security** | Access to the audio outputs, sound files | Access to the configuration, database |
| **Update** | Risks linked to the audio (GStreamer, drivers) | Risks linked to the interface (Qt, Python) |

## Arguments for a single service

| Factor | Reasons |
|---|---|
| **Simplicity of deployment** | A single binary to manage, a single configuration |
| **Internal communication** | No overhead of an IPC socket between services |
| **Development** | No coordination of an API between services |
| **Dependency** | Fewer external dependencies to manage |

## Current recommendation

After analysing the feedback of the discussion and the history of the project:

1. **Keeping the current separation** is the majority recommendation:
   - `Machin_player`: stays in production as the broadcast service
   - `Machin_interface`: keeps its role of administration interface
   - Communication through the Unix socket `/run/machincast/player.sock` (already existing)

2. **Cases of a potential merge** (not recommended for now):
   - Unifying the two roles in a single `Machin` binary would only be justified if:
     - The complexity of the two services becomes disproportionate
     - The needs of an administrative interface disappear in favour of a single API
     - Deployment becomes too complex with two services

3. **Points to watch** (to follow in the next releases):
   - Evolution of the number of instances deployed twice
   - User feedback on the complexity of managing two services
   - Opportunities to optimise the socket communication

## Referenced links

- Original discussion: [discussion 738](https://github.com/dascritch/machincast/discussions/738)
- Player rules: `doc/en/regles/binaire-lecture.md`
- Interface rules: `doc/en/regles/interface.md`
- Architecture memo: `doc/en/developpement/memo-decouplage-ports-adaptateurs.md`
