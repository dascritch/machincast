# Travail : découpler un premier parcours Qt du cœur métier

Fichier de travail pour l'agent qui traite le ticket [#775](https://github.com/dascritch/machincast/issues/775), cinquième tranche de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Il se retire de la branche avant la fusion de la PR.

## Mission

En tant que contributeur, je veux tester une règle métier hors Qt et vérifier séparément sa présentation dans l'interface.

Critères d'acceptation du ticket, qui font foi :

- Une fiche Qt appelle un service testable en Python pur. Au moins une validation qui utilise `Refusal` retourne un refus typé sans référence à Qt.
- Un test métier vérifie les cas accepté et refusé. Un test Qt vérifie que le refus affiche le message attendu et désigne le bon champ.
- L'adaptateur Qt traduit les notifications du service en signaux. Un test d'interface ciblé vérifie le signal avec `qtbot.waitSignal()`.
- Le lecteur, l'interface et le serveur web conservent leurs points d'entrée respectifs. Le comportement utilisateur reste inchangé.

Commencer par une union native. Évaluer `result` si le chaînage de validations le justifie : son dépôt est archivé, et le [comparatif](../doc/fr/developpement/comparatif-bibliotheques-result.md) date d'avant ce constat. Les autres usages de `Refusal` et le cas `Prevented` restent pour la vague 2.

Discussions : [frontières entre exécutables](https://github.com/dascritch/machincast/discussions/739), [passerelle Qt](https://github.com/dascritch/machincast/discussions/741), [pilote, discussion 743](https://github.com/dascritch/machincast/discussions/743).

## Branche et vérification

- Branche `dev/775-parcours-qt-decouple`, worktree `../machincast-775`, partie de `tests/categories` ([PR #833](https://github.com/dascritch/machincast/pull/833)), qui crée la catégorie `tests/integration_ci/`.
- La PR vise `tests/categories` tant que la [PR #833](https://github.com/dascritch/machincast/pull/833) n'est pas fusionnée, puis `preprod` après un `git rebase` sur `upstream/preprod`.
- La suite complète ne peut pas tourner en CI tant que la refactorisation n'est pas faite. La vérification repose sur :
	- le test métier, en Python pur, dans `tests/integration_ci/`, joué à chaque push par le job `decodage` de `.github/workflows/tests-ci.yml` : il n'importe ni Qt ni psycopg ;
	- les tests Qt de la fiche (refus affiché, champ désigné, `qtbot.waitSignal()`), dans `tests/interface/`, rejoués sur un poste par `bin/Machin dev-test --scenarios <fonctionnalités de la fiche>`.

## Ce qui existe déjà

- `Refusal` est une exception de `src/machincast/interface/card.py` (ligne 211 environ) : un message et les champs Qt en cause (`*fields: QWidget`). Elle porte donc Qt, ce que le ticket veut retirer du cœur.
- Les fiches lèvent `Refusal` dans leur méthode `_write` :

	| Fiche | Refus | Lignes |
	| --- | --- | --- |
	| `sequence_card.py` | 2 | 136 |
	| `bank_card.py` | 3 | 1 065 |
	| `sound_card.py` | 4 | 1 106 |
	| `feed_card.py` | 8 | 455 |
	| `event_card.py` | 9 | 828 |

- Les tests de fiche sont dans `tests/interface/` (`test_sequence_card.py`, `test_bank_card.py`…), avec leurs scénarios dans `tests/features/`.

## Choix du parcours

Candidate recommandée : **l'enregistrement d'une séquence** (`SequenceCard._write`, `src/machincast/interface/sequence_card.py`, lignes 108 à 123). Deux validations :

- le nom interne est obligatoire ;
- le nom ne doit pas être déjà pris (`queries.name_taken`, qui lit la base).

La fiche est la plus courte, les deux cas « accepté » et « refusé » sont nets, et la seconde validation oblige à passer la lecture de la base par un port. Ce port reste limité à ce dont le service a besoin, par exemple « ce nom est-il pris ».

## Décisions du mainteneur

- Le code source se modifie pour devenir testable en CI : découplage par ports et adaptateurs.
- La lecture « ce nom est-il pris » passe par `ScheduleRepository`, les séquences faisant partie de la grille ([mémo de découplage](../doc/fr/developpement/memo-decouplage-ports-adaptateurs.md)). Son fake est `InMemoryRepository`, dans `tests/doubles/schedule.py` depuis la PR #862, son adaptateur PostgreSQL `PostgresRepository`, en façade sur `queries.name_taken`. C'est la priorité 4 de [la stratégie de tests](../doc/fr/developpement/refactoring-evenements-et-tests.md) : « remplacer les requêtes SQL directes des fiches par des appels aux dépôts ».
- Le service et son adaptateur Qt suivent le rôle décrit au § 2.2 de la stratégie : les widgets ne se lient qu'aux signaux.
- Une même suite de contrat tourne sur les deux adaptateurs : le fake dans `tests/integration_ci/`, l'adaptateur PostgreSQL contre un vrai PostgreSQL lancé par Testcontainers, dans le job `contrat` posé par [#773](https://github.com/dascritch/machincast/issues/773) (branche `dev/773-depot-ordonnanceur`, fichier `travail/773-depot-ordonnanceur.md`). Suivre le motif qu'elle documente ; si elle n'est pas encore fusionnée, se rebaser sur sa branche pour la partie contrat.

## Démarche proposée

1. Écrire le test métier : un service en Python pur qui reçoit les valeurs de la fiche et rend soit l'élément accepté, soit un refus typé. Le refus porte le message et le nom du champ en cause, une chaîne ou une énumération, jamais un widget.
2. Écrire le service et son refus avec une union native (`Accepted | Refused`, dataclasses gelées) ; le faire passer.
3. Faire appeler le service par la fiche : la fiche traduit le refus typé en `Refusal`, avec le widget du champ nommé. Le comportement à l'écran ne change pas.
4. Ajouter l'adaptateur Qt qui émet un signal à chaque notification du service, et son test `qtbot.waitSignal()`.
5. Rejouer les tests de la fiche sur un poste.

## Fin du ticket

- Le test métier passe dans le job `decodage` de la PR, sans Qt ni base.
- La PR dit quels scénarios ont tourné sur un poste et leur résultat, avec la version d'Ubuntu.
- La PR dit si `result` aurait apporté quelque chose sur ce parcours.
- Mettre à jour `tests/README.md` si `integration_ci/` change de contenu, et `doc/fr/regles/interface.md` avec `doc/en/regles/interface.md` pour la règle « une fiche appelle un service et traduit son refus ».

## Règles du dépôt à respecter

À lire avant de coder : `AGENTS.md`, `doc/fr/regles/developpement.md`, `doc/fr/regles/tests.md`, `doc/fr/regles/interface.md`.

- Indentation par tabulations, `ruff check`, `ruff format --check`, `mypy --strict src/`.
- TDD : le test d'abord, rouge, puis vert.
- Les textes affichés passent par la traduction (`_()`), avec les catalogues à jour ; `tests/socle/test_language.py` le vérifie.
- Commits réguliers, liés au ticket, poussés sur `upstream` (`https://github.com/dascritch/machincast.git`), jamais sur un fork.
- Une correction d'une PR ouverte est un nouveau commit, jamais un amend ; une remise à jour se fait par `git rebase`, puis `git push --force-with-lease`.
- Une référence à un ticket ou une PR est toujours un lien complet ; le test `tests/socle/test_references.py` refuse un numéro nu, ce fichier compris.
- Ne jamais écrire `[skip ci]`, même dans le corps d'un message de commit : GitHub saute alors tous les checks du push.
- Messages de commit terminés par la ligne `Co-Authored-By` de l'agent ; la PR finit par la ligne « Generated with Claude Code ».
- La fusion de la PR appartient au mainteneur.
