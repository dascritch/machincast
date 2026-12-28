# Plugins et ports : couplage et testabilité

Rapport du 15 décembre 2026, sur l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
Question posée : les plugins entrent-ils en tension avec le motif [port, adaptateurs et suite de contrat](motif-port-adaptateur.md), et rendent-ils le code plus difficile à tester ?

## Réponse

Oui, sur quatre points précis. Le principe des plugins et celui des ports poursuivent le même but : le cœur ne dépend pas de ce qu'on lui branche. La tension vient de la façon dont les plugins sont aujourd'hui raccordés au cœur.

1. Un registre global, `plugins.active()`, que le code lit directement.
2. Une connexion PostgreSQL passée dans la charge utile de plusieurs points d'extension.
3. Des plugins qui importent le cœur largement, interface Qt comprise, et qui se testent sur une vraie base.
4. Des plugins virtuels ([#374](https://github.com/dascritch/machincast/issues/374)) qui répètent le même test d'état à chaque endroit d'usage.

Chacun de ces points défait en partie ce que [#848](https://github.com/dascritch/machincast/issues/848) et [#772](https://github.com/dascritch/machincast/issues/772) obtiennent pour le cœur de diffusion.

## Ce qui va déjà dans le bon sens

- Le cœur n'importe jamais un plugin. Il publie des points d'extension nommés (`machincast.plugins.points.CORE`) et les plugins s'y abonnent. La dépendance est inversée.
- `Broadcast` reçoit ses `points` par son constructeur (`points: Points | None = None`). Un test lui donne un `Points()` neuf : `tests/lecture/test_sound_gain.py` et `test_sound_effects.py` le font.
- `Points.notify` appelle chaque abonné dans un fil à part et consigne ses exceptions. Un plugin en échec ne bloque pas la diffusion.
- Le point `player.before_choice` donne au plugin une fonction `last_play(banques)` au lieu d'un accès à l'historique. C'est le motif à généraliser.

## Les quatre tensions

### 1. Le registre global

`machincast.plugins` garde l'état dans une variable de module, `_active`, que `load` remplace (`global _active`). Le code l'atteint par `plugins.active()`.

- Dans le lecteur, `__main__.py` lit le registre une fois et passe `points` à `Broadcast`. `Scheduler._before_choice` (`rundown.py`, ligne 1165) relit `plugins.active().points`. Deux chemins pour la même chose : un test qui injecte `points` dans `Broadcast` ne change rien pour l'ordonnanceur.
- Dans l'interface, `window.py` appelle `plugins.active().enabled("feed")`, `enabled("api")` et, depuis la [PR #896](https://github.com/dascritch/machincast/pull/896), `enabled("simulation")`.
- Les tests de l'interface compensent par un drapeau par plugin dans le contexte (`tests/interface_steps.py` : `feed_plugin`, `api_plugin`, `simulation_plugin`) et par `plugins.load_late`. Chaque plugin virtuel ajoute un drapeau.

Le recensement par `git grep` (motif approximatif) trouve des appels à l'API des plugins dans 23 fichiers de `src/machincast`, dont quatre du lecteur : `broadcast.py`, `rundown.py`, `plugin_points.py` et `__main__.py`.

### 2. La connexion dans la charge utile

Plusieurs points transmettent `connection` au plugin : `player.before_choice`, `player.sound_gain`, `player.sound_effects`.
Ceux de l'interface ne la donnent plus : le cœur construit le dépôt de chaque plugin ([#925](https://github.com/dascritch/machincast/issues/925)).

- Pour préparer cette charge, `plugin_points.py` lit la base : `event_data` et `sequence_data` ouvrent une transaction, `_sound_data` lit `queries.sound_properties`.
- `rundown.py` garde trois `assert connection is not None` (lignes 421, 432 et 518), et `_before_choice` exige une connexion pour lire `queries.playing_parameters`.
- La relecture de la [PR #862](https://github.com/dascritch/machincast/pull/862) sur [#848](https://github.com/dascritch/machincast/issues/848) relevait d'autres `assert connection is not None` dans `broadcast.py` (`_public_text`, `event_data`). Ils n'apparaissent plus dans `preprod` au 15 décembre ; je n'ai pas cherché quel commit les a retirés.

Le ticket [#848](https://github.com/dascritch/machincast/issues/848) laisse la connexion relayée aux plugins. Le test sans PostgreSQL s'arrête donc là où un plugin est abonné à un point qui transmet la connexion. Les ports retirent la base du cœur, la charge utile des points l'y remet.

### 3. Des plugins arrimés au cœur et à la base

- Les plugins importent beaucoup `machincast.database`, `machincast.configuration`, `machincast.clock` et `machincast.interface` (dont `interface.card`, `interface.event_card`, `interface.lists`). Ces importations couvrent sources et tests.
- Seules les parties de Machin player de `timely_station_id` et de `loudness_normalization` reçoivent encore une `connection`, par les points ci-dessus : elles attendent [#848](https://github.com/dascritch/machincast/issues/848). Les autres plugins n'atteignent la base que par leur port.
- Leurs tests partent de `tests.conftest`. Depuis l'épopée [#907](https://github.com/dascritch/machincast/issues/907), leurs règles se jouent sur un dépôt en mémoire (`*_rules.feature`) ; seuls le plugin dans MachinCast et la suite de contrat demandent une vraie base. Les tests des plugins virtuels (`api`, `feed`, `simulation`, `web_space`) y restent. Certains ajoutent le `src/` d'un autre plugin au `sys.path` (`rerun` charge `alternation` et `push`).
- Le script `tests/integration_ci/lancer.sh` joue leurs tests dossier par dossier, dans le groupe `plugins`.

Le [plan de travail](plan-de-travail-refactorisation.md) précise qu'aucun service PostgreSQL n'entre dans les jobs des PR. Le groupe `plugins` ne joue que dans la suite complète, déclenchée à la main, qui installe PostgreSQL dans son conteneur (`tests/integration_ci/preparer.sh`). Des tests des plugins, seules les suites de contrat (`plugins/*/tests/contrat/`) jouent dans un job des PR, avec Testcontainers.

### 4. Les plugins virtuels

Un plugin virtuel garde sa fonction dans le cœur, qui lit l'état du plugin avant de l'offrir ([plugins.md](plugins.md)).

- Le test `plugins.active().enabled(nom)` se répète à chaque point d'usage : menu, réouverture d'onglet, démarrage.
- Il n'existe aucun port pour ce test, donc aucun fake : le contexte de test simule l'état par un drapeau.
- Le coût d'un plugin virtuel est faible en complexité (+1 pour la [PR #896](https://github.com/dascritch/machincast/pull/896)). Il croît avec leur nombre : feed, api, web, simulation, titrage public.

## Pourquoi cela rend les tests plus difficiles

| Situation | Ce qui manque |
| --- | --- |
| Tester la diffusion avec un plugin abonné à `player.event_start` | La charge utile exige une connexion. |
| Tester `Scheduler` avec un plugin sur `before_choice` | Le registre global répond, pas le `points` injecté. |
| Tester une fenêtre de l'interface avec ou sans un plugin | Un drapeau de plus dans `Context`, plus `load_late`. |
| Tester la règle d'un plugin | La base PostgreSQL de test. |

## Pistes

Elles suivent le motif existant. Je les propose dans cet ordre.

1. **Injecter l'état des plugins.** Le constructeur de `Scheduler` reçoit `points`, comme `Broadcast`. L'interface reçoit un objet `Offered` (ou un `Protocol` équivalent) qui répond à `feed`, `api`, `simulation`, construit une fois depuis `plugins.active()`. Le contexte de test remplace les drapeaux par plugin par cet objet.
2. **Retirer `connection` des charges utiles du lecteur.** Chaque point reçoit des valeurs déjà lues, ou une fonction de lecture limitée à son besoin, comme `last_play`. Les plugins qui lisent la base le font par leur propre contexte (`plugin.context`). Étape compatible : ajouter les valeurs, garder `connection` le temps de migrer les plugins, puis la retirer.
3. **Séparer la règle de l'accès dans un plugin.** `machincast_loudness_normalization.rule` et `machincast_push.model` en sont des exemples : une règle testée sans base, un `queries.py` mince derrière. Un plugin qui range du SQL reprend le motif : `Protocol`, fake, suite de contrat.
4. **Tester les points eux-mêmes.** Une suite de contrat pour `Points` : un abonné fake reçoit la charge attendue pour chaque point de `CORE`, avec et sans plugin réel. Un point dont la charge change casse un test.
5. **Surveiller par le harnais.** Un ratchet de métrique sur le nombre d'appels à `plugins.active()` hors de `plugins/`, et sur `connection` dans les charges de `plugin_points.py`. [#848](https://github.com/dascritch/machincast/issues/848) le laisse hors périmètre.

## Où cela se place

- Les pistes forment la [tranche 7](plan-de-travail-refactorisation.md#tranche-7--découplage-des-plugins) du plan de travail. La section suivante la découpe en lots.
- Les pistes 1 et 2 touchent les fichiers de [#848](https://github.com/dascritch/machincast/issues/848) (`rundown.py`, `broadcast.py`, `plugin_points.py`). Leurs lots attendent ce ticket.
- Une règle peut s'écrire dès maintenant : tout nouveau plugin virtuel de [#374](https://github.com/dascritch/machincast/issues/374) lit son état par un objet injecté, jamais par `plugins.active()` dans le code d'une fenêtre. La [PR #896](https://github.com/dascritch/machincast/pull/896) est fusionnée avec l'appel direct. Le [guide des plugins](plugins.md) donne les règles à suivre en attendant.

## Plan de travail de la tranche 7

Ce plan découpe les pistes en lots, pour les confier à des agents qui travaillent en parallèle. Un lot donne un ticket, une branche et une PR. L'inventaire vient de `preprod` au 15 décembre 2026.

### Règles communes à chaque lot

1. **Ticket.** Chaque lot a son ticket GitHub, rattaché à [#738](https://github.com/dascritch/machincast/issues/738). Si le ticket n'existe pas, l'agent rédige la user story et attend qu'elle soit acceptée.
2. **Branche.** `dev/<ticket>-<sujet>`, tirée de `preprod`, dans un worktree. Elle est poussée sur `upstream`, et la PR va vers `preprod`. Une correction est un nouveau commit. La remise à jour se fait par `git rebase` sur `preprod`.
3. **Fichiers réservés.** Un lot ne modifie que les fichiers de sa ligne. Un fichier partagé appartient au premier lot qui le nomme, et les autres lots attendent la fusion de celui-ci. La [table des conflits](#fichiers-partagés) le dit pour chaque fichier.
4. **Comportement inchangé.** Aucun scénario existant ne change ce qu'il attend. Un lot ajoute des tests, il n'en retire que s'ils sont remplacés par un test équivalent plus rapide, avec la liste des remplacements dans la PR.
5. **Tests locaux avant la PR.** `ruff check . && ruff format --check .`, `mypy --strict src/` et le `mypy` du plugin, `pytest plugins/<nom>/tests`, la suite de contrat touchée, et les scénarios ciblés du cœur (`bin/Machin dev-test --scenarios …`). La PR liste ce qui a été joué.
6. **Métriques.** La complexité totale et le compteur du ratchet (lot A0) ne montent pas. Un lot qui les fait monter explique pourquoi dans la PR.
7. **Documentation.** Un lot qui change un point d'extension met à jour sa description dans `machincast.plugins.points.CORE` et la section du [guide des plugins](plugins.md) qui en parle.
8. **Fusion.** Elle appartient au mainteneur. Un agent ne fusionne pas sa PR.

### Phase A : le socle, dans le cœur

| Lot | Objet | Fichiers | Attend | Parallèle avec |
| --- | --- | --- | --- | --- |
| A0 | Ratchet du harnais | `harness/`, `harness/tests/`, [metriques.md](metriques.md) | rien | tout |
| A1 | `points` injecté dans `Scheduler` | `player/rundown.py`, `player/__main__.py`, `tests/lecture/` | [#848](https://github.com/dascritch/machincast/issues/848), étape de l'ordonnanceur | A0, A2, A3, A5 |
| A2 | État des plugins virtuels injecté dans l'interface | `interface/offered.py` (nouveau), `interface/window.py`, `tests/interface_steps.py`, tests de `api`, `feed`, `simulation`, `web_space` | rien | A0, A1, A3, A5 |
| A3 | Suite de contrat des points | `tests/doubles/points.py`, `tests/contrat/test_points.py` | rien | tout |
| A4 | Charges du lecteur sans connexion | `player/plugin_points.py`, `player/rundown.py`, `plugins/points.py`, deux plugins | A1, A3 | phase B, sauf B03 et B04 |
| A5 | Tests des plugins sans `sys.path` | `plugins/*/tests/conftest.py`, `tests/plugins_support.py` (nouveau) | rien | A0 à A3 |
| A6 | Job CI des tests sans base des plugins | `.github/workflows/tests-ci.yml`, `tests/integration_ci/test_ci_reports.py` | A5 | A0 à A4 |

#### A0 : ratchet du harnais

Deux compteurs, publiés dans le commentaire des métriques de chaque PR, avec la valeur de `preprod` en référence :

- les appels à `plugins.active()` dans `src/machincast`, hors de `src/machincast/plugins/` (33 au 15 décembre) ;
- les clés `"connection"` dans les charges construites par `player/plugin_points.py`, `indexer/plugin_points.py` et les appels à `points.collect` de l'interface.

Critère d'acceptation : une PR qui ajoute un appel voit le compteur monter dans son commentaire. Le harnais a ses tests dans `harness/tests/`.

#### A1 : `points` injecté dans `Scheduler`

- Le constructeur de `Scheduler` reçoit `points: Points | None`, comme `Broadcast`.
- `_before_choice` lit `self.points`, et la lecture de `plugins.active()` dans `rundown.py` disparaît.
- `player/__main__.py` passe le même `points` à `Broadcast` et à `Scheduler`.
- Test : un `Scheduler` construit avec un `Points()` neuf et un abonné de test sur `player.before_choice` voit l'abonné consulté. Le registre global reste vide pendant le test.

#### A2 : état des plugins virtuels injecté dans l'interface

- Un objet `Offered` (dataclass figée) répond à `feed`, `api`, `simulation` et aux plugins virtuels à venir. `Offered.from_loaded(plugins.active())` le construit au démarrage.
- `window.py` reçoit `Offered` et ne lit plus `plugins.active().enabled(...)`.
- `tests/interface_steps.py` remplace les drapeaux `feed_plugin`, `api_plugin` et `simulation_plugin` par un `Offered`, et ses étapes « sans le plugin … » construisent un `Offered` sans ce plugin.
- `plugins.load_late` reste pour les tests qui chargent un plugin réel.
- Critère d'acceptation : plus aucun `enabled("…")` dans `interface/window.py`, et les scénarios des quatre plugins virtuels passent sans changer ce qu'ils attendent.

#### A3 : suite de contrat des points

- `tests/doubles/points.py` : un abonné enregistreur qui garde chaque charge reçue.
- `tests/contrat/test_points.py` : pour chaque point du lecteur et de l'indexeur, la liste des clés de la charge. Le test déclenche le point par le code du cœur (`plugin_points.py`) et compare les clés reçues à la liste attendue.
- La liste attendue vient des descriptions de `CORE`. Un point dont la charge change casse le test, qui renvoie à sa description.
- Critère d'acceptation : la suite joue sans PostgreSQL dans le job « Contrat ».

#### A4 : charges du lecteur sans connexion

Deux plugins lisent la connexion d'un point du lecteur :

| Point | Plugin | Ce qu'il lit par la connexion | Remplacement |
| --- | --- | --- | --- |
| `player.sound_gain`, `player.sound_effects` | `loudness_normalization` (`gain.py`) | `PostgresLevels.own(bank)` | une clé `bank_properties`, lue par le cœur avec les propriétés du sonore dans `_sound_data` |
| `player.before_choice` | `timely_station_id` (`station.py`) | `PostgresStation.regular(event)`, `PostgresStation.banks(noms)` | une clé `event_properties`, et une fonction `bank_identifiers(noms)`, sur le modèle de `last_play` |

Étapes, dans une seule PR :

1. Le cœur ajoute les nouvelles clés, et garde `connection` dans la charge.
2. Les deux plugins lisent les nouvelles clés. Leurs tests de règle se passent de base.
3. La suite A3 fixe les nouvelles clés.
4. `connection` reste dans les charges du lecteur jusqu'à la phase C, pour les plugins tiers éventuels. Sa description dans `CORE` la marque comme dépréciée.

Critère d'acceptation : le compteur A0 des charges du lecteur ne compte plus que les clés dépréciées, et aucun plugin du dépôt ne les lit.

#### A5 : tests des plugins sans `sys.path`

- `tests/plugins_support.py` : une fonction `plugin_paths(*noms)` qui ajoute le `src/` du plugin testé et de ceux qu'il demande. Les plugins demandés se lisent dans `requires.plugins` du manifest, ou dans une liste déclarée par le `conftest.py`.
- Les 18 `conftest.py` de `plugins/*/tests` appellent cette fonction à la place de leurs `sys.path.insert`.
- `rerun` (qui charge `alternation` et `push`) et `calendar` (qui charge `alternation` et `rerun`) déclarent leurs plugins de test. Les seuls sources de plugin qui en importent un autre sont `php_implant` et `push_filesystem`, qui demandent `push` et implémentent son port `machincast_push.transport` ([#1138](https://github.com/dascritch/machincast/issues/1138), [#1152](https://github.com/dascritch/machincast/issues/1152)).
- Ce lot touche tous les `conftest.py` des plugins. Il passe avant la phase B.

#### A6 : job CI des tests sans base des plugins

- Les tests de plugins ne jouent aujourd'hui que dans la suite complète (groupe `plugins` de `tests/integration_ci/lancer.sh`, déclenchée à la main). Aucun ne joue dans les jobs des PR.
- Un job « Plugins (règles et contrats) » joue `plugins/*/tests/regles/` sans PostgreSQL, et `plugins/*/tests/contrat/` avec Testcontainers, comme le job « Contrat ».
- Il dépend de la garde `changements`, comme les autres jobs des PR.
- `tests/integration_ci/test_ci_reports.py` connaît le nouveau job.
- Critère d'acceptation : le job tourne, vide ou presque, avant la phase B ; chaque lot B y ajoute ses tests.

### Phase B : un lot par plugin

#### La recette

Chaque lot applique les mêmes étapes à un plugin. Un agent ne prend qu'un lot à la fois.

1. **Inventaire.** Lister dans la PR les fonctions de `queries.py`, celles qui lisent la connexion d'une charge utile (`data["connection"]`), et les tests qui demandent `empty_database` ou `open_connection`.
2. **Règle.** Extraire les décisions du plugin dans un module sans connexion ni Qt (`rule.py` ou un nom métier), sur le modèle de `machincast_loudness_normalization.rule` et `machincast_push.model`.
3. **Port.** Déclarer dans `ports.py` un `Protocol` limité à ce que la règle et les sections demandent à la base. `queries.py` devient l'adaptateur PostgreSQL de ce port.
4. **Fake.** `plugins/<nom>/tests/doubles.py`, un dépôt en mémoire qui satisfait le port.
5. **Contrat.** `plugins/<nom>/tests/contrat/`, une suite jouée sur le fake et sur PostgreSQL par Testcontainers, sur le modèle de `tests/contrat/test_schedule_repository.py`. Un plugin qui a des `migrations/` les applique au conteneur après celles du cœur.
6. **Règles en CI.** Les tests de la règle vont dans `plugins/<nom>/tests/regles/`, joués par le job A6. Les scénarios BDD restent où ils sont, sur la vraie base, dans la suite complète.
7. **Sections et fenêtres.** Les sections de fiche et les fenêtres reçoivent le port, ou une fabrique, au lieu de la connexion, quand le point le permet. Pour les points de l'interface qui transmettent encore la connexion, la section construit l'adaptateur à partir de celle-ci, en un seul endroit, dans `__init__.py`.
8. **Mesure.** La PR donne, avant et après : le nombre de tests sans base, le nombre de tests sur base, la durée de `pytest plugins/<nom>/tests`.

Critère d'acceptation commun : la règle et le contrat jouent dans le job A6, et `data["connection"]` n'apparaît plus qu'à un seul endroit du plugin, au raccord.

#### Les lots

Taille en lignes Python de `src/`. « Connexion reçue » : les points dont le plugin lit la connexion de la charge.

| Lot | Plugin | Taille | Points auxquels il s'abonne | Connexion reçue | `queries.py` | Attend | Vague |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B01 (fait, [#919](https://github.com/dascritch/machincast/issues/919)) | `spectrum_wave` | 65 | `interface.wave_tint` | aucune | non | A5, A6 | 1 |
| B02 (fait, [#909](https://github.com/dascritch/machincast/issues/909)) | `bank_as_an_emoji` | 362 | `interface.bank_card` | aucune | non | A5, A6 | 1 |
| B03 (fiches, fenêtre et indexation faites, [#914](https://github.com/dascritch/machincast/issues/914) ; le gain attend [#848](https://github.com/dascritch/machincast/issues/848)) | `loudness_normalization` | 1 029 | `player.sound_gain`, `indexer.sound_detailed`, `interface.sound_card`, `interface.bank_card`, `interface.plugin_window` | gain, deux fiches | oui | A4, A5, A6 | 1 |
| B04 (fiche et fenêtre faites, [#921](https://github.com/dascritch/machincast/issues/921) ; le choix attend [#848](https://github.com/dascritch/machincast/issues/848)) | `timely_station_id` | 609 | `player.before_choice`, `interface.event_card`, `interface.plugin_window` | choix, fiche | oui | A4, A5, A6 | 1 |
| B05 (fait, [#918](https://github.com/dascritch/machincast/issues/918)) | `rotation_audit` | 730 | `interface.bank_card`, `interface.plugin_window` | fiche | oui | A5, A6 | 1 |
| B06 (fait, [#913](https://github.com/dascritch/machincast/issues/913)) | `color_the_shows` | 743 | `grid.event_colour`, `interface.event_card`, `interface.list_columns`, `interface.plugin_window` | fiche | oui, et migrations | A5, A6 | 1 |
| B07 (fait, [#915](https://github.com/dascritch/machincast/issues/915)) | `metadata` | 910 | `grid.event_metadata`, `interface.event_card`, `interface.plugin_window` | fiche | oui | A5, A6 | 1 |
| B08 (fait, [#912](https://github.com/dascritch/machincast/issues/912)) | `cartwall` | 769 | `intranet.extensions`, `interface.plugin_window` | aucune, connexion propre | oui, et migrations | A5, A6 | 1 |
| B09 (fait, [#910](https://github.com/dascritch/machincast/issues/910)) | `breaking_feed` | 703 | `interface.cut_menu`, `player.event_start`, `player.event_stop`, `player.service_stop` | menu Couper | oui, et migrations | A5, A6 | 1 |
| B10 (fait, [#920](https://github.com/dascritch/machincast/issues/920)) | `streaming` | 2 473 | `interface.plugin_window`, `player.service_start`, `player.service_stop`, `player.sound_start` | aucune, connexion propre | non, SQL réparti | A5, A6 | 1 |
| B11 (fait, [#916](https://github.com/dascritch/machincast/issues/916)) | `push` | 3 697 | `interface.plugin_notice`, `interface.plugin_window`, `player.event_start`, `player.grid_reread`, `player.service_start`, `player.service_stop`, `player.sound_start` | aucune, connexion propre | oui | A5, A6 | 1 |
| B12 (fait, [#908](https://github.com/dascritch/machincast/issues/908)) | `alternation` | 1 672 | `grid.substitutions`, `interface.event_card`, `interface.events_list`, `interface.grid_check` | fiche, liste, vérification de la grille | oui | A5, A6 | 1 |
| B13 (fait, [#917](https://github.com/dascritch/machincast/issues/917)) | `rerun` | 756 | `grid.substitutions`, `interface.event_card`, `interface.events_list` | fiche, liste | oui | B11, B12 | 2 |
| B14 (fait, [#911](https://github.com/dascritch/machincast/issues/911)) | `calendar` | 1 051 | `interface.plugin_window` | aucune, connexion propre | non | B12, B13 | 2 |

Les plugins virtuels `api`, `feed`, `simulation` et `web_space` n'ont pas de `src/` : le lot A2 couvre leurs tests.

Ordre conseillé dans la vague 1 : B01 et B02 d'abord, comme pilotes de la recette sans base ; B03 ensuite, qui a déjà sa règle ; puis les autres, dans l'ordre que les agents disponibles permettent. B10 et B11 sont les plus gros : un agent peut les découper en deux PR, la règle puis le port.

### Phase C : la fermeture

C1 et C2 sont décidés par [#925](https://github.com/dascritch/machincast/issues/925) : chaque plugin déclare son dépôt, que le cœur construit sur la connexion de la fiche, et l'enregistrement reste dans sa transaction ([son dépôt en base](plugins.md#son-dépôt-en-base)).

| Lot | Objet | Attend |
| --- | --- | --- |
| C1 (tranché, [#925](https://github.com/dascritch/machincast/issues/925) : le dépôt du plugin, construit sur la connexion de la fiche) | ADR : l'unité de travail des fiches. Une section de fiche enregistre dans la transaction de la fiche, d'où la connexion dans `interface.*_card`. L'ADR choisit entre une unité de travail passée à la section, ou un enregistrement par le port du plugin après celui de la fiche. | A3 |
| C2 (fait, [#925](https://github.com/dascritch/machincast/issues/925)) | Retrait de `connection` des charges de l'interface (`interface.*_card`, `interface.events_list`, `interface.grid_check`, `interface.cut_menu`, `interface.menu`), selon l'ADR. | C1, tous les lots B qui lisent ces charges |
| C3 | Retrait de `connection` des charges du lecteur, dépréciée par A4. | A4, B03, B04 |
| C4 | Mise à jour du [guide des plugins](plugins.md) : le port, le fake, le contrat et `tests/regles/` deviennent la façon d'écrire un plugin. L'avertissement de tête disparaît. | C2, C3 |

Critère d'acceptation de la tranche : le compteur A0 des charges est à zéro, celui des appels à `plugins.active()` hors du paquet ne compte plus que le démarrage de chaque binaire, et chaque plugin a des tests qui jouent dans les jobs des PR.

### Fichiers partagés

| Fichier | Lot propriétaire | Lots qui attendent |
| --- | --- | --- |
| `player/rundown.py` | [#848](https://github.com/dascritch/machincast/issues/848), puis A1 | A4 |
| `player/plugin_points.py` | A4 | C3 |
| `plugins/points.py` (descriptions de `CORE`) | A4 | C2, C3 |
| `interface/window.py` | A2 | aucun lot de cette tranche |
| `tests/interface_steps.py` | A2 | aucun |
| `plugins/*/tests/conftest.py` | A5 | tous les lots B |
| `.github/workflows/tests-ci.yml` | A6 | aucun, les lots B ajoutent des dossiers de tests sans toucher au workflow |
| `plugins/loudness_normalization/`, `plugins/timely_station_id/` | A4 pour `gain.py` et `station.py` | B03, B04 |

### Ce qu'on donne à un agent

Pour chaque lot, le message de départ contient :

1. le numéro du ticket et le lien vers cette section ;
2. la ligne du lot dans la table, avec ses fichiers réservés ;
3. pour un lot B, la recette et la ligne du plugin ;
4. les règles communes ci-dessus ;
5. la consigne de s'arrêter et de rendre compte si un fichier hors de sa ligne doit changer.

L'agent rend : la branche, la PR, la liste des tests joués en local avec leur résultat, et la mesure de l'étape 8 de la recette.

## Limites de ce rapport

- Les décomptes viennent de `git grep` sur `upstream/preprod` au 15 décembre 2026. Les motifs sont approximatifs.
- Je n'ai pas relu le corps de chaque plugin, seulement le registre, `points.py`, `plugin_points.py`, les points d'appel du lecteur, quelques fichiers de test et `lancer.sh`.
- Je n'ai pas mesuré le temps ni la fiabilité des tests de plugins en CI.
- L'inventaire des lots (tailles, abonnements, lectures de la connexion) vient de `grep` sur les sources des plugins. Chaque lot le vérifie à l'étape 1 de la recette.

## Références

- [Motif : port, adaptateurs et suite de contrat](motif-port-adaptateur.md)
- [Plan de travail de la refactorisation](plan-de-travail-refactorisation.md)
- [Écrire un plugin](plugins.md)
- [Mémo de découplage, ports et adaptateurs](memo-decouplage-ports-adaptateurs.md)
