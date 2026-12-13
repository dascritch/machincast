# Travail : tester la diffusion avec un moteur simulé et une horloge virtuelle

Fichier de travail pour l'agent qui traite le ticket [#772](https://github.com/dascritch/machincast/issues/772), deuxième tranche de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Il se retire de la branche avant la fusion de la PR.

## Mission

En tant que responsable d'antenne, je veux que la diffusion passe au sonore suivant quand une voie ne démarre pas.

Critères d'acceptation du ticket, qui font foi :

- Un test de diffusion injecte un moteur simulé conforme au protocole `Engine`. Le moteur permet de reproduire une voie qui reste bloquée au démarrage.
- Le test avance une horloge virtuelle, vérifie le comportement avant l'échéance et observe le démarrage du sonore suivant après celle-ci.
- Le test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle. La boucle de diffusion de production reste inchangée.
- La couverture du scénario remplacé est vérifiée avant tout retrait. Le garde-fou de diffusion remonte à [#281](https://github.com/dascritch/machincast/issues/281).

Ce test est le filet de sécurité de la tranche 4, [#774](https://github.com/dascritch/machincast/issues/774), qui changera l'ordre des événements du lecteur.

## Branche et vérification

- Branche `dev/772-diffusion-moteur-simule`, worktree `../machincast-772`, partie de `tests/categories` ([PR #833](https://github.com/dascritch/machincast/pull/833)), qui crée la catégorie `tests/integration_ci/`.
- La PR vise `tests/categories` tant que la [PR #833](https://github.com/dascritch/machincast/pull/833) n'est pas fusionnée, puis `preprod` après un `git rebase` sur `upstream/preprod`.
- La suite complète ne peut pas tourner en CI tant que la refactorisation n'est pas faite : elle dépend de l'audio, de PostgreSQL et de Qt. La vérification d'une tranche repose donc sur deux choses :
	- le nouveau test, dans `tests/integration_ci/`, joué à chaque push par le job `decodage` de `.github/workflows/tests-ci.yml` ;
	- les scénarios existants touchés, rejoués de façon ciblée sur un poste : `bin/Machin dev-test --scenarios blocked_playback audio_engine`.
- Le job `decodage` lance `pytest tests/integration_ci --noconftest`, sans base ni GStreamer complet : le test ne doit rien importer qui ouvre PostgreSQL, GStreamer ou Qt. Vérifier ses imports en le lançant seul, `--noconftest`, dans un venv sans `psycopg` serait l'idéal.

## Ce qui existe déjà

- `tests/features/blocked_playback.feature` et `tests/lecture/test_blocked_playback.py` jouent déjà ce scénario sur le moteur simulé, `machincast.player.simulation.SimulatedEngine`, avec l'horloge du binaire, une `FixedClock`. Ils passent par la base de test, via `tests/broadcast_steps.py` (`RecordingSimulatedEngine`).
- Le protocole `Engine` est dans `src/machincast/player/engine.py` (ligne 714 environ) : `play`, `handle_messages`, `cut`, `shut_down`. La garde de démarrage vaut `engine.GUARD_DELAY`, 10 secondes.
- `machincast.clock` donne `Clock`, `SystemClock` et `FixedClock`, avec `advance()`.
- `Broadcast` (`src/machincast/player/broadcast.py`) reçoit `connection`, `engine`, `clock`, `randomness` et `history`. `history` a déjà un adaptateur en mémoire, `SimulatedHistory` (`simulation.py`), à côté de `IN_DATABASE` (`history.py`) : c'est le modèle à suivre.

## La difficulté : PostgreSQL

`Broadcast` utilise sa connexion en 46 points :

- par `transaction()` ;
- par environ 15 fonctions des modules `history`, `outputs`, `queries` et `plugin_points`.

Son ordonnanceur, `Scheduler` (`src/machincast/player/rundown.py`), la garde aussi :

- il lit la grille (`read_grid`), les événements (`read_event`), les items (`read_item`), les séquences (`sequence_of_item`) ;
- il vérifie la jouabilité d'un sonore (`banks.playable_sound`), le refus de répétition (`banks.has_no_repeat`) et les paramètres de lecture (`queries.playing_parameters`).

Le ticket demande la boucle de production inchangée.

Démarche proposée :

1. Écrire d'abord le test visé, en Gherkin français ou en pytest simple, sur le scénario de `blocked_playback.feature` : un fil musical permanent avec trois sonores de 60 s, le deuxième bloqué au démarrage. Il vérifie :
	- qu'avant `GUARD_DELAY` le deuxième sonore est toujours en cours ;
	- qu'après `GUARD_DELAY` le troisième a démarré et que l'incident « lecture bloquée » est noté.
2. Relever les fonctions réellement appelées sur ce chemin : lancer le scénario existant avec une connexion enveloppée qui note chaque appel, ou avec `sys.setprofile`. Ne doubler que celles-là.
3. Remplacer, dans le test seulement, ces fonctions par des doublures en mémoire (fixture `monkeypatch` sur les modules `queries`, `banks`, `history`, `outputs`, `plugin_points`), et passer une connexion factice dont `transaction()` est un `contextlib.nullcontext`.
4. Si la liste des doublures dépasse ce qu'un test lisible peut tenir, s'arrêter et le signaler dans la PR : la voie suivante est un port de lecture de la grille, qui relève de [#773](https://github.com/dascritch/machincast/issues/773). Ne pas modifier la production pour ce ticket.

## Fin du ticket

- Le test passe dans le job `decodage` de la PR, en moins d'une seconde, sans `sleep`.
- La PR dit quels scénarios ont tourné sur un poste et leur résultat, avec la version d'Ubuntu et de GStreamer.
- Comparer ce que couvrent le nouveau test et `blocked_playback.feature`. Ne rien retirer : le retrait du scénario large se décide à la qualification.
- Mettre à jour `tests/README.md` si le dossier `integration_ci/` change de contenu, et `doc/fr/regles/tests.md` avec `doc/en/regles/tests.md` si une règle change.

## Règles du dépôt à respecter

À lire avant de coder : `AGENTS.md`, `doc/fr/regles/developpement.md`, `doc/fr/regles/tests.md`, `doc/fr/regles/binaire-lecture.md`.

- Indentation par tabulations, `ruff check`, `ruff format --check`, `mypy --strict src/`.
- TDD : le test d'abord, rouge, puis vert.
- Commits réguliers, liés au ticket, poussés sur `upstream` (`https://github.com/dascritch/machincast.git`), jamais sur un fork.
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend ; une remise à jour se fait par `git rebase`, puis `git push --force-with-lease`.
- Une référence à un ticket ou une PR est toujours un lien complet ; le test `tests/socle/test_references.py` refuse un numéro nu, ce fichier compris.
- Ne jamais écrire `[skip ci]`, même dans le corps d'un message de commit : GitHub saute alors tous les checks du push.
- Messages de commit terminés par la ligne `Co-Authored-By` de l'agent ; la PR finit par la ligne « Generated with Claude Code ».
- Ne jamais toucher à la base de production ; ne jamais écrire un fichier sonore.
- La fusion de la PR appartient au mainteneur.
