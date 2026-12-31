# Métriques de code

La CI calcule les métriques de chaque PR, comparées à sa branche de base, et les publie en commentaire ou dans le résumé du job ([#738](https://github.com/dascritch/machincast/issues/738)).
Ce sont des **repères**, pas un barème : le code de MachinCast part de chiffres élevés, et le but est de les faire baisser au fil des refactorings.

## Ce qui est mesuré

Le périmètre est `src/machincast/`, hors `interface/ui/` (écrans compilés par `pyside6-uic`) et hors tests.

| Mesure | Ce qu'elle dit | Valeur attendue | Sens souhaité |
| --- | --- | --- | --- |
| Volume de code lu (tokens, `o200k_base`) | Le coût de lecture du code, sans commentaires, docstrings ni mise en forme | Aucune | Moins |
| Chemins à tester, pire fonction (complexité cyclomatique) | Le nombre de cas de test pour couvrir la fonction la plus ramifiée | ≤ 10 par fonction (McCabe) | Moins |
| Poids des méthodes, pire classe (WMC) | La somme des complexités des méthodes d'une classe | ≤ 50 par classe | Moins |
| Difficulté de lecture (complexité cognitive) | La difficulté de compréhension, qui punit l'imbrication | Aucune, elle suit la cyclomatique | Moins |
| Cohésion, pire classe (TCC) | La part des paires de méthodes qui partagent un attribut | ≥ 0.5 (Bieman et Kang) | Plus |
| Manque de cohésion, pire classe (LCOM*) | La même chose à l'envers : 1 signifie plusieurs classes collées | ≤ 0.5 (Henderson-Sellers) | Moins |
| Dépendances sortantes, pire classe (fan-out) | Le nombre de types dont une classe dépend | ≤ 7 | Moins |
| Couplage total, pire classe (CBO) | Les types dont la classe dépend, plus ceux qui dépendent d'elle | ≤ 14 (Chidamber et Kemerer) | Moins |
| Éloignement de l'architecture idéale (D de Martin) | Le D moyen des couches, pondéré par leur nombre de modules | ≤ 0.3 (Robert Martin) | Moins |
| Liens vers une couche plus instable | Les liens vers une couche plus instable que soi | 0 | Moins |
| État modifiable après construction | Les attributs réassignables après la construction | Aucune, un thermomètre | À regarder |
| Affectations, boucles, lambdas | Des signaux de style, sans jugement | Aucune, des thermomètres | À regarder |

Une valeur hors de sa valeur attendue s'affiche en **gras** dans le commentaire, comme une analyse sanguine.
Ces seuils viennent de la littérature et restent des repères : aucun ne bloque une PR.

Le commentaire affiche aussi les **pires classes** (les plus couplées, puis les plus complexes) et les **couches** : Ca, Ce, I, A, D, et les couches dont chacune dépend.

## Les couches

Une couche est un sous-paquet de `machincast/` : `player`, `indexer`, `interface`, `shared`, `plugins`, `webserver`.
Les modules posés directement dans `machincast/` n'ont pas de couche : ce sont des outils partagés.

- **Ca** : les modules d'autres couches qui importent celle-ci.
- **Ce** : les modules de la couche qui importent une autre couche.
- **I** (instabilité) = Ce / (Ca + Ce), de 0 (stable) à 1 (instable).
- **A** (abstraction) : la part de classes abstraites (`Protocol`, `ABC`, `@abstractmethod`).
- **D** (distance) = |A + I − 1|, de 0 (sur la séquence principale) à 1.

Le commentaire met en **gras** une couche dont D dépasse 0.3 : elle est stable et concrète, ou instable et abstraite.

## Les fichiers à découpler en premier

`python -m harness.architecture --hotspots` classe les fichiers par leurs écarts aux [règles d'architecture](../regles/architecture.md#où-sont-les-écarts), multipliés par leurs révisions des 6 derniers mois ([#1199](https://github.com/dascritch/machincast/issues/1199)).
Un fichier plein d'écarts que personne ne touche peut attendre ; un fichier que chaque ticket modifie coûte à chaque fois.

```
Fichiers à découpler : 10 sur 113, 49 % des écarts × révisions sur 6 mois
  poids  écarts  révisions  complexité  fichier
    574      41         14           2  src/machincast/player/queries.py
    324      54          6          33  src/machincast/player/history.py
```

- **Combien** : 10 fichiers ; `--hotspots 50` en montre 50.
- **Écarts** : ceux des règles lues fichier par fichier. Une boucle ou une dépendance indirecte tient à plusieurs fichiers : `python -m harness.architecture --rule boucle` les donne.
- **Révisions** : les commits qui ont touché le fichier, sans les merges. Un fichier renommé repart de zéro, et une copie du dépôt sans tout son historique en compte trop peu.
- **Complexité** : la complexité cognitive du fichier. Elle ne compte pas dans le classement ; forte, elle dit que le découplage demandera plus de soin.

## Le lancer à la main

```bash
# Dépendances du harnais, avec les versions du dépôt
pip install -c constraints.txt tiktoken radon cognitive-complexity grimp pytest ruff mypy grpcio-tools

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

`.github/workflows/metriques.yml` a cinq jobs :

- **Jobs concernés** : dit, pour chaque job, si la PR touche ce qu'il vérifie (`python -m harness.code_changes`). Un job que la PR ne concerne pas est sauté, ce qu'un check requis accepte. Les portées :
  - Métriques de code : le Python de `src/machincast` et `harness/` ;
  - Qualité du code : tout fichier Python du dépôt, et `harness/architecture_baseline.json` ;
  - pour chacun, son workflow, `pyproject.toml`, `constraints.txt` et `harness/code_changes.py`.

  Une PR de documentation seule, ou qui ne touche qu'à `install.sh` ou au wrapper, ne lance aucun de ces deux jobs. Les jobs Documentation et Harnais, eux, tournent à chaque PR. Un lancement à la main les lance tous.
- **Documentation** : les tests d'intégrité de la documentation (`harness/tests/test_documentation_integrity.py`), les scénarios de ses règles d'écriture (`tests/socle/test_documentation.py`, sauf celui qui lance les binaires, [#1078](https://github.com/dascritch/machincast/issues/1078)) et la construction du site, à chaque PR, documentation seule comprise.
- **Harnais** : `ruff`, `mypy --strict` et les tests du harnais, à chaque PR : ils lisent le dépôt, et une PR peut en casser un sans toucher à `harness/` ([#1080](https://github.com/dascritch/machincast/issues/1080)). Il échoue en cas de problème, pour qu'un harnais cassé ne publie pas de faux chiffres.
- **Métriques de code** : calcule le commentaire, l'ajoute au résumé du job et le publie en commentaire de PR, en mettant à jour le commentaire existant.
  Il est informatif (`continue-on-error`) : les chiffres ne refusent jamais une PR.
  Une PR ouverte depuis un fork ne peut pas écrire de commentaire, le jeton y est en lecture seule : ses mesures restent dans le résumé du job.
- **Qualité du code** : `ruff check` et `ruff format --check` sur tout le dépôt, `mypy --strict` sur `src/`, et les règles d'architecture (`python -m harness.architecture --summary`), publiés dans un second commentaire.
  Pour l'architecture, un problème est un écart de plus que la [référence](../regles/architecture.md#vérification) ([#906](https://github.com/dascritch/machincast/issues/906)) ; le nombre d'écarts de chaque règle est dans le détail.
  Un défaut fait échouer le job ; pour qu'il refuse la fusion, il faut le déclarer comme check requis dans le ruleset du dépôt.
  Le commentaire est publié même en échec, pour expliquer pourquoi.

`.github/workflows/tests-ci.yml` a la même garde. Les jobs Décodage GStreamer et Contrat de l'ordonnanceur partent de leurs dossiers de tests (`tests/integration_ci/`, `tests/playback_steps.py` et `tests/contrat/son/`, `tests/contrat/`) et suivent leurs imports, de proche en proche, dans `src/machincast` et `tests/`. Un fichier modifié dans cette portée relance le job. La portée suit les tests sans liste à tenir à jour. Les fichiers non Python de `src/` (migrations, gabarits, traductions) relancent les deux jobs, par prudence. Un plugin qui a une suite de contrat (`plugins/<nom>/tests/contrat/`) relance le job Contrat quand son code, ses migrations ou ses tests changent ([#913](https://github.com/dascritch/machincast/issues/913)).
Les suites de contrat des ports du son se jouent dans les deux ([#1015](https://github.com/dascritch/machincast/issues/1015)) : le job Contrat, sans GStreamer, n'en joue que les doublures ; le job Décodage GStreamer joue aussi les adaptateurs.
La portée du décodage comprend l'interface Qt : `tests/integration_ci/lecture/test_priority.py` importe `indexer/__main__.py`, qui importe `interface/__main__.py`.

Le job Plugins modifiés joue tous les tests des plugins que la PR modifie, et eux seuls ([#1278](https://github.com/dascritch/machincast/issues/1278)) : la même garde donne leurs noms, `plugins=<noms>`, et il est sauté quand il n'y en a pas. Il a le poste de la suite complète, Ubuntu 26.04, PostgreSQL, Qt et GStreamer, dont il partage les étapes par des ancres YAML.

Ces jobs ne lancent pas la suite complète des scénarios, qui demande PostgreSQL, Qt et GStreamer : elle reste dans `bin/Machin dev-test`, et dans `tests-ci.yml` à la demande.

Le commentaire de qualité se lance à la main par `python -m harness.quality --output qualite.md` ; la commande sort en erreur dès qu'un contrôle trouve un problème.

## Limites assumées

- Le couplage lit les noms, il ne résout pas les types : une annotation écrite en chaîne n'est pas lue.
- `mypy` suit les imports : les écrans compilés par `pyside6-uic` sont typés malgré leur exclusion du lint.
- La bibliothèque standard et les bibliothèques tierces du projet (`PySide6`, `gi`, `psycopg`, `yoyo`, `magic`, `tomlkit`) ne comptent pas dans le couplage : elles forment le socle.
- Les tokens ne sont pas le découpage exact de tous les modèles, mais les variations d'une PR à l'autre sont fidèles.
- Les chiffres de référence sont ceux de la CI, en Python 3.12 : `ast.unparse` peut changer quelques tokens d'une version de Python à l'autre.
- Une métrique est un thermomètre : écrire du code pour faire baisser un chiffre produit du code étrange.
