# Règles d'architecture et agents : pourquoi la PR #896 ne les a pas suivies

Rapport du 16 décembre 2026, sur l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Question posée : pourquoi l'agent qui a écrit la [PR #896](https://github.com/dascritch/machincast/pull/896) (plugin virtuel « simulation », [#374](https://github.com/dascritch/machincast/issues/374)) n'a-t-il pas appliqué le [motif port, adaptateurs et suite de contrat](motif-port-adaptateur.md), et comment le faire respecter dans les prochaines PR et les prochains tickets ?

## Réponse courte

L'agent a appliqué la règle qu'on lui donnait. Le dépôt lui donnait la mauvaise.

1. Le guide des plugins, seule règle que `AGENTS.md` désigne pour un plugin, prescrivait l'appel direct `plugins.active().enabled("…")`. Un agent avait écrit ce modèle moins d'une heure et demie plus tôt, dans le socle des plugins virtuels.
2. Les documents d'architecture ne sont pas des règles : le sommaire les présente comme « des pistes de refactorisation, pas encore des décisions », et aucun fichier de `doc/fr/regles/` ni `AGENTS.md` n'y renvoie.
3. Aucun contrôle automatique ne mesure l'architecture. Les métriques sont informatives et aucun check n'est requis sur `preprod`.
4. Six des sept PR de [#374](https://github.com/dascritch/machincast/issues/374) ont été fusionnées 3 à 20 minutes après leur ouverture, et aucune n'a eu de relecture. Le harnais était le seul relecteur, et il ne regardait pas l'architecture.

## Les faits

### La série de PR

| PR | Objet | Ouverte | Fusionnée | Relectures |
| --- | --- | --- | --- | --- |
| [#891](https://github.com/dascritch/machincast/pull/891) | Socle des plugins virtuels | 15 déc. 15:46 | 16:06 | 0 |
| [#892](https://github.com/dascritch/machincast/pull/892) | `feed` | 16:16 | 16:23 | 0 |
| [#893](https://github.com/dascritch/machincast/pull/893) | `api` | 16:31 | 16:36 | 0 |
| [#894](https://github.com/dascritch/machincast/pull/894) | Cocher un plugin coche ceux qu'il demande | 16:39 | 16:56 | 0 |
| [#895](https://github.com/dascritch/machincast/pull/895) | `web_space` | 16:54 | 16:57 | 0 |
| [#896](https://github.com/dascritch/machincast/pull/896) | `simulation` | 17:11 | 17:19 | 0 |
| [#897](https://github.com/dascritch/machincast/pull/897) | `public_title` | 17:33 | 16 déc. 04:56 | 0 |

Heures UTC. Les commits sont signés Claude, sauf un commit de fusion dans la #895. Tous les checks de la #896 étaient verts.

### Ce que l'agent a lu

`AGENTS.md` dit de lire, avant de modifier le code, le bloc de règles qui correspond au contexte. Pour un plugin, la table désigne [plugins.md](plugins.md). Sa section « Un plugin virtuel : une fonction du cœur », écrite par la #891 (commit `251fa5c5`), donnait ce modèle :

```python
if plugins.active().enabled("feed"):
	...  # la fonction est offerte
```

La #896 l'a reproduit dans `interface/window.py`. Les #895 et #897 l'ont reproduit dans `webserver/__main__.py` et `interface/public_title.py`. Il y a aujourd'hui cinq appels `enabled("…")` dans `src/`.

### Ce que l'agent n'a pas lu

| Document | Créé | Statut affiché | Lien depuis `AGENTS.md` ou `doc/fr/regles/` |
| --- | --- | --- | --- |
| [Mémo de découplage, ports et adaptateurs](memo-decouplage-ports-adaptateurs.md) | 4 déc. | « pistes, pas encore des décisions » | aucun |
| [Événements et stratégie de tests](refactoring-evenements-et-tests.md) | 4 déc. | idem | aucun |
| [Motif : port, adaptateurs et suite de contrat](motif-port-adaptateur.md) | 14 déc. | idem | aucun |
| [Plan de travail de la refactorisation](plan-de-travail-refactorisation.md) | 13 déc. | plan | aucun |

`AGENTS.md` a été modifié pour la dernière fois le 8 décembre, avant le motif. Dans `doc/fr/regles/`, une seule règle reprend l'architecture : [interface.md](../regles/interface.md) demande que la règle métier d'une fiche soit hors Qt. Elle ne couvre ni les menus de la fenêtre ni les plugins.

Un agent lit les règles qu'on lui désigne et applique les exemples qu'elles donnent. Un mémo marqué « pas encore une décision » ne pèse pas contre un exemple de code dans un guide désigné comme règle.

### Ce que le harnais vérifie

| Contrôle | Bloque la PR | Voit l'architecture |
| --- | --- | --- |
| Qualité du code (ruff, mypy) | oui, si le check est requis | non |
| Métriques de code | non, `continue-on-error` | en partie : complexité, couplage, sans seuil |
| Décodage, contrat | oui, si le check est requis | non |

Le ruleset de `preprod` ne requiert aucun check : il exige une PR, rien de plus. `bin/Machin dev-test`, que les règles demandent de lancer avant une PR, ne joue pas le harnais.

## Les causes, par ordre de poids

1. **Une règle contraire au motif.** Le guide des plugins enseignait l'appel au registre global. C'est la cause directe.
2. **Une architecture sans statut de règle.** Les décisions prises (le motif est appliqué depuis [#773](https://github.com/dascritch/machincast/issues/773)) restent présentées comme des pistes.
3. **Aucun chemin de lecture.** `AGENTS.md` et `doc/fr/regles/` ne mènent pas aux documents d'architecture.
4. **Aucun contrôle bloquant.** Une régression d'architecture ne fait échouer aucun check, et aucun check n'est requis.
5. **Aucune relecture humaine.** Avec des fusions en quelques minutes, seul un contrôle automatique peut tenir la règle.

## Ce qu'il faut faire

### 1. Une règle d'architecture courte, dans `doc/fr/regles/`

Un fichier `doc/fr/regles/architecture.md`, impératif, d'une page, qui reprend les décisions prises et renvoie aux mémos pour le pourquoi :

- le cœur reçoit ses dépendances par son constructeur : ni `plugins.active()` ni connexion lue dans une variable de module, hors des points d'entrée des binaires (`__main__.py`) ;
- une règle métier est une fonction ou une classe sans psycopg ni Qt, testée sans base ;
- un accès aux données passe par un port (`Protocol`), avec un fake dans `tests/doubles/` et une suite de contrat dans `tests/contrat/` ;
- aucune branche `if connection is not None` dans la logique : le port remplace la connexion ;
- un plugin virtuel lit son état par l'objet injecté, jamais par `plugins.active()` dans une fenêtre ;
- un exemple de code dans un guide suit ces règles, ou dit qu'il montre l'existant à ne pas reproduire.

`AGENTS.md` l'ajoute à sa table, sur la ligne « Toute modification de `src/` ou de `plugins/` », et à ses impératifs. Le sommaire du guide du développement cesse de présenter le motif comme une piste.

### 2. Corriger les exemples qui contredisent la règle

- La section « Un plugin virtuel » de [plugins.md](plugins.md) remplace son exemple par l'objet injecté du lot A2 de la [tranche 7](plugins-et-ports.md#plan-de-travail-de-la-tranche-7). En attendant ce lot, elle marque l'exemple comme l'existant à ne pas étendre. L'encadré de tête du guide le fait déjà en partie.
- Relire de la même façon les exemples de code des autres guides désignés par `AGENTS.md`.

### 3. Un contrôle d'architecture bloquant dans le harnais

Un module `harness/architecture.py`, joué par un job « Architecture » de `metriques.yml` et par `bin/Machin dev-test`. Il lit le code par `ast`, sans l'exécuter, et compte ce que la règle interdit :

| Compteur | Ce qu'il compte | Valeur au 16 décembre |
| --- | --- | --- |
| `registre_global` | appels à `plugins.active()` dans `src/machincast`, hors de `plugins/` et des `__main__.py` | à mesurer |
| `etat_de_plugin` | appels à `enabled("…")` dans `src/machincast` | 5 |
| `connexion_optionnelle` | `if connection is not None` et `assert connection is not None` dans `player/` | à mesurer |
| `connexion_dans_les_charges` | clés `"connection"` des charges d'un point d'extension | à mesurer |
| `couches` | imports interdits : Qt hors de `interface/`, `interface` depuis `player/`, `indexer/` ou `shared/`, psycopg dans un module de règle | à mesurer |

Les valeurs de `preprod` sont gardées dans `harness/architecture_baseline.json`. Le job échoue si un compteur monte. Il passe s'il baisse, et la PR abaisse alors la référence. Monter la référence demande de modifier ce fichier : la PR le montre, et sa description doit le justifier.

Avec ce contrôle, la #896 et la #897 auraient échoué (`etat_de_plugin` +1 chacune). L'agent aurait lu le message d'échec, qui renvoie à `doc/fr/regles/architecture.md`.

Le compteur `couches` peut s'appuyer sur [import-linter](https://github.com/seddonym/import-linter), qui déclare les couches dans `pyproject.toml`. Un module maison suffit pour les quatre autres.

### 4. Rendre les checks requis

Le ruleset de `preprod` ajoute en checks requis : Qualité du code, Architecture, Décodage GStreamer, Contrat de l'ordonnanceur. Un job sauté par la garde « Jobs concernés » reste accepté. Ce réglage appartient au propriétaire du dépôt.

### 5. Le ticket et la PR

- Le modèle de PR ajoute une case : « Règles d'architecture respectées ; aucun compteur du harnais d'architecture en hausse, ou hausse justifiée ici ».
- Un modèle de ticket de fonctionnalité (`.github/ISSUE_TEMPLATE/`, qui n'a aujourd'hui qu'un modèle de bogue) demande, pour un ticket qui touche `src/` : les ports concernés, les dépendances injectées, les tests sans base prévus.
- Un ticket qui crée un motif réutilisable, comme le socle de [#374](https://github.com/dascritch/machincast/issues/374), passe par une relecture humaine avant les PR qui le reproduisent. Le socle d'une série fixe l'exemple que les PR suivantes copient.

## Ordre proposé

| Étape | Nature | Ticket |
| --- | --- | --- |
| Règle `doc/fr/regles/architecture.md`, `AGENTS.md`, sommaire, exemple de `plugins.md` | documentation | aucun |
| Contrôle `harness/architecture.py`, sa référence, son job, `bin/Machin dev-test` | code | à ouvrir, rattaché à [#738](https://github.com/dascritch/machincast/issues/738) |
| Checks requis sur `preprod` | réglage du dépôt | aucun |
| Modèles de PR et de ticket | configuration du dépôt | avec le contrôle |

Le contrôle devient le lot A0 de la [tranche 7](plugins-et-ports.md#plan-de-travail-de-la-tranche-7), élargi : A0 prévoyait des compteurs informatifs, le contrôle les rend bloquants.

## Limites de ce rapport

- Je n'ai pas accès à la session de l'agent qui a écrit la #896 : ce qu'il a lu se déduit des règles du dépôt à ce moment et de ce qu'il a produit.
- Les valeurs « à mesurer » le seront par le contrôle lui-même.
- Les heures des PR viennent de l'API GitHub.

## Références

- [Plugins et ports : couplage et testabilité](plugins-et-ports.md)
- [Motif : port, adaptateurs et suite de contrat](motif-port-adaptateur.md)
- [Métriques de code](metriques.md)
- [Règles du développement](../regles/developpement.md)
