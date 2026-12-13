# Plan de travail de la refactorisation

Ce document présente les lots de la refactorisation MachinCast, leur ordre d'exécution et les décisions attendues. Il est lié à l'issue [#738](https://github.com/dascritch/machincast/issues/738).

## Lots de refactorisation

### Lot 0 : Séparer les tests jouables en CI (premier chantier)

**Statut** : En cours, [PR #833](https://github.com/dascritch/machincast/pull/833) en brouillon.

**Contexte** : Une partie de la suite réclame une interface audio et ne peut pas tourner sur un exécuteur GitHub. La [PR #778](https://github.com/dascritch/machincast/pull/778) a montré qu'un test GStreamer peut jouer en CI.

**Contenu** :

1. Une catégorie de tests `integration-CI`, dans le répertoire `tests/integration_ci/`, avec `gstreamer_decoding.py` et les tests d'intégration à venir.
2. Une GitHub Action dédiée à cette catégorie. Elle remplace le prototype `gstreamer-decoding.yml`.
3. La séparation entre les tests joués en CI et les smoke tests joués sur un poste de développement.
4. Le rangement du reste de `tests/` en grandes familles. Les tests unitaires y sont probablement rares.

**Reste à faire** : La [PR #833](https://github.com/dascritch/machincast/pull/833) ouvre `tests/integration_ci/` et joue la suite dans un conteneur Ubuntu 26.04 pour mesurer les durées et relever les échecs. La séparation et le rangement suivront ces résultats.

### Lot 1 : Architecture des services player et moniteur

**Statut** : Décidé, documenté.

**Documentation** : `architecture-services.md`

**Contenu** : Séparation maintenue entre `Machin_player` (diffusion audio) et `Machin_interface` (interface d'administration). Communication via socket Unix `/run/machincast/player.sock`.

**Décision** : Garder la séparation actuelle. Aucun code à modifier, seul un mémo d'architecture à maintenir.

### Lot 2 : Découplage global, ports et adaptateurs

**Statut** : En cours, documenté.

**Documentation** : `memo-decouplage-ports-adaptateurs.md`

**Contenu** : Définition des ports d'abstraction pour le stockage, l'extraction de métadonnées, le contrôle du player, la publication d'antenne et les opérations système.

**Décision** : L'architecture hexagonale est validée comme cible. L'implémentation des adaptateurs concrets (S3, memory, etc.) interviendra lot par lot.

### Lot 3 : Architecture événementielle, découplage Qt/Repository et stratégie de tests

**Statut** : En cours, documenté.

**Documentation** : `refactoring-evenements-et-tests.md`

**Contenu** : Remplacement de la boucle de scrutation à 50 ms par une machine à états événementielle. Découplage du domaine métier de l'interface Qt. Suppression des attentes temporelles bloquantes dans les tests.

**Décision** : La stratégie de tests est définie (unitaires domaine, tests de contrat, intégration infrastructure, tests GUI). L'implémentation événementielle reste à faire.

### Lot 4 : DSL GStreamer et tests de décodage ([issue #771](https://github.com/dascritch/machincast/issues/771))

**Statut** : En cours.

**Branches** :
- `issue/771-gstreamer-dsl` : DSL de décodage avec verdicts ERREUR, EXPIRE et succès.
- `issue/771-couverture-scenario` : Documentation de la couverture du scénario BDD `audio_engine`.

**Contenu** : DSL pour tester le décodage GStreamer isolé. Verdicts : succès (EOS), erreur (message GStreamer), expiration (timeout).

**Décision** : Le DSL couvre le scénario BDD « Un sonore joue sur la sortie de la configuration jusqu'au bout ». Le retrait de ce scénario BDD interviendra après vérification de cette couverture, lors de la qualification.

### Lot 5 : Comparatif des bibliothèques de gestion des résultats

**Statut** : Décidé.

**Documentation** : `comparatif-bibliotheques-result.md`

**Contenu** : Évaluation des types `Result[Ok, Err]` pour remplacer les exceptions de contrôle de flux. Choix retenu : bibliothèque `result`.

**Décision** : Adoption de `result` pour la modélisation des échecs métier. Pas de dépendance supplémentaire, compatible `mypy --strict`.

## Ordre d'exécution recommandé

| Ordre | Lot | Dépendance | Délai |
|-------|-----|------------|-------|
| 0 | Tests jouables en CI | Aucune | En cours ([PR #833](https://github.com/dascritch/machincast/pull/833)) |
| 1 | Architecture services player/moniteur | Aucune | Terminé (décision) |
| 2 | Découplage ports/adapter | Aucune | En cours (mémo) |
| 3 | Comparatif Result | Aucune | Terminé (décision) |
| 4 | Architecture événementielle | Lot 2 | En cours (mémo) |
| 5 | DSL GStreamer ([#771](https://github.com/dascritch/machincast/issues/771)) | Lot 2 | En cours (branches ouvertes) |

## Décisions attendues

À prendre lors des prochaines revues de code ou PR :

1. **Implémentation des ports** : Quand convertir les adaptateurs abstraits en code concret ?
2. **Retrait du scénario BDD audio_engine** : Après validation de la couverture DSL GStreamer, lors de la qualification.
3. **Adoption de `result` dans le code source** : Lot par lot, sans réécriture globale immédiate.
4. **Fusion des branches `issue/771*`** : Vérifier que `issue/771-gstreamer-dsl` et `issue/771-couverture-scenario` sont complémentaires, non redondantes, avant leur fusion dans `preprod`.

## Liens

- [Issue #738](https://github.com/dascritch/machincast/issues/738) : Métriques et refactorisation
- [Issue #771](https://github.com/dascritch/machincast/issues/771) : DSL GStreamer et tests de décodage
- `memo-decouplage-ports-adaptateurs.md` : Architecture hexagonale détaillée
- `refactoring-evenements-et-tests.md` : Stratégie événementielle et tests
- `architecture-services.md` : Décision sur les services player/monitre
- `comparatif-bibliotheques-result.md` : Choix de la bibliothèque Result