# Plan de travail de la refactorisation

Ce plan ordonne la première vague de l'épopée [#738](https://github.com/dascritch/machincast/issues/738). Les tranches 1 à 5 suivent les tickets [#771](https://github.com/dascritch/machincast/issues/771) à [#775](https://github.com/dascritch/machincast/issues/775), dont les critères d'acceptation font foi.

## Ordre de travail

| Ordre | Tranche | Ticket | Attend | État au 14 décembre 2026 |
|-------|---------|--------|--------|--------------------------|
| 0 | Séparer les tests jouables en CI | à ouvrir | rien | Fusionnée, [PR #833](https://github.com/dascritch/machincast/pull/833) |
| 1 | DSL de décodage GStreamer | [#771](https://github.com/dascritch/machincast/issues/771) | rien | Ticket fermé ; smoke test sur poste et retrait du scénario large en qualification |
| 2 | Premier dépôt de l'ordonnanceur et tests de contrat | [#773](https://github.com/dascritch/machincast/issues/773) | tranche 0 | Fusionnée, [PR #836](https://github.com/dascritch/machincast/pull/836) |
| 3 | Diffusion avec moteur simulé et horloge virtuelle | [#772](https://github.com/dascritch/machincast/issues/772), puis [#848](https://github.com/dascritch/machincast/issues/848) | [#773](https://github.com/dascritch/machincast/issues/773) | [#772](https://github.com/dascritch/machincast/issues/772) fusionné, [PR #862](https://github.com/dascritch/machincast/pull/862) ; [#848](https://github.com/dascritch/machincast/issues/848) à faire depuis `preprod` |
| 4 | Première transition événementielle du lecteur | [#774](https://github.com/dascritch/machincast/issues/774) | [#848](https://github.com/dascritch/machincast/issues/848) | À faire |
| 5 | Premier parcours Qt découplé du métier | [#775](https://github.com/dascritch/machincast/issues/775) | [#773](https://github.com/dascritch/machincast/issues/773) | Fichier de travail, brouillon [PR #838](https://github.com/dascritch/machincast/pull/838) |
| 6 | Précision du contrat mesurée par mutation | [#842](https://github.com/dascritch/machincast/issues/842) | [#773](https://github.com/dascritch/machincast/issues/773) | À faire |
| 7 | Découplage des plugins et de leurs tests | à ouvrir, un par lot | [#773](https://github.com/dascritch/machincast/issues/773) ; [#848](https://github.com/dascritch/machincast/issues/848) pour les lots du lecteur | À faire, [plan détaillé](plugins-et-ports.md#plan-de-travail-de-la-tranche-7) |

Chaque tranche part de `preprod` et y revient par une PR, vérifiée par la CI.
Les tranches 0 et 2 sont fusionnées : les PR suivantes partent de `preprod`.
La suite complète ne joue pas tant que la refactorisation n'est pas finie ; chaque tranche se vérifie par `tests/integration_ci/` et ses scénarios ciblés.
Chaque tranche déplace dans `tests/integration_ci/` les scénarios qui n'ont plus besoin de la base une fois son port posé ; les autres restent dans la suite complète, qui a PostgreSQL.
Aucun service PostgreSQL n'entre dans les jobs des PR : seule la suite de contrat touche un vrai PostgreSQL, par Testcontainers.

## Tranche 0 : séparer les tests jouables en CI

Une partie de la suite réclame une interface audio et reste hors de portée d'un exécuteur GitHub. Cette tranche passe en premier : elle donne aux suivantes un endroit où leurs tests jouent en CI.

1. Une catégorie `integration-CI`, dans `tests/integration_ci/`, avec le DSL de décodage et les tests d'intégration à venir.
2. Une GitHub Action dédiée à cette catégorie, à la place de `gstreamer-decoding.yml`.
3. La séparation entre les tests joués en CI et les smoke tests joués sur un poste de développement.
4. Le rangement du reste de `tests/` en grandes familles.

La [PR #833](https://github.com/dascritch/machincast/pull/833) traite les quatre points.
Les échecs relevés sur l'exécuteur GitHub sont suivis par [#835](https://github.com/dascritch/machincast/issues/835).

## Tranche 1 : DSL de décodage GStreamer

Ticket [#771](https://github.com/dascritch/machincast/issues/771). Le DSL et son job CI sont dans `preprod` depuis la [PR #779](https://github.com/dascritch/machincast/pull/779), la couverture de remplacement depuis la [PR #830](https://github.com/dascritch/machincast/pull/830). Le ticket est fermé ; la [PR #866](https://github.com/dascritch/machincast/pull/866) affiche la version de GStreamer dans le job.

Reste à faire, en qualification :

- jouer le smoke test sur un poste réel ;
- retirer ensuite le scénario large d'`audio_engine.feature`, lors de la qualification.

## Tranche 2 : premier dépôt de l'ordonnanceur

Ticket [#773](https://github.com/dascritch/machincast/issues/773). Une opération de l'ordonnanceur passe par un port limité à ses besoins. Un dépôt mémoire et l'adaptateur PostgreSQL passent la même suite de contrat.
Ce ticket pose le motif que les tranches 3 et 5 reprennent : un `Protocol`, un fake en mémoire, une façade PostgreSQL, et une suite de contrat jouée sur les deux, PostgreSQL par Testcontainers.

## Tranche 3 : diffusion avec moteur simulé et horloge virtuelle

Ticket [#772](https://github.com/dascritch/machincast/issues/772). Un moteur simulé conforme au protocole `Engine` reproduit une voie bloquée au démarrage. Le test avance une horloge virtuelle et observe le sonore suivant après l'échéance. La boucle de diffusion de production reste inchangée.

Ce scénario est le filet de sécurité de la tranche 4.
Le filet doit traverser le même code que la production : aucune branche ne dépend de l'absence de connexion.
La [PR #837](https://github.com/dascritch/machincast/pull/837) a été fermée sans fusion : ses corrections ont montré que le cœur restait couplé à la base, par des branches `if connection is not None` qui contournaient les ports.
La [PR #862](https://github.com/dascritch/machincast/pull/862), fusionnée, livre [#772](https://github.com/dascritch/machincast/issues/772) avec les régressions de la [PR #837](https://github.com/dascritch/machincast/pull/837) corrigées. Les faux en mémoire des ports sont dans `tests/doubles/`.
La complexité cyclomatique totale reste en hausse de 128 par rapport à `preprod` d'avant la PR, dont environ 72 pour le double chemin port et accès direct.
Le ticket [#848](https://github.com/dascritch/machincast/issues/848) part de `preprod`, en trois étapes : l'ordonnanceur, les interruptions, puis la diffusion. Retirer le double chemin doit faire baisser ce total.
À son terme, `rundown.py` et `broadcast.py` n'ont plus de branche sur la connexion pour la logique de diffusion, et seuls les sorties et les plugins gardent la connexion.
Le filet de la tranche 4 arrive avec [#848](https://github.com/dascritch/machincast/issues/848).

## Tranche 4 : première transition événementielle

Ticket [#774](https://github.com/dascritch/machincast/issues/774). Un ADR court choisit la transition, l'ordre des événements, le traitement des échéances et le propriétaire de l'état. Une transition est ensuite pilotée par un événement typé, vérifiée en temps virtuel. Le sort de la boucle de scrutation se décidera sur les résultats de ce pilote.

## Tranche 5 : premier parcours Qt découplé

Ticket [#775](https://github.com/dascritch/machincast/issues/775). Une fiche Qt appelle un service en Python pur, qui retourne un refus typé. L'adaptateur Qt traduit ses notifications en signaux. Le ticket demande de commencer par une union native ; la bibliothèque `result` s'évalue si le chaînage des validations le justifie.

## Tranche 6 : précision du contrat mesurée par mutation

Ticket [#842](https://github.com/dascritch/machincast/issues/842). `mutmut` mute le code pur, `InMemoryRepository` et `repetition_of`, contre ses seuls tests rapides.
Un mutant qui survit à la suite de contrat montre un comportement que le contrat ne fixe pas.
Les fakes de [#772](https://github.com/dascritch/machincast/issues/772) entrent dans le périmètre quand leur code est stabilisé.

## Tranche 7 : découplage des plugins

Ticket à ouvrir pour chaque lot. Les plugins appliquent le motif des tranches 2 et 3 : leur état est injecté, leurs charges utiles se passent de la connexion, leur règle se teste sans base et leur SQL passe une suite de contrat.
Le [rapport sur les plugins et les ports](plugins-et-ports.md) en fait l'analyse et donne le plan détaillé, lot par lot, pour un travail en parallèle.

1. **Phase A, le socle dans le cœur.** Le ratchet du harnais, `points` injecté dans `Scheduler`, l'état des plugins virtuels injecté dans l'interface, la suite de contrat des points, les charges du lecteur sans connexion, les tests des plugins sans `sys.path` et un job CI pour les tests sans base des plugins.
2. **Phase B, un lot par plugin.** Quatorze plugins, une même recette, en deux vagues : douze plugins sans dépendance de test, puis `rerun` et `calendar`.
3. **Phase C, la fermeture.** La connexion quitte les charges de l'interface, une fois la décision prise sur l'unité de travail des fiches, et la documentation des plugins suit.

Les lots du lecteur attendent [#848](https://github.com/dascritch/machincast/issues/848), qui modifie les mêmes fichiers.

## Décisions prises

- **PostgreSQL dans la diffusion.** Le test de [#772](https://github.com/dascritch/machincast/issues/772) se passe de PostgreSQL grâce aux ports extraits, à leurs fakes et à leurs contrats. [#773](https://github.com/dascritch/machincast/issues/773) passe donc avant.

## Points à trancher

1. **Ticket de la tranche 0.** Elle n'en a pas encore.
2. **Bibliothèque `result`.** Le [comparatif](comparatif-bibliotheques-result.md) la retient. [#775](https://github.com/dascritch/machincast/issues/775) commence par une union native, et le dépôt de `result` est archivé. Le ticket prime tant que le comparatif n'est pas revu.

## Hors de cette vague

- La séparation du lecteur et de l'analyse du moniteur est à l'étude, [discussion 829](https://github.com/dascritch/machincast/discussions/829).
- Le stockage et les adaptateurs système relèvent de la vague 2, [discussion 776](https://github.com/dascritch/machincast/discussions/776). Les plugins entrent dans cette vague par la tranche 7.

## Références

- [Mémo de découplage, ports et adaptateurs](memo-decouplage-ports-adaptateurs.md)
- [Événements et stratégie de tests](refactoring-evenements-et-tests.md)
- [Architecture des services](architecture-services.md)
- [Comparatif des bibliothèques Result](comparatif-bibliotheques-result.md)
- [Plugins et ports : couplage et testabilité](plugins-et-ports.md)
