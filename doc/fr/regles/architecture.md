# Règles d'architecture

À lire avant toute modification de `src/` ou de `plugins/` ([#738](https://github.com/dascritch/machincast/issues/738)).
Ces règles reprennent les décisions déjà appliquées depuis [#773](https://github.com/dascritch/machincast/issues/773). Le pourquoi et les exemples sont dans le [motif port, adaptateurs et suite de contrat](../developpement/motif-port-adaptateur.md) et le [mémo de découplage](../developpement/memo-decouplage-ports-adaptateurs.md).

Le code existant ne suit pas encore ces règles partout. Un changement ne doit pas aggraver l'écart. Le [contrôle d'architecture](#vérification) du harnais compte les écarts, et refuse une PR qui en ajoute. Un exemple de code de l'existant ne vaut pas permission.

## Vocabulaire

| Terme | Ce que c'est | Où |
| --- | --- | --- |
| Point d'entrée | Le module qui lance un binaire, lit la configuration, ouvre les connexions et construit les objets | `__main__.py` de chaque binaire |
| Port | Un `Protocol` typé, limité aux opérations dont le code a besoin | `*_repository.py`, à côté du code qui s'en sert |
| Adaptateur | L'implémentation d'un port sur une technologie : PostgreSQL, GStreamer, Qt, système de fichiers | `*_postgres.py`, `queries.py`, `queries/` |
| Fake | Un adaptateur en mémoire, pour les tests | `tests/doubles/` |
| Règle métier | Une fonction ou une classe qui décide, sans entrée-sortie | `shared/*_rules.py`, `rule.py` d'un plugin, ou un module métier |

## Base de données

1. **Seuls les adaptateurs et les points d'entrée touchent la base.** Un module importe `psycopg`, `machincast.database` ou un module `queries` seulement s'il est un adaptateur ou un point d'entrée.
2. **Le code métier reçoit un port, jamais une connexion.** Une nouvelle fonction hors des adaptateurs ne prend pas de paramètre `connection`. Elle reçoit le port dont elle a besoin, par son constructeur ou ses paramètres.
3. **Aucune connexion optionnelle.** Pas de `if connection is not None`, de `assert connection is not None`, ni de double chemin entre un port et un accès direct. Le port remplace la connexion, en production comme en test.
4. **Un nouvel accès aux données crée ou étend un port.** Le port vient avec trois pièces : son adaptateur PostgreSQL, son fake dans `tests/doubles/` et une suite de contrat dans `tests/contrat/`, jouée sur le fake et sur PostgreSQL par Testcontainers. Pour un plugin, les trois pièces sont dans son répertoire ([son dépôt en base](../developpement/plugins.md#son-dépôt-en-base)). Les dépôts existants sont incomplets : en créer un ou en étendre un se discute d'abord avec l'auteur du ticket ([dépôts et ports](base-de-donnees.md#dépôts-et-ports)).
5. **Le SQL reste dans les adaptateurs.** Un adaptateur ne contient pas de règle métier : il lit, écrit, et rend des valeurs typées, dès les modules `queries` ([#1016](https://github.com/dascritch/machincast/issues/1016)).
6. **Une transaction appartient à l'appelant de plus haut niveau.** C'est le point d'entrée, ou le service qui coordonne une action. Un port ne l'ouvre pas à l'insu de son appelant.
7. **Les tests d'une règle métier se passent de PostgreSQL.** Ils utilisent le fake. Un test qui demande `empty_database` vérifie un adaptateur ou un parcours complet, jamais une règle.

## Dépendances et état global

8. **Les dépendances sont injectées.** Une classe reçoit ses collaborateurs par son constructeur : ports, horloge, `points` des plugins, état des plugins. Elle ne les lit pas dans une variable de module.
9. **`plugins.active()` ne se lit que dans les points d'entrée.** Une fenêtre, un service ou l'ordonnanceur reçoit `points` ou l'état des plugins en paramètre.
10. **Le cœur teste une fonction offerte, jamais un plugin** : `"feeds" in offered`, l'ensemble que le point d'entrée injecte ([#1169](https://github.com/dascritch/machincast/issues/1169)). Le manifest du plugin nomme la fonction qu'il active ; le cœur ne connaît pas les plugins.
11. **L'horloge et le hasard sont injectés** (`machincast.clock`, `machincast.randomness`), pour les tests en temps virtuel.

## Couches

12. **Le métier n'importe ni Qt ni GStreamer.** Qt ne s'importe que dans `interface/`, GStreamer que dans les modules qui lisent ou jouent du son. Une règle métier n'importe ni l'un ni l'autre.
13. **Les binaires ne s'importent pas entre eux.** `player/`, `indexer/` et `webserver/` n'importent pas `interface/`, et inversement. Le code commun va dans `shared/`.
14. **`shared/` ne dépend d'aucun binaire.**
15. **Un plugin dépend des points d'extension et de ports, pas des modules internes du cœur.** Il reçoit dans la charge utile les valeurs dont il a besoin, jamais une fonction du cœur. Pour la base, il déclare son dépôt, que le cœur construit et lui donne ([#925](https://github.com/dascritch/machincast/issues/925)). Aucune charge utile ne contient la connexion. D'un autre plugin, il n'importe que le contrat, ses modules `api` et `api_panel`, et le demande dans son manifest avant sa version majeure suivante ([#1138](https://github.com/dascritch/machincast/issues/1138), [offrir un point](../developpement/plugins.md#offrir-un-point-à-dautres-plugins)).

## Documentation

16. **Un exemple de code dans un guide suit ces règles.** Si un guide montre l'existant qui ne les suit pas, il le dit, et renvoie à cette page.

## Cœur audio et plugins

17. **Aucun état modifiable n'est partagé entre le cœur audio et un plugin, ni entre fils** ([#1155](https://github.com/dascritch/machincast/issues/1155)). Entre `Machin player`, ou `Machin cast`, et un plugin ne passent que des valeurs immuables, jamais un message protobuf : le cœur donne une photographie, le plugin rend une réponse, le cœur la valide. `Points` fige les données de chaque point (`machincast.plugins.frozen`) ; un type du contrat est une `dataclass(frozen=True)`. Un module de plugin que `Machin player` charge ne garde rien dans ses variables, ne lance ni fil ni processus, et n'importe pas `machincast.player`. L'immutabilité protège des erreurs, pas d'un plugin malveillant, qui a les droits du processus.

## Cycles entre modules

18. **Les modules du cœur et des plugins ne s'importent pas en cercle au chargement** ([#1208](https://github.com/dascritch/machincast/issues/1208)). Le contrôle lit les imports de tête de module, hors `TYPE_CHECKING` et hors corps de fonctions, et refuse chaque cycle en nommant sa chaîne complète : `python -m harness.architecture --rule cycles`. Quand un groupe de modules contient plusieurs cycles, chacun a son écart, en partant de son plus petit module. Un import différé dans une fonction casse le cycle au chargement ; `preferences` importe ainsi `dialogs` dans ses fonctions.

## Dépendances en boucle

19. **Aucune dépendance en boucle**, entre modules ni entre paquets ([#1199](https://github.com/dascritch/machincast/issues/1199)).
	Le contrôle suit les imports de tête de module et ceux des fonctions, hors `TYPE_CHECKING`, et avertit tant qu'il reste des boucles, sans en accepter une de plus que la [référence](#vérification).
	Deux modules qui dépendent l'un de l'autre ne se testent, ne se déplacent et ne se comprennent qu'ensemble.
	Un import dans une fonction évite l'erreur au chargement, mais la boucle reste, et compte.
	Pour défaire une boucle : mettre ce que les deux partagent dans un troisième module, ou faire dépendre l'un des deux d'un port.

## Vérification

`python -m harness.architecture` compte les écarts à ces règles ; la CI et `bin/Machin dev-test` jouent les mêmes contrôles ([où sont les écarts](#où-sont-les-écarts)).

**Une PR n'ajoute pas d'écart** ([#906](https://github.com/dascritch/machincast/issues/906)).
La référence, `harness/architecture_baseline.json`, garde le nombre d'écarts de chaque règle qui en a encore, fichier par fichier.

- Plus d'écarts que la référence : le contrôle échoue, et donne la règle, puis les écarts des fichiers qui en ont gagné, avec leur ligne.
	Le nouveau est parmi eux.
- Autant d'écarts : il réussit, même si du code est passé d'un fichier à un autre.
- Moins d'écarts : il réussit, et propose de baisser la référence.
	Le faire dans la même PR, sans quoi une autre pourrait reprendre la place gagnée.

`python -m harness.architecture --update-baseline` réécrit la référence, dans les deux sens.
Un écart de plus, inévitable, s'accepte ainsi : la hausse se voit dans le diff de la PR, et sa description la justifie.
Si deux PR changent la référence, celle qui est fusionnée en second la réécrit après son `git rebase`.

Point de départ au 16 décembre 2026, hors adaptateurs et points d'entrée, dans `src/machincast` :

| Écart | Nombre |
| --- | --- |
| Fichiers qui importent la base | 82 |
| Fonctions qui prennent un paramètre `connection` | 262 |
| Tests `connection is None` ou `is not None` | 15 |
| Appels `enabled("…")` | 5 |
| Fichiers d'un binaire qui importent un autre binaire | 17 |

### Où sont les écarts

Des tests lisent le code, règle par règle, comme ceux d'ArchUnit ([#1160](https://github.com/dascritch/machincast/issues/1160), `harness/architecture.py`, [`architecture.feature`](../../../tests/features/architecture.feature)) :

- une règle qui a encore des écarts **avertit** : combien, et dans quels fichiers ; elle échoue s'il y en a plus que dans la référence ;
- une règle suivie partout **échoue** au premier écart : un port sans adaptateur ni suite de contrat (4), `plugins.active()` dans `player/` (9), un plugin cherché par son nom (10), Qt hors des écrans et une règle métier qui importe Qt ou GStreamer (12), `shared/` qui dépend d'un binaire (14), la connexion dans une charge utile (15), une question de Machin player aux plugins qui n'est pas d'un type figé, un module de plugin de Machin player qui garde un état, importe `machincast.player` ou lance un fil ou un processus (17), un cycle d'imports au chargement entre modules (18).

Les règles 12 à 14 valent aussi pour une dépendance qui passe par un autre module, et la règle 19 pour une boucle ([#1199](https://github.com/dascritch/machincast/issues/1199), `harness/dependencies.py`).
Le contrôle donne alors le chemin entier, chaque module avec la ligne de son import :

```
src/machincast/interface/window.py:80 : interface.window:80 → installation:77 → indexer.indexer
src/machincast/indexer/__main__.py:90 : indexer.__main__:90 → interface.indexing_log:21 → indexer.__main__
```

- Pour une boucle entre paquets, chaque étape nomme le module qui importe ; deux étapes de suite sont dans des paquets qui se suivent.
- Une même boucle peut se dire de plusieurs façons : chaque import pris dans une boucle donne la plus courte où il passe.
	Le nombre d'écarts est donc celui des chemins, pas celui des imports à retirer.
- `shared/` et les règles métier n'en ont aucune : un premier écart y fait échouer le contrôle.

```bash
python -m harness.architecture                    # chaque écart, avec son fichier et sa ligne
python -m harness.architecture --summary          # une ligne par règle
python -m harness.architecture --rule connexion   # une seule règle
python -m harness.architecture --update-baseline  # réécrit la référence
python -m harness.architecture --hotspots         # les 10 fichiers à découpler en premier ; --hotspots 50, les 50
```

Par où commencer : [les fichiers à découpler en premier](../developpement/metriques.md#les-fichiers-à-découpler-en-premier).

La CI les joue à chaque PR (job « Règles du code »), et donne le compte dans son résumé.
Le commentaire de qualité de la PR le donne aussi ([la CI](../developpement/metriques.md#la-ci)).
Claude Code joue les règles qui échouent après chaque fichier de `player/` ou de plugin qu'il modifie ([agent de code](../developpement/agent.md#le-contrôle-après-chaque-modification)).
Une règle qui n'a plus d'écart le dit : la passer à `blocking=True` dans `harness/architecture.py`, la déplacer dans `architecture.feature`, et réécrire la référence.
