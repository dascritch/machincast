# Tests

Les modules de test sont rangés par famille.
Trois dossiers à part, `poste/`, `long/` et `release/`, rassemblent ceux que la CI ne joue pas.
La CI joue `integration_ci/`, `contrat/`, `socle/test_code_rules.py` et `socle/test_documentation.py` à chaque push d'une PR, tous les tests des plugins que la PR modifie (`plugins/<nom>/tests/`, [#1278](https://github.com/dascritch/machincast/issues/1278)), et la suite complète sur déclenchement manuel.
Un dossier se lance seul par `pytest tests/<dossier>`.
Chaque job de la CI publie un rapport JUnit sur la PR, un check « Rapport · <job> », et garde ses fichiers XML en artefact du run ([#846](https://github.com/dascritch/machincast/issues/846)).

## Les dossiers

| Dossier | Contenu | Joué |
| --- | --- | --- |
| `integration_ci/` | décodage GStreamer, tests d'intégration en mémoire (dont la diffusion avec moteur simulé), règles métier en Python pur (la règle du nom d'une séquence, [#775](https://github.com/dascritch/machincast/issues/775)), et `lecture/` : les scénarios du lecteur qui n'ont besoin ni base, ni Qt | en CI, à chaque push d'une PR |
| `contrat/` | suites de contrat des dépôts (ordonnanceur, sonores, airplay, recherche) : dépôts en mémoire et PostgreSQL, par Testcontainers (sans Docker, la partie PostgreSQL est ignorée) | en CI, à chaque push d'une PR (job `contrat`) |
| `interface/` | fiches, menus, onglets, fenêtres | par la suite complète, en CI et sur un poste |
| `lecture/` | `Machin player` : diffusion, sorties, moteur audio, PipeWire | par la suite complète, en CI et sur un poste |
| `indexation/` | `Machin indexer` : sonores, audit, décodage, tags | par la suite complète, en CI et sur un poste |
| `intranet/` | serveur web, API, connexion | par la suite complète, en CI et sur un poste |
| `plugins/` | points d'extension, schéma des plugins | par la suite complète, en CI et sur un poste |
| `socle/` | configuration, base, installation, documentation, wrapper Python ; `test_code_rules.py`, les règles d'écriture du code ; `test_documentation.py`, celles de la documentation | par la suite complète, en CI et sur un poste ; `test_code_rules.py` (job `regles`) et `test_documentation.py` (job `documentation` de `metriques.yml`) en CI, à chaque push d'une PR |
| `poste/` | calendrier et indexation depuis l'interface : des tests y échouent sur l'exécuteur GitHub | sur un poste de développement |
| `long/` | `test_streams.py` : 85 s sur l'exécuteur GitHub, au-delà de la minute admise en CI | sur un poste |
| `release/` | flux HTTP/2 qui gèle : `pytest -m release` | à la release candidate |

Les modules de `lecture/` qui ne sont pas listés dans `integration_ci/lecture/` restent dans `tests/lecture/`, joués par la suite complète.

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

## Ce qui reste à la racine

- `conftest.py` et les fichiers d'étapes partagées (`*_steps.py`), fixtures et mesures (`screenshots.py`, `legibility.py`, `sounds.py`, `waiting.py`…).
- `features/` : les scénarios Gherkin, lus par les modules.
- `wrapper/` : les tests bats du wrapper `Machin`.
- `configuration-test.toml` : la configuration des tests.
