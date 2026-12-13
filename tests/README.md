# Tests

Le dossier d'un module dit où il se joue.

| Dossier | Où il se joue |
| --- | --- |
| `integration_ci/` | en CI, à chaque push d'une PR |
| `interface/`, `lecture/`, `indexation/`, `intranet/`, `plugins/`, `socle/` | en CI, à la demande, et sur un poste |
| `poste/` | sur un poste de développement : des tests du module échouent sur l'exécuteur GitHub |
| `long/` | sur un poste : le module dépasse une minute sur l'exécuteur |
| `release/` | à la release candidate (`pytest -m release`) |

Un module sorti de `poste/` ou de `long/` rejoint sa famille.

Les fichiers d'aide (`conftest.py`, `*_steps.py`, fixtures, mesures) restent à la racine de `tests/`, les scénarios dans `features/` et les tests bats dans `wrapper/`.
