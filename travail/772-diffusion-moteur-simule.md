# Travail : tester la diffusion avec un moteur simulé et une horloge virtuelle

Fichier de travail pour l'agent qui traite le ticket [#772](https://github.com/dascritch/machincast/issues/772), deuxième tranche de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Il se retire de la branche avant la fusion de la PR.

## Enjeu

Ce test est le filet de sécurité de la tranche 4, [#774](https://github.com/dascritch/machincast/issues/774), qui refera l'ordre des événements du lecteur et la propriété de son état.
Il fige un comportement observable : une voie bloquée au démarrage est remplacée par le sonore suivant passé `engine.GUARD_DELAY`, et l'incident « lecture bloquée » est noté ([#281](https://github.com/dascritch/machincast/issues/281)).

Pour servir de filet, il doit :

- tourner à chaque push, en CI ;
- être rapide et déterministe : moteur simulé, horloge virtuelle, aucune attente réelle ;
- ne dépendre que de ce que [#774](https://github.com/dascritch/machincast/issues/774) ne touchera pas : la diffusion vue de l'extérieur, à travers ses ports. Jamais de `monkeypatch` sur ses fonctions internes : le premier refactoring casserait le filet.

Critères d'acceptation du ticket, qui font foi :

- Un test de diffusion injecte un moteur simulé conforme au protocole `Engine`. Le moteur permet de reproduire une voie qui reste bloquée au démarrage.
- Le test avance une horloge virtuelle, vérifie le comportement avant l'échéance et observe le démarrage du sonore suivant après celle-ci.
- Le test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle. La boucle de diffusion de production reste inchangée.
- La couverture du scénario remplacé est vérifiée avant tout retrait.

## Décisions du mainteneur

- Le code source se modifie pour devenir testable en CI : découplage par ports et adaptateurs. « Boucle inchangée » veut dire une logique de diffusion inchangée ; ses dépendances, elles, passent par des ports.
- Chaque port a un adaptateur fake, en mémoire, et un adaptateur PostgreSQL ; une même suite de contrat tourne sur les deux, l'adaptateur PostgreSQL contre un vrai PostgreSQL lancé par Testcontainers en CI.
- L'infrastructure (premier port, fake, adaptateur, suite de contrat, job `contrat`) est posée par [#773](https://github.com/dascritch/machincast/issues/773), branche `dev/773-depot-ordonnanceur` : lire son fichier de travail, `travail/773-depot-ordonnanceur.md`. Cette branche se rebase sur la sienne avant de commencer le code.

## Ce qui existe déjà

- `tests/features/blocked_playback.feature` et `tests/lecture/test_blocked_playback.py` jouent ce scénario sur `machincast.player.simulation.SimulatedEngine`, avec une `FixedClock`. La voie bloquée est une `SimulatedTrack` dont la position n'avance pas (`BlockedTrack`). La grille se remplit par des `INSERT` dans `empty_database` (`tests/broadcast_steps.py`).
- Le protocole `Engine` : `src/machincast/player/engine.py`, ligne 714 environ.
- `Broadcast` (`src/machincast/player/broadcast.py`) reçoit `connection`, `engine`, `clock`, `randomness`, `history`. Il utilise la connexion en 46 points :
	- par `transaction()` ;
	- par environ 15 fonctions de `history`, `outputs`, `queries` et `plugin_points`.
- `Scheduler` (`src/machincast/player/rundown.py`) garde aussi la connexion :
	- il lit la grille (`read_grid`, `read_event`), les items (`read_item`) et les séquences (`in_sequence`, `sequence_of_item`) ;
	- il choisit et vérifie les sonores (`next_`, `_provide`, `banks.choose_sound`, `banks.playable_sound`, `banks.has_no_repeat`, `queries.playing_parameters`) ;
	- il ouvre 9 transactions.
- `SimulatedHistory` écrit en mémoire mais relit la base : il ne sert pas de fake complet.

## Démarche proposée

1. Écrire le test visé sur le scénario de `blocked_playback.feature` : un fil musical permanent, trois sonores de 60 s, le deuxième bloqué au démarrage. Il vérifie :
	- qu'avant `GUARD_DELAY` le deuxième sonore est toujours en cours ;
	- qu'après `GUARD_DELAY` le troisième a démarré et que l'incident est noté.
	Le test construit la grille dans les fakes, jamais par SQL.
2. Relever les lectures et écritures réellement faites sur ce chemin, par exemple en lançant le scénario existant avec une connexion enveloppée qui note chaque appel. Cette liste délimite les ports à créer, rien de plus.
3. Pour chaque besoin, un port découpé selon le besoin, sur le modèle de [#773](https://github.com/dascritch/machincast/issues/773) :
	- la lecture de la grille pour l'ordonnanceur ;
	- le catalogue des sonores ;
	- l'historique complet ;
	- les sorties et les points d'extension.
	Chaque port a :
	- une transaction ;
	- un adaptateur PostgreSQL en façade sur les fonctions existantes, sans changer le SQL ;
	- un fake en mémoire ;
	- sa suite de contrat, jouée sur le fake dans `tests/integration_ci/` et sur PostgreSQL par Testcontainers dans le job `contrat`.
4. Injecter les ports dans `Broadcast` et `Scheduler`, avec les adaptateurs PostgreSQL par défaut : le binaire ne change pas de comportement.
5. Faire passer le test de l'étape 1 sur les fakes, dans `tests/integration_ci/`, sans import de psycopg, GStreamer ni Qt.
6. Rejouer sur un poste les scénarios existants de la diffusion : `bin/Machin dev-test --scenarios blocked_playback audio_engine broadcast …`, la liste exacte étant dans la PR.

Si les ports dépassent ce qu'une PR relisible peut porter, livrer d'abord ceux de l'ordonnanceur, et le dire dans la PR.

## Fin du ticket

- Le test du filet passe dans le job `decodage` de la PR, en moins d'une seconde.
- Les suites de contrat passent sur le fake (`decodage`) et sur PostgreSQL (`contrat`).
- La PR dit quels scénarios ont tourné sur un poste et leur résultat, avec la version d'Ubuntu, de GStreamer et de PostgreSQL.
- Comparer ce que couvrent le nouveau test et `blocked_playback.feature`. Ne rien retirer : le retrait du scénario large se décide à la qualification.
- Mettre à jour `tests/README.md`, et `doc/fr/regles/binaire-lecture.md` avec sa traduction pour les ports de la diffusion.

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
