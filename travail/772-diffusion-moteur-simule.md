# Travail : tester la diffusion avec un moteur simulé et une horloge virtuelle

Fichier de travail pour l'agent qui traite le ticket [#772](https://github.com/dascritch/machincast/issues/772), deuxième tranche de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Il se retire de la branche avant la fusion de la PR.
Les commentaires de la PR tiennent l'ordre de manœuvre et les risques : les lire avant chaque étape, y répondre en fin d'étape.

## Enjeu

Ce test est le filet de sécurité de la tranche 4, [#774](https://github.com/dascritch/machincast/issues/774), qui refera la boucle du lecteur.
Il fige un comportement observable : une voie bloquée au démarrage est remplacée par le sonore suivant passé `engine.GUARD_DELAY`, et l'incident « lecture bloquée » est noté ([#281](https://github.com/dascritch/machincast/issues/281)).

Pour servir de filet, il :

- tourne à chaque push, en CI ;
- tourne en mémoire, avec un moteur simulé et une horloge virtuelle, sans attente réelle ;
- ne dépend que des ports de la diffusion. Jamais de `monkeypatch` sur une fonction interne : le refactoring de [#774](https://github.com/dascritch/machincast/issues/774) casserait le filet.

Critères d'acceptation du ticket, qui font foi :

- Un test de diffusion injecte un moteur simulé conforme au protocole `Engine`. Le moteur permet de reproduire une voie qui reste bloquée au démarrage.
- Le test avance une horloge virtuelle, vérifie le comportement avant l'échéance et observe le démarrage du sonore suivant après celle-ci.
- Le test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle. La boucle de diffusion de production reste inchangée.
- La couverture du scénario remplacé est vérifiée avant tout retrait.

## Cadre

- Le code source se modifie pour devenir testable : ports et adaptateurs. « Boucle inchangée » veut dire une logique de diffusion inchangée ; ses dépendances passent par des ports.
- Ce ticket couvre les priorités 1 et 2 de [la stratégie de tests](../doc/fr/developpement/refactoring-evenements-et-tests.md), avec les noms du [mémo de découplage](../doc/fr/developpement/memo-decouplage-ports-adaptateurs.md) :
	- persistance : `ScheduleRepository`, `SoundRepository`, `AirplayRepository` ;
	- adaptateurs de la persistance : `PostgresRepository`, `InMemoryRepository` ;
	- audio : `AudioPort`, `InMemoryAudioStub` ;
	- publications : `AirplayPublisherPort`, `InMemoryPublisherStub`.
- Chaque port a un adaptateur PostgreSQL et un fake. Une même suite de contrat les vérifie : le fake dans `tests/integration_ci/`, l'adaptateur PostgreSQL contre un vrai serveur lancé par Testcontainers, dans le job `contrat`.
- La suite complète ne tourne pas en CI pendant la refactorisation. Les scénarios touchés se rejouent sur un poste, par `bin/Machin dev-test --scenarios …`.

## Ce qui existe déjà

- `tests/features/blocked_playback.feature` et `tests/lecture/test_blocked_playback.py` jouent ce scénario :
	- sur `SimulatedEngine`, avec une `FixedClock` ;
	- avec une voie bloquée qui est une `SimulatedTrack` dont la position n'avance pas, `BlockedTrack` ;
	- avec une grille remplie par des `INSERT` dans `empty_database` (`tests/broadcast_steps.py`).
- Le protocole `Engine` est dans `src/machincast/player/engine.py`, ligne 714 environ.
- `Broadcast` (`src/machincast/player/broadcast.py`) utilise sa connexion en 46 points : 5 transactions et environ 15 fonctions de `history`, `outputs`, `queries` et `plugin_points`.
- `Scheduler` (`src/machincast/player/rundown.py`) l'utilise en 37 points : 9 transactions, et des lectures par `read_grid`, `read_event`, `read_item`, `in_sequence`, `sequence_of_item`, `next_`, `_provide`, `banks.choose_sound`, `banks.playable_sound`, `banks.has_no_repeat` et `queries.playing_parameters`.
- Le protocole `History` (`history.py`) a un adaptateur base, `HistoryInDatabase`, et un adaptateur mémoire, `SimulatedHistory`, qui relit encore la base.

## Plan

### Étape 0 : prérequis

Fait : cette branche est rebasée sur `dev/773-depot-ordonnanceur` ([PR 836](https://github.com/dascritch/machincast/pull/836)), qui pose :

- le port `ScheduleRepository` et son fake `InMemoryRepository` dans `src/machincast/player/schedule_repository.py`, sans import de psycopg ;
- l'adaptateur `PostgresRepository` dans `src/machincast/player/schedule_postgres.py`, en façade sur `banks.has_no_repeat` ;
- l'injection dans `Scheduler(..., repository=...)`, la base restant le défaut ;
- la suite de contrat dans `tests/contrat/`, et le job `contrat` (Testcontainers) de `tests-ci.yml` ;
- la règle métier `repetition_of`, testée sur le fake dans `tests/integration_ci/`.

Ce que 773 laisse à 772 :

- `Scheduler` exige encore une connexion psycopg : le filet ne le construit pas sans base tant que l'étape 7 ne l'a pas retirée ;
- `InMemoryRepository.transaction()` ne fait rien, ce qui suffit pour une lecture : l'étape 6 lui donne la copie et la restauration dès qu'un port écrit, et le contrat le vérifie.

Quand la PR 836 est fusionnée, cette branche se rebase sur `tests/categories` et la PR 837 change de base.

### Étape 1 : inventaire instrumenté

- Lancer `blocked_playback.feature` avec une connexion enveloppée qui note chaque fonction appelée et chaque requête.
- Écrire le résultat dans `travail/772-inventaire.md` : un tableau qui donne, pour chaque fonction, son port.
- Seul ce chemin se porte.

Premier classement, à confirmer :

| Port | Fonctions |
| --- | --- |
| `ScheduleRepository` | `read_grid`, `read_event`, `read_item`, `in_sequence`, `sequence_of_item`, `has_no_repeat`, `grid_fingerprint`, `sequence_name`, `sequence_and_bank_names` |
| `SoundRepository` | lectures de `choose_sound`, `playable_sound`, `playing_parameters`, `sound_metadata` |
| `AirplayRepository` | le protocole `History` : `record`, `expire`, `finish_play`, `close_unfinished`, `last_play`, `plays`, `played_via_bank`, `last_item`, `played_files`, `last_play_of_banks` |
| `AirplayPublisherPort` | `outputs.lend`, `outputs.started_play`, `outputs.finished_play` |
| à décider | `plugin_points.sound_gain`, `sound_effects`, `event_data` |

### Étape 2 : le filet, rouge

- Le scénario de la voie bloquée va dans `tests/integration_ci/`.
- La grille se construit dans `InMemoryRepository`, le moteur est un `InMemoryAudioStub`, l'horloge une `FixedClock`.
- Le test vérifie deux moments :
	- avant `GUARD_DELAY`, le deuxième sonore est toujours en cours ;
	- après `GUARD_DELAY`, le troisième a démarré, et l'incident est enregistré dans l'`AirplayRepository` fake.
- Il échoue tant que `Broadcast` ne reçoit pas de ports.

### Étapes 3 à 5 : un port à la fois

L'ordre : `AirplayRepository`, puis `SoundRepository`, puis l'extension de `ScheduleRepository`.
`AirplayRepository` passe en premier : son protocole existe déjà, sous le nom `History`, et il lui manque seulement un fake complet.

Pour chaque port, cinq commits :

1. le `Protocol` typé, qui rend des valeurs métier, jamais des lignes psycopg ;
2. l'adaptateur `PostgresRepository`, en façade sur les fonctions actuelles, sans changer le SQL ;
3. le fake dans `InMemoryRepository` ;
4. la suite de contrat, avec un cas nominal, un cas limite et le rollback : une transaction annulée ne laisse aucune écriture ;
5. les scénarios concernés, rejoués sur un poste.

### Étape 6 : la transaction

- Le repository porte `transaction()`.
- L'adaptateur PostgreSQL appelle `connection.transaction()`.
- Le fake garde une copie de son état et la restaure sur une exception.
- Le contrat vérifie que les deux font la même chose.

### Étape 7 : injection, par remplacement progressif

- `Scheduler`, puis `Broadcast`, reçoivent les ports.
- Une fabrique `postgres_repositories(connection)` donne les adaptateurs par défaut : `__main__` et le comportement du binaire ne changent pas.
- Les appels à `self.connection` disparaissent module par module. Le champ `connection` part avec le dernier.
- Après chaque module, les scénarios de la diffusion de `tests/lecture/` se rejouent sur un poste.

### Étape 8 : `AudioPort` et publications

- Le protocole `Engine` devient `AudioPort`, avec un alias pendant la transition.
- `SimulatedEngine` devient `InMemoryAudioStub`. Il note les ordres de lecture, de coupure et de fondu, et sait rendre une voie bloquée, comme `BlockedTrack`.
- `AirplayPublisherPort` se crée, avec son `InMemoryPublisherStub`.

### Étape 9 : le filet, vert

Il passe dans le job d'intégration, en moins d'une seconde, sans import de psycopg, GStreamer ni Qt.

### Étape 10 : couverture et documentation

- Comparer ce que couvrent le filet et `blocked_playback.feature`. Ne rien retirer : le retrait se décide à la qualification.
- Mettre à jour `doc/fr/regles/binaire-lecture.md`, `doc/fr/regles/tests.md` et `tests/README.md`, avec leurs traductions anglaises.

## Découpage en PR

| PR | Étapes | Contenu |
| --- | --- | --- |
| 1 | 1, 3, 6 | `AirplayRepository`, son fake complet, son contrat et le rollback |
| 2 | 4, 5, 7 | `SoundRepository` et `ScheduleRepository`, injectés dans `Scheduler` |
| 3 | 2, 7, 8, 9, 10 | `AudioPort`, injection dans `Broadcast`, le filet |

La PR draft de cette branche sert de fil : chaque PR suivante y est citée.

## Risques

- **`shared/grid.py`** : ses 50 fonctions servent aussi l'interface. La façade évite d'y toucher ; ne pas les déplacer.
- **Transactions** : 9 dans l'ordonnanceur, 5 dans la diffusion. Un fake sans rollback validé par le contrat ferait passer des tests faux.
- **Points d'extension des plugins** (`plugin_points`) : leurs lectures passent par la connexion. Leur port se décide à l'inventaire.
- **`grid_fingerprint`** : détecte un changement de la grille ; le fake doit en changer à chaque modification, et le contrat le vérifier.
- **`SimulatedHistory`** et le mode simulation du binaire (`machincast.player.simulation`) : ils doivent continuer de fonctionner pendant la transition.
- **Taille** : plus de 80 appels à la connexion. Livrer par PR, ne jamais tout porter d'un bloc.

## Fin du ticket

- Le filet passe dans le job d'intégration de la PR.
- Les suites de contrat passent sur le fake et sur PostgreSQL.
- Chaque PR dit quels scénarios ont tourné sur un poste et leur résultat, avec la version d'Ubuntu, de GStreamer et de PostgreSQL.

## Règles du dépôt à respecter

À lire avant de coder : `AGENTS.md`, `doc/fr/regles/developpement.md`, `doc/fr/regles/tests.md`, `doc/fr/regles/binaire-lecture.md`, `doc/fr/regles/base-de-donnees.md`.

- Indentation par tabulations, `ruff check`, `ruff format --check`, `mypy --strict src/`.
- TDD : le test d'abord, rouge, puis vert.
- Commits réguliers, liés au ticket, poussés sur `upstream` (`https://github.com/dascritch/machincast.git`), jamais sur un fork.
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend ; une remise à jour se fait par `git rebase`, puis `git push --force-with-lease`.
- Une référence à un ticket ou une PR est toujours un lien complet ; le test `tests/socle/test_references.py` refuse un numéro nu, ce fichier compris. Une discussion se cite sans dièse.
- Ne jamais écrire `[skip ci]`, même dans le corps d'un message de commit : GitHub saute alors tous les checks du push.
- Jamais la base de production ; jamais d'écriture d'un fichier sonore.
- Messages de commit terminés par la ligne `Co-Authored-By` de l'agent ; la PR finit par la ligne « Generated with Claude Code ».
- La fusion de la PR appartient au mainteneur.
