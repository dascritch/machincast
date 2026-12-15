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

Plusieurs points transmettent `connection` au plugin : `player.before_choice`, `player.sound_gain`, `player.sound_effects`, et la plupart des points `interface.*`.

- Pour préparer cette charge, `plugin_points.py` lit la base : `event_data` et `sequence_data` ouvrent une transaction, `_sound_data` lit `queries.sound_properties`.
- `rundown.py` garde trois `assert connection is not None` (lignes 421, 432 et 518), et `_before_choice` exige une connexion pour lire `queries.playing_parameters`.
- La relecture de la PR #862 sur [#848](https://github.com/dascritch/machincast/issues/848) relevait d'autres `assert connection is not None` dans `broadcast.py` (`_public_text`, `event_data`). Ils n'apparaissent plus dans `preprod` au 15 décembre ; je n'ai pas cherché quel commit les a retirés.

Le ticket #848 laisse la connexion relayée aux plugins. Le test sans PostgreSQL s'arrête donc là où un plugin est abonné à un point qui transmet la connexion. Les ports retirent la base du cœur, la charge utile des points l'y remet.

### 3. Des plugins arrimés au cœur et à la base

- Les plugins importent beaucoup `machincast.database`, `machincast.configuration`, `machincast.clock` et `machincast.interface` (dont `interface.card`, `interface.event_card`, `interface.lists`). Ces importations couvrent sources et tests.
- Un plugin range son SQL dans un `queries.py` qui prend une `connection` (`alternation`, `breaking_feed`). Aucun port n'y sépare la règle de l'accès.
- Leurs tests partent de `tests.conftest`, de la fixture `empty_database` et de `open_connection`, donc d'une vraie base. Certains ajoutent le `src/` d'un autre plugin au `sys.path` (`rerun` charge `alternation` et `push`).
- Il y a 66 fichiers de test sous `plugins/*/tests`. Le script `tests/integration_ci/lancer.sh` les joue dossier par dossier dans le groupe `plugins`.

Le [plan de travail](plan-de-travail-refactorisation.md) précise qu'aucun service PostgreSQL n'entre dans les jobs des PR. Je n'ai pas vérifié comment le groupe `plugins` obtient sa base en CI.

### 4. Les plugins virtuels

Un plugin virtuel garde sa fonction dans le cœur, qui lit l'état du plugin avant de l'offrir ([plugins.md](plugins.md)).

- Le test `plugins.active().enabled(nom)` se répète à chaque point d'usage : menu, réouverture d'onglet, démarrage.
- Il n'existe aucun port pour ce test, donc aucun fake : le contexte de test simule l'état par un drapeau.
- Le coût d'un plugin virtuel est faible en complexité (+1 pour la #896). Il croît avec leur nombre : feed, api, web, simulation, titrage public.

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

- Les pistes 1 et 2 touchent les fichiers de [#848](https://github.com/dascritch/machincast/issues/848) (`rundown.py`, `broadcast.py`, `plugin_points.py`). Elles suivent ce ticket, ou en forment une étape.
- Les pistes 3 à 5 relèvent de la vague 2, avec le stockage et les adaptateurs système ([discussion 776](https://github.com/dascritch/machincast/discussions/776)).
- Une règle peut s'écrire dès maintenant : tout nouveau plugin virtuel de [#374](https://github.com/dascritch/machincast/issues/374) lit son état par un objet injecté, jamais par `plugins.active()` dans le code d'une fenêtre. La [PR #896](https://github.com/dascritch/machincast/pull/896) est fusionnée avec l'appel direct.

## Limites de ce rapport

- Les décomptes viennent de `git grep` sur `upstream/preprod` au 15 décembre 2026. Les motifs sont approximatifs.
- Je n'ai pas relu le corps de chaque plugin, seulement le registre, `points.py`, `plugin_points.py`, les points d'appel du lecteur, quelques fichiers de test et `lancer.sh`.
- Je n'ai pas mesuré le temps ni la fiabilité des tests de plugins en CI.

## Références

- [Motif : port, adaptateurs et suite de contrat](motif-port-adaptateur.md)
- [Plan de travail de la refactorisation](plan-de-travail-refactorisation.md)
- [Écrire un plugin](plugins.md)
- [Mémo de découplage, ports et adaptateurs](memo-decouplage-ports-adaptateurs.md)
