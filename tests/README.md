# Tests

Le dossier d'un module dit où il se joue. Les tests se lancent par `pytest tests/<dossier>` ; la CI joue ceux de `integration_ci/` à chaque push, et la suite complète à la demande.

## Où se joue un module

| Dossier | Contenu | Où il se joue |
| --- | --- | --- |
| `integration_ci/` | décodage GStreamer et tests d'intégration | en CI, à chaque push d'une PR |
| `interface/` | fiches, menus, onglets, fenêtres | en CI, à la demande, et sur un poste |
| `lecture/` | `Machin player` : diffusion, sorties, moteur audio, PipeWire | en CI, à la demande, et sur un poste |
| `indexation/` | `Machin indexer` : sonores, audit, décodage, tags | en CI, à la demande, et sur un poste |
| `intranet/` | serveur web, API, connexion | en CI, à la demande, et sur un poste |
| `plugins/` | points d'extension, schéma des plugins | en CI, à la demande, et sur un poste |
| `socle/` | configuration, base, installation, documentation, wrapper Python | en CI, à la demande, et sur un poste |
| `poste/` | calendrier et indexation de l'interface : échouent sur l'exécuteur GitHub | sur un poste de développement |
| `long/` | `test_streams.py` : plus d'une minute sur l'exécuteur | sur un poste |
| `release/` | flux HTTP/2 qui gèle : `pytest -m release` | à la release candidate |

## Ce qui reste à la racine

- `conftest.py` et les fichiers d'étapes partagées (`*_steps.py`), fixtures et mesures (`screenshots.py`, `sounds.py`, `waiting.py`…).
- `features/` : les scénarios Gherkin, lus par les modules.
- `wrapper/` : les tests bats du wrapper `Machin`.
- `configuration-test.toml` : la configuration des tests.
