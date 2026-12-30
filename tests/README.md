# Tests

Les modules de test sont rangés par famille.
Trois dossiers à part, `poste/`, `long/` et `release/`, rassemblent ceux que la CI ne joue pas.
La CI joue `integration_ci/` et `contrat/` à chaque push d'une PR, et la suite complète sur déclenchement manuel.
Un dossier se lance seul par `pytest tests/<dossier>`.
Chaque job de la CI publie un rapport JUnit sur la PR, un check « Rapport · <job> », et garde ses fichiers XML en artefact du run ([#846](https://github.com/dascritch/machincast/issues/846)).

## Les dossiers

| Dossier | Contenu | Joué |
| --- | --- | --- |
| `integration_ci/` | décodage GStreamer, tests d'intégration en mémoire (dont la diffusion avec moteur simulé), règles métier en Python pur (la règle du nom d'une séquence, [#775](https://github.com/dascritch/machincast/issues/775)), et `lecture/` : les scénarios du lecteur qui n'ont besoin ni base, ni Qt | en CI, à chaque push d'une PR |
| `contrat/` | suites de contrat des dépôts (ordonnanceur, sonores, airplay) : dépôts en mémoire et PostgreSQL, par Testcontainers (sans Docker, la partie PostgreSQL est ignorée) | en CI, à chaque push d'une PR (job `contrat`) |
| `interface/` | fiches, menus, onglets, fenêtres | par la suite complète, en CI et sur un poste |
| `lecture/` | `Machin player` : diffusion, sorties, moteur audio, PipeWire | par la suite complète, en CI et sur un poste |

Les modules de `lecture/` qui ne sont pas listés dans `integration_ci/lecture/` restent dans `tests/lecture/`, joués par la suite complète.
| `indexation/` | `Machin indexer` : sonores, audit, décodage, tags | par la suite complète, en CI et sur un poste |
| `intranet/` | serveur web, API, connexion | par la suite complète, en CI et sur un poste |
| `plugins/` | points d'extension, schéma des plugins | par la suite complète, en CI et sur un poste |
| `socle/` | configuration, base, installation, documentation, wrapper Python | par la suite complète, en CI et sur un poste |
| `poste/` | calendrier et indexation depuis l'interface : des tests y échouent sur l'exécuteur GitHub | sur un poste de développement |
| `long/` | `test_streams.py` : 85 s sur l'exécuteur GitHub, au-delà de la minute admise en CI | sur un poste |
| `release/` | flux HTTP/2 qui gèle : `pytest -m release` | à la release candidate |

## Échecs connus

Relevés sur l'exécuteur GitHub, Ubuntu 26.04 en conteneur sans carte son, au [run 49159406985](https://github.com/dascritch/machincast/actions/runs/49159406985), avant le rangement.
Les causes n'ont pas été cherchées.
Leur correction est suivie par [#835](https://github.com/dascritch/machincast/issues/835).
Aucun de ces tests ne porte de marqueur `xfail` : un échec doit rester visible là où il se produit.

### `poste/test_calendar.py` : 2 tests sur 59

Les deux attendent `07:00` et lisent `06:59` (`assert '06:59' == '07:00'`) :

- `test_un_jour_qui_commence_à_4_h_garde_dun_seul_bloc_une_émission_de_23_h_à_1_h_avec_la_soirée_qui_la_précède` ;
- `test_le_début_du_jour_choisi_dans_les_paramètres_du_service_vaut_aussitôt_pour_le_calendrier_et_va_dans_grid`.

### `poste/test_interface_indexing.py` : 3 tests sur 9

Les trois dépassent l'attente de 20 s de pytest-qt (`waitUntil timed out in 20000 milliseconds`) :

- `test_machin_indexer_est_lancé_dans_son_propre_processus_avec_sa_fenêtre`, avec ses deux exemples, indexation rapide et audit complet ;
- `test_un_audit_complet_se_lance_pendant_une_indexation_rapide_et_la_maintenance_de_la_base_attend_les_deux`.

### `socle/` : 2 tests en échec sur `preprod`

Ces deux tests restent dans la CI : ils signalent un défaut de la documentation de `preprod`, qui se corrige dans les fichiers en cause.

- `test_references.py::test_aucune_référence_nue_à_un_ticket_ou_une_pr_dans_le_dépôt` : le ticket [#738](https://github.com/dascritch/machincast/issues/738) est cité sans lien dans `PR_body.md`, `doc/fr/developpement/README.md` et `doc/fr/developpement/architecture-services.md`.
- `test_documentation.py::test_docen_traduit_toutes_les_pages_de_docfr_et_chaque_plugin_a_son_guide_et_son_readme_en_anglais` : `doc/en` n'a pas la traduction de `developpement/architecture-services.md` ni de `developpement/plan-de-travail-refactorisation.md`.

## Ce qui reste à la racine

- `conftest.py` et les fichiers d'étapes partagées (`*_steps.py`), fixtures et mesures (`screenshots.py`, `sounds.py`, `waiting.py`…).
- `features/` : les scénarios Gherkin, lus par les modules.
- `wrapper/` : les tests bats du wrapper `Machin`.
- `configuration-test.toml` : la configuration des tests.
