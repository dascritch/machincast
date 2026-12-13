# Travail : extraire un premier dépôt de l'ordonnanceur et partager ses tests de contrat

Fichier de travail pour l'agent qui traite le ticket [#773](https://github.com/dascritch/machincast/issues/773), troisième tranche de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Il se retire de la branche avant la fusion de la PR.

## Mission

En tant que contributeur, je veux vérifier une règle d'ordonnancement en mémoire et garder une vérification ciblée du comportement SQL.

Critères d'acceptation du ticket, qui font foi :

- Une opération de l'ordonnanceur passe par un port limité aux besoins de cette opération. Le cœur reçoit des valeurs métier, indépendantes de psycopg.
- Un dépôt mémoire et l'adaptateur PostgreSQL passent la même suite de contrat, avec au moins un cas nominal et un cas limite pertinent.
- Les tests métier tournent sans serveur de base. Le job d'intégration utilise une instance dédiée aux tests, sur socket Unix avec authentification `peer`, sans port TCP publié. La connexion de production reste inchangée.

Discussions : [contrats et socket Unix](https://github.com/dascritch/machincast/discussions/740), [ports et adaptateurs](https://github.com/dascritch/machincast/discussions/742).

## Branche et vérification

- Branche `dev/773-depot-ordonnanceur`, worktree `../machincast-773`, partie de `tests/categories` ([PR #833](https://github.com/dascritch/machincast/pull/833)), qui crée la catégorie `tests/integration_ci/`.
- La PR vise `tests/categories` tant que la [PR #833](https://github.com/dascritch/machincast/pull/833) n'est pas fusionnée, puis `preprod` après un `git rebase` sur `upstream/preprod`.
- La suite complète ne peut pas tourner en CI tant que la refactorisation n'est pas faite. La vérification repose sur :
	- les tests métier sur le dépôt mémoire, dans `tests/integration_ci/`, joués à chaque push par le job `decodage` de `.github/workflows/tests-ci.yml`, sans base ;
	- la suite de contrat sur l'adaptateur PostgreSQL, dans un nouveau job de `tests-ci.yml`, joué à chaque push. Ce job prépare une instance PostgreSQL de test sur socket Unix, en authentification `peer`, sans port TCP : `tests/integration_ci/preparer.sh` fait déjà ce travail pour la suite complète, à réutiliser ou à réduire ;
	- les scénarios de l'ordonnanceur touchés, rejoués de façon ciblée sur un poste par `bin/Machin dev-test --scenarios <fonctionnalités>`.

## Ce qui existe déjà

- L'ordonnanceur est la classe `Scheduler` de `src/machincast/player/rundown.py`, construite par `Broadcast.__post_init__` avec la connexion, le hasard et l'historique. Il passe la connexion à des fonctions de lecture :
	- `read_grid`, utilisée 8 fois, et `read_event` ;
	- `read_item` et `sequence_of_item` ;
	- `banks.playable_sound`, `banks.has_no_repeat` et `queries.playing_parameters`.
- Un port existe déjà, sur le même modèle que celui à créer : le protocole `History` (`src/machincast/player/history.py`), avec son adaptateur base `HistoryInDatabase` (`IN_DATABASE`) et son adaptateur mémoire `SimulatedHistory` (`src/machincast/player/simulation.py`). S'en inspirer pour le nommage et l'injection.
- Les requêtes du lecteur sont dans `src/machincast/player/queries.py` ; les règles de jouabilité dans `src/machincast/player/banks.py`.

## Choix de l'opération

Le ticket demande une seule opération, avec un port limité à ses besoins. Deux candidates :

- **`banks.has_no_repeat`** (une requête, `queries.no_repeat_bank`) : la règle « ne pas répéter une banque ». Petite, avec un cas nominal et un cas limite évidents (banque marquée, banque absente). Le meilleur premier pilote.
- **La lecture de la grille** (`read_grid`, `read_event`) : plus utile, puisque le test de [#772](https://github.com/dascritch/machincast/issues/772) doit aujourd'hui imiter ces lectures. Elle touche 8 appels de `Scheduler`, donc plus de code de production.

Commencer par `has_no_repeat` et dire dans la PR si la lecture de la grille doit suivre. La branche de [#772](https://github.com/dascritch/machincast/issues/772) avance en parallèle sans toucher à la production : ne pas modifier les mêmes fonctions qu'elle sans le noter dans la PR.

## Démarche proposée

1. Écrire la suite de contrat : une fonction de test paramétrée par une fixture qui fournit le dépôt, mémoire ou PostgreSQL. Cas nominal et cas limite.
2. Écrire le dépôt mémoire et le faire passer.
3. Écrire l'adaptateur PostgreSQL autour de la requête existante et le faire passer contre la base de test.
4. Faire passer l'ordonnanceur par le port, injecté comme `history`, avec l'adaptateur PostgreSQL par défaut : la connexion de production ne change pas.
5. Écrire un test métier de la règle sur le dépôt mémoire, sans base.

## Fin du ticket

- Les tests métier passent dans le job `decodage` ; la suite de contrat passe dans le job PostgreSQL, sur les deux adaptateurs.
- La PR dit quels scénarios ont tourné sur un poste et leur résultat, avec la version d'Ubuntu et de GStreamer.
- Mettre à jour `tests/README.md` si `integration_ci/` change de contenu ; `doc/fr/regles/tests.md` et `doc/en/regles/tests.md` pour le nouveau job et la règle des tests de contrat ; `doc/fr/regles/base-de-donnees.md` et sa traduction si l'accès à la base change.

## Règles du dépôt à respecter

À lire avant de coder : `AGENTS.md`, `doc/fr/regles/developpement.md`, `doc/fr/regles/tests.md`, `doc/fr/regles/base-de-donnees.md`, `doc/fr/regles/binaire-lecture.md`.

- Indentation par tabulations, `ruff check`, `ruff format --check`, `mypy --strict src/`.
- TDD : le test d'abord, rouge, puis vert.
- Commits réguliers, liés au ticket, poussés sur `upstream` (`https://github.com/dascritch/machincast.git`), jamais sur un fork.
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend ; une remise à jour se fait par `git rebase`, puis `git push --force-with-lease`.
- Une référence à un ticket ou une PR est toujours un lien complet ; le test `tests/socle/test_references.py` refuse un numéro nu, ce fichier compris.
- Ne jamais écrire `[skip ci]`, même dans le corps d'un message de commit : GitHub saute alors tous les checks du push.
- Les tests ne créent jamais de compte PostgreSQL et n'attribuent jamais de rôle ; jamais la base de production.
- Messages de commit terminés par la ligne `Co-Authored-By` de l'agent ; la PR finit par la ligne « Generated with Claude Code ».
- La fusion de la PR appartient au mainteneur.
