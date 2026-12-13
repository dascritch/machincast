# Travail : extraire un premier dépôt de l'ordonnanceur et partager ses tests de contrat

Fichier de travail pour l'agent qui traite le ticket [#773](https://github.com/dascritch/machincast/issues/773), troisième tranche de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Il se retire de la branche avant la fusion de la PR.

## Mission

En tant que contributeur, je veux vérifier une règle d'ordonnancement en mémoire et garder une vérification ciblée du comportement SQL.

Critères d'acceptation du ticket, qui font foi, sauf les écarts validés plus bas :

- Une opération de l'ordonnanceur passe par un port limité aux besoins de cette opération. Le cœur reçoit des valeurs métier, indépendantes de psycopg.
- Un dépôt mémoire et l'adaptateur PostgreSQL passent la même suite de contrat, avec au moins un cas nominal et un cas limite pertinent.
- Les tests métier tournent sans serveur de base. La connexion de production reste inchangée.

Cette tranche pose l'infrastructure que la tranche 2, [#772](https://github.com/dascritch/machincast/issues/772), réutilise : le port, l'adaptateur fake, l'adaptateur PostgreSQL, la suite de contrat et le job Testcontainers.
Elle passe donc avant [#772](https://github.com/dascritch/machincast/issues/772).

Discussions : [contrats et socket Unix](https://github.com/dascritch/machincast/discussions/740), [ports et adaptateurs](https://github.com/dascritch/machincast/discussions/742).

## Décisions du mainteneur

- Le code source se modifie pour devenir testable en CI : découplage par ports et adaptateurs.
- Chaque port a un adaptateur fake, en mémoire, et un adaptateur PostgreSQL.
- Une même suite de contrat tourne sur les deux adaptateurs. Le fake a ainsi un comportement garanti identique à celui du vrai.
- L'adaptateur PostgreSQL se teste contre un vrai PostgreSQL lancé par **Testcontainers** en CI.

Écarts avec le texte du ticket, à signaler dans la PR :

- Testcontainers se connecte en TCP avec un mot de passe, sur un port local aléatoire. Le ticket demandait une socket Unix en `peer` sans port TCP publié. La connexion de production, elle, reste sur socket Unix en `peer`.
- L'initialisation du conteneur jetable crée les quatre rôles de MachinCast, comme `tests/integration_ci/preparer.sh`. Les tests eux-mêmes ne créent toujours ni compte ni rôle.

## Conception

Repository découpé selon le besoin, jamais un CRUD générique par table.

- **Un port par consommateur et par sujet**, un `Protocol` typé : pour cette tranche, le port de l'opération choisie. Les tranches suivantes ajoutent des ports de même forme, par exemple la lecture de la grille et le catalogue des sonores.
- **Des valeurs métier en sortie** : dataclasses gelées, jamais de ligne psycopg.
- **La transaction sur le port** : l'ordonnanceur ouvre 9 transactions pour des lectures cohérentes. Le port expose un `transaction()` en gestionnaire de contexte ; le fake le simule.
- **L'adaptateur PostgreSQL commence en façade** : il délègue aux fonctions existantes (`queries`, `banks`, `sequences`, `shared/grid`). Le SQL ne change pas dans cette tranche.
- **L'injection suit le modèle existant** : le protocole `History` (`src/machincast/player/history.py`) a déjà un adaptateur base, `HistoryInDatabase` (`IN_DATABASE`), et un adaptateur mémoire, `SimulatedHistory` (`src/machincast/player/simulation.py`). `SimulatedHistory` relit encore la base pour ses lectures : il ne sert pas de fake complet.
- **Le défaut reste l'adaptateur PostgreSQL** : `Broadcast.__post_init__` construit `Scheduler(self.connection, self.randomness, self.history)` ; le port s'y ajoute avec l'adaptateur PostgreSQL par défaut, et le binaire ne change pas de comportement.

## Choix de l'opération

`banks.has_no_repeat` (`src/machincast/player/banks.py`), la règle « ne pas répéter une banque » :

- une seule requête, `queries.no_repeat_bank` ;
- un cas nominal, une banque marquée ;
- deux cas limites, une banque non marquée et une banque absente.

Le plus petit pilote qui pose toute l'infrastructure.

## Tests

| Test | Adaptateur | Où | Joué |
| --- | --- | --- | --- |
| Règle métier de l'ordonnanceur | fake | `tests/integration_ci/` | job `decodage`, à chaque push, sans Docker ni base |
| Suite de contrat | fake | `tests/integration_ci/` | job `decodage`, à chaque push |
| Suite de contrat | PostgreSQL, Testcontainers | `tests/contrat/`, ou un marqueur `contrat` | nouveau job `contrat` de `tests-ci.yml`, à chaque push |

- La suite de contrat s'écrit une fois, paramétrée par une fixture qui fournit l'adaptateur.
- Le job `contrat` tourne sur `ubuntu-latest` directement, qui a Docker. Le job `suite` tourne dans un conteneur `ubuntu:26.04`, où Testcontainers ne trouverait pas de Docker.
- L'image PostgreSQL a la version majeure de celle d'Ubuntu 26.04, la cible. Le conteneur reçoit les migrations yoyo de `src/machincast/migrations/` et les quatre rôles. La connexion endosse `machincast_player` (`SET ROLE`), comme en production : les droits du rôle sont vérifiés en même temps.
- `testcontainers[postgres]` s'ajoute aux dépendances de développement (`pyproject.toml`, `constraints.txt`).
- Sur un poste sans Docker, la suite de contrat PostgreSQL est ignorée avec un message clair, jamais en échec.
- La suite complète ne tourne pas en CI tant que la refactorisation n'est pas faite. Les scénarios de l'ordonnanceur touchés se rejouent sur un poste : `bin/Machin dev-test --scenarios <fonctionnalités>`.

## Démarche proposée

1. Écrire la suite de contrat sur l'opération ; la faire passer sur le fake.
2. Écrire le job `contrat` et la fixture Testcontainers ; faire passer l'adaptateur PostgreSQL façade.
3. Faire passer l'ordonnanceur par le port, injecté, avec l'adaptateur PostgreSQL par défaut.
4. Écrire le test métier de la règle sur le fake.
5. Documenter le motif dans `doc/fr/developpement/` : port, fake, adaptateur, contrat. C'est le modèle des tranches suivantes.

## Fin du ticket

- Les jobs `decodage` et `contrat` passent sur la PR.
- La PR dit quels scénarios ont tourné sur un poste et leur résultat, avec la version d'Ubuntu et de PostgreSQL.
- La PR liste les écarts avec le texte du ticket, pour que le mainteneur le mette à jour.
- Mettre à jour `tests/README.md`, `doc/fr/regles/tests.md` et `doc/en/regles/tests.md` pour le job `contrat`, et `doc/fr/regles/base-de-donnees.md` avec sa traduction pour l'accès par port. Toute page ajoutée à `doc/fr/<guide>/` figure dans son `README.md` et a sa traduction dans `doc/en/`.

## Règles du dépôt à respecter

À lire avant de coder : `AGENTS.md`, `doc/fr/regles/developpement.md`, `doc/fr/regles/tests.md`, `doc/fr/regles/base-de-donnees.md`, `doc/fr/regles/binaire-lecture.md`.

- Indentation par tabulations, `ruff check`, `ruff format --check`, `mypy --strict src/`.
- TDD : le test d'abord, rouge, puis vert.
- Commits réguliers, liés au ticket, poussés sur `upstream` (`https://github.com/dascritch/machincast.git`), jamais sur un fork.
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend ; une remise à jour se fait par `git rebase`, puis `git push --force-with-lease`.
- Une référence à un ticket ou une PR est toujours un lien complet ; le test `tests/socle/test_references.py` refuse un numéro nu, ce fichier compris. Une discussion se cite sans dièse.
- Ne jamais écrire `[skip ci]`, même dans le corps d'un message de commit : GitHub saute alors tous les checks du push.
- Jamais la base de production.
- Messages de commit terminés par la ligne `Co-Authored-By` de l'agent ; la PR finit par la ligne « Generated with Claude Code ».
- La fusion de la PR appartient au mainteneur.
