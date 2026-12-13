# Plan de travail de la refactorisation

Ce plan ordonne la première vague de l'épopée [#738](https://github.com/dascritch/machincast/issues/738). Les tranches 1 à 5 suivent les tickets [#771](https://github.com/dascritch/machincast/issues/771) à [#775](https://github.com/dascritch/machincast/issues/775), dont les critères d'acceptation font foi.

## Ordre de travail

| Ordre | Tranche | Ticket | Attend | État au 13 décembre 2026 |
|-------|---------|--------|--------|--------------------------|
| 0 | Séparer les tests jouables en CI | à ouvrir | rien | En cours, [PR #833](https://github.com/dascritch/machincast/pull/833) |
| 1 | DSL de décodage GStreamer | [#771](https://github.com/dascritch/machincast/issues/771) | rien | DSL dans `preprod`, couverture à valider |
| 2 | Diffusion avec moteur simulé et horloge virtuelle | [#772](https://github.com/dascritch/machincast/issues/772) | rien | À faire |
| 3 | Premier dépôt de l'ordonnanceur et tests de contrat | [#773](https://github.com/dascritch/machincast/issues/773) | rien | À faire |
| 4 | Première transition événementielle du lecteur | [#774](https://github.com/dascritch/machincast/issues/774) | [#772](https://github.com/dascritch/machincast/issues/772) | À faire |
| 5 | Premier parcours Qt découplé du métier | [#775](https://github.com/dascritch/machincast/issues/775) | rien | À faire |

Chaque tranche part de `preprod` et y revient par une PR, vérifiée par la CI.

## Tranche 0 : séparer les tests jouables en CI

Une partie de la suite réclame une interface audio et reste hors de portée d'un exécuteur GitHub. Cette tranche passe en premier : elle donne aux suivantes un endroit où leurs tests jouent en CI.

1. Une catégorie `integration-CI`, dans `tests/integration_ci/`, avec le DSL de décodage et les tests d'intégration à venir.
2. Une GitHub Action dédiée à cette catégorie, à la place de `gstreamer-decoding.yml`.
3. La séparation entre les tests joués en CI et les smoke tests joués sur un poste de développement.
4. Le rangement du reste de `tests/` en grandes familles.

La [PR #833](https://github.com/dascritch/machincast/pull/833) traite les points 1 et 2. Elle joue aussi la suite dans un conteneur Ubuntu 26.04, pour mesurer les durées et relever les échecs. Les points 3 et 4 partiront de ces résultats.

## Tranche 1 : DSL de décodage GStreamer

Ticket [#771](https://github.com/dascritch/machincast/issues/771). Le DSL et son job CI sont dans `preprod` depuis la [PR #779](https://github.com/dascritch/machincast/pull/779).

Reste à faire :

- relire la couverture de remplacement, [PR #830](https://github.com/dascritch/machincast/pull/830) ;
- jouer le smoke test sur un poste réel ;
- retirer ensuite le scénario large d'`audio_engine.feature`, lors de la qualification.

## Tranche 2 : diffusion avec moteur simulé et horloge virtuelle

Ticket [#772](https://github.com/dascritch/machincast/issues/772). Un moteur simulé conforme au protocole `Engine` reproduit une voie bloquée au démarrage. Le test avance une horloge virtuelle et observe le sonore suivant après l'échéance. La boucle de diffusion de production reste inchangée.

Ce scénario est le filet de sécurité de la tranche 4.

## Tranche 3 : premier dépôt de l'ordonnanceur

Ticket [#773](https://github.com/dascritch/machincast/issues/773). Une opération de l'ordonnanceur passe par un port limité à ses besoins. Un dépôt mémoire et l'adaptateur PostgreSQL passent la même suite de contrat.

## Tranche 4 : première transition événementielle

Ticket [#774](https://github.com/dascritch/machincast/issues/774). Un ADR court choisit la transition, l'ordre des événements, le traitement des échéances et le propriétaire de l'état. Une transition est ensuite pilotée par un événement typé, vérifiée en temps virtuel. Le sort de la boucle de scrutation se décidera sur les résultats de ce pilote.

## Tranche 5 : premier parcours Qt découplé

Ticket [#775](https://github.com/dascritch/machincast/issues/775). Une fiche Qt appelle un service en Python pur, qui retourne un refus typé. L'adaptateur Qt traduit ses notifications en signaux. Le ticket demande de commencer par une union native ; la bibliothèque `result` s'évalue si le chaînage des validations le justifie.

## Points à trancher

1. **Ticket de la tranche 0.** Elle n'en a pas encore.
2. **PostgreSQL dans la tranche 2.** [#772](https://github.com/dascritch/machincast/issues/772) demande un test sans PostgreSQL. `Broadcast` (`src/machincast/player/broadcast.py`) reçoit une connexion psycopg et l'utilise en de nombreux points. Deux voies : une connexion simulée dans le test, ou un port extrait avant, ce qui rapproche la tranche 3.
3. **Bibliothèque `result`.** Le [comparatif](comparatif-bibliotheques-result.md) la retient. [#775](https://github.com/dascritch/machincast/issues/775) commence par une union native, et le dépôt de `result` est archivé. Le ticket prime tant que le comparatif n'est pas revu.

## Hors de cette vague

- La séparation du lecteur et de l'analyse du moniteur est à l'étude, [discussion 829](https://github.com/dascritch/machincast/discussions/829).
- Le stockage, les plugins et les adaptateurs système relèvent de la vague 2, [discussion 776](https://github.com/dascritch/machincast/discussions/776).

## Références

- [Mémo de découplage, ports et adaptateurs](memo-decouplage-ports-adaptateurs.md)
- [Événements et stratégie de tests](refactoring-evenements-et-tests.md)
- [Architecture des services](architecture-services.md)
- [Comparatif des bibliothèques Result](comparatif-bibliotheques-result.md)
