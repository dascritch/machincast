# Métriques de code

Chaque PR reçoit un commentaire de métriques, calculé par le harnais `harness/` et comparé à sa branche de base ([#738](https://github.com/dascritch/machincast/issues/738)).
Ce sont des **repères**, pas un barème : le code de MachinCast part de chiffres élevés, et le but est de les faire baisser au fil des refactorings.

## Ce qui est mesuré

Le périmètre est `src/machincast/`, hors `interface/ui/` (écrans compilés par `pyside6-uic`) et hors tests.

| Mesure | Ce qu'elle dit | Sens souhaité |
| --- | --- | --- |
| Tokens (code efficace, `o200k_base`) | Le coût de lecture du code, sans commentaires, docstrings ni mise en forme | Moins |
| Complexité cyclomatique | Le nombre de chemins d'une fonction, donc de cas de test | Moins |
| Complexité cognitive | La difficulté de lecture, qui punit l'imbrication | Moins |
| WMC | La somme des complexités des méthodes d'une classe, pire classe | Moins |
| TCC | La part des paires de méthodes qui partagent un attribut, pire classe | Plus |
| LCOM* | Le manque de cohésion d'une classe, pire classe | Moins |
| Fan-out | Le nombre de types dont une classe dépend, pire classe | Moins |
| CBO | Le fan-out plus le fan-in d'une classe, pire classe | Moins |
| Métrique Uncle Bob | Le D moyen des couches, pondéré par leur nombre de modules | Moins |
| Violations du sens des dépendances | Les liens vers une couche plus instable que soi | Moins |
| Attributs mutables, affectations, boucles | Des signaux de style, sans jugement | À regarder |
| Lambdas | Un thermomètre, sans jugement | À regarder |

Le commentaire affiche aussi les **pires classes** (les plus couplées, puis les plus complexes) et les **couches** : Ca, Ce, I, A, D, et les couches dont chacune dépend.

## Les couches

Une couche est un sous-paquet de `machincast/` : `player`, `indexer`, `interface`, `shared`, `plugins`, `webserver`.
Les modules posés directement dans `machincast/` n'ont pas de couche : ce sont des outils partagés.

- **Ca** : les modules d'autres couches qui importent celle-ci.
- **Ce** : les modules de la couche qui importent une autre couche.
- **I** (instabilité) = Ce / (Ca + Ce), de 0 (stable) à 1 (instable).
- **A** (abstraction) : la part de classes abstraites (`Protocol`, `ABC`, `@abstractmethod`).
- **D** (distance) = |A + I − 1|, de 0 (sur la séquence principale) à 1.

## Le lancer à la main

```bash
# Dépendances du harnais, avec les versions du dépôt
pip install -c constraints.txt tiktoken radon cognitive-complexity pytest ruff mypy

# Les mesures du périmètre, et le détail par classe en JSON
python -m harness.metrics
python -m harness.metrics --json rapport.json

# Le commentaire de PR, comparé à la branche de base
python -m harness.metrics_comment --base-ref origin/preprod --base-label preprod --output metriques.md

# Les tests, le lint et les types du harnais
python -m pytest --noconftest harness/tests
ruff check harness && ruff format --check harness && mypy --strict harness
```

`--noconftest` évite les fixtures des scénarios, qui demandent PostgreSQL, Qt et GStreamer.
Le harnais ne fait partie ni de `src/` ni des scénarios : il lit le code, il ne le sert pas.

## La CI

`.github/workflows/metriques.yml` a deux jobs :

- **Harnais** : `ruff`, `mypy --strict` et les tests du harnais. Il bloque, pour qu'un harnais cassé ne publie pas de faux chiffres.
- **Métriques de code** : calcule le commentaire, l'ajoute au résumé du job et le publie en commentaire de PR, en mettant à jour le commentaire existant.
  Il est informatif (`continue-on-error`) : les chiffres ne refusent jamais une PR.

## Limites assumées

- Le couplage lit les noms, il ne résout pas les types : une annotation écrite en chaîne n'est pas lue.
- La bibliothèque standard et les bibliothèques tierces du projet (`PySide6`, `gi`, `psycopg`, `yoyo`, `magic`, `tomlkit`) ne comptent pas dans le couplage : elles forment le socle.
- Les tokens ne sont pas le découpage exact de tous les modèles, mais les variations d'une PR à l'autre sont fidèles.
- Les chiffres de référence sont ceux de la CI, en Python 3.12 : `ast.unparse` peut changer quelques tokens d'une version de Python à l'autre.
- Une métrique est un thermomètre : écrire du code pour faire baisser un chiffre produit du code étrange.
