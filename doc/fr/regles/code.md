# Règles — Code

À lire avant d'écrire du Python ou du bash, ou d'ajouter une dépendance.

## Langue du code

Les noms du code et des tests sont en anglais ([#359](https://github.com/dascritch/machincast/issues/359)) : paquets, modules, classes, fonctions, variables, fichiers `.ui` et leurs `objectName`, noms des fichiers de test et des `.feature`, clés et valeurs des formats échangés entre programmes (socket d'état, `music_metadata`, configuration).
Le vocabulaire suit celui du schéma ([#358](https://github.com/dascritch/machincast/issues/358)) : sonore → `sound`, banque → `bank`, événement → `event`, élément → `item`, fil musical → `background_programming`, secours → `fallback`, pré-écoute → `preview`, antenne → `on_air`, fiche → `card`, frise → `timeline`, blanc → `dead_air`.
Restent en français les commentaires et les docstrings, rédigés comme la documentation source, et le texte des scénarios (`# language: fr`).
Les textes montrés à l'utilisateur sont écrits en anglais et traduits ([messages et traductions](messages.md)).
Un nom qui commence par `test` est réservé aux tests, que pytest ramasse : un outil des tests s'appelle `sample_…`.

## Style de code

- Python pour tout le projet, typé strictement : `mypy --strict` doit passer.
- Linter et formateur : ruff.
- Jamais de `print` : les messages passent par `logging`, avec un journal par module (`logging.getLogger(__name__)`).
	Une erreur imprévue rattrapée se journalise par `log.exception`, qui garde son traceback : les formateurs de `machincast.log` l'écrivent sous la ligne ([#574](https://github.com/dascritch/machincast/issues/574)).
	`machincast.log.configured` envoie les informations sur la sortie standard, les anomalies (`warning`) et les erreurs (`error`) sur la sortie d'erreur ; chaque ligne commence par l'heure de son message, en ISO 8601 à la seconde, avec le décalage horaire du poste ([#253](https://github.com/dascritch/machincast/issues/253)), au lieu du nom de l'exécutable.
	Un scénario de [`code_rules.feature`](../../../tests/features/code_rules.feature) refuse tout `print` dans `src/` (revue de [PR #65](https://github.com/dascritch/machincast/pull/65)).
- Chaînes Python : f-strings (ou t-strings), jamais la notation `str % valeur`, même indirectement : un format de `logging` s'écrit avec `style="{"` ([#73](https://github.com/dascritch/machincast/issues/73)).
	Seule exception : les `%s` des requêtes SQL, qui sont des valeurs liées par psycopg et non du formatage de chaîne.
	Un texte montré, message de log compris, se traduit au lieu d'être une f-string, que le catalogue ne relèverait pas : `log.error(_("database error: {error}").format(error=error))` ([messages et traductions](messages.md)).
- Scripts bash (wrapper, autocomplétion, `install.sh`, tests bats) : `set -euo pipefail` pour un exécutable, et shellcheck doit passer.
	Une variable s'écrit toujours avec accolades, `"${RACINE}"` et jamais `"$RACINE"` ([#73](https://github.com/dascritch/machincast/issues/73)).
- Deux scénarios de [`code_rules.feature`](../../../tests/features/code_rules.feature) refusent la notation `%` dans le Python du dépôt et les variables bash sans accolades.
- Conditions (revue de [PR #100](https://github.com/dascritch/machincast/pull/100)) : dans une condition qui enchaîne `and` ou `or`, chaque opérande est entre parenthèses, par exemple `if (active is not None) and (last.start is not None) and (self._has_started(active, last.start)):`.
	Une longue condition se coupe avant chaque `and` ou `or`, une parenthèse par ligne.
- Code développé ([#340](https://github.com/dascritch/machincast/issues/340)) : le code se lit de haut en bas, une instruction à la fois, sans forme compacte à déplier de tête.
  - Pas d'expression conditionnelle, `a if b else c` : une valeur par défaut puis un `if`, `feature = None` puis `if factory is not None: feature = factory.load()`, ou un `if`/`else` développé.
  	Une valeur lue en base, qui peut être absente, se convertit par `machincast.conversion` : `text_or_none`, `integer_or_none`, `boolean_or_none`, `duration_or_none`, `list_or_none` ([#187](https://github.com/dascritch/machincast/issues/187)), jamais par une fonction `_text` réécrite dans le module.
  - Pas de `elif` : un `match`/`case`, un `return` qui sort de la fonction, ou un `if` dans le `else`.
  - Compréhensions ([#845](https://github.com/dascritch/machincast/issues/845)) : une compréhension simple est permise, avec un seul `for` et au plus un `if`, par exemple `[name for name in plugin_names if name not in enabled]`.
  	Elle ne s'imbrique pas dans une autre, et ne porte ni plusieurs `for`, ni plusieurs `if`.
  	Un `any()` ou un `all()` sur un générateur qui filtre, `any(v for v in w if v)`, reste interdit : une boucle `for` développée, qui décide d'un booléen.
  	Un `any()` sans `if`, `any(v for v in w)`, est permis.
  	Un calcul qu'un `lambda` ou un `assert` faisait d'une traite devient une fonction nommée, qui dit ce qu'elle vérifie (`sound_shown()`, `_apart(frame, others)`), ou une boucle d'`assert`.
  - Pas de `continue` : une sous-fonction, dont un simple `return` dit qu'on passe à l'élément suivant, ou une condition développée autour de la suite de la boucle.
  	Une sous-fonction porte un nom qui dit ce qu'elle fait (`_readable_directory`, `_starts_on`), jamais un nom générique (`handle_x`).
  - Une variable porte un nom qui dit ce qu'elle contient (`kept_lines`, `skipped_days`), jamais un nom de passe (`chosen_2`, `p_list`).
  - Un échec se lit dans le type de retour : `Result[T, E]` (`machincast.shared.result`), soit `Ok[T] | Err[E]`, se lit par `match`, et un cas oublié se signale par `assert_never` ([#845](https://github.com/dascritch/machincast/issues/845)).
  	Pas de chaînage (`map`, `and_then`) avant un premier usage réel.
- Complexité ([#439](https://github.com/dascritch/machincast/issues/439)) : ruff refuse une fonction de plus de 15 chemins (`C901`, `max-complexity` de `pyproject.toml`).
	Les fonctions imbriquées comptent dans celle qui les contient : une fonction qui en déclare plusieurs se découpe en fonctions de module ou en méthodes, chacune avec un nom qui dit ce qu'elle fait et ses données en paramètres.
	Ne pas relever le seuil pour faire passer une fonction : la découper.
- Signatures ([#441](https://github.com/dascritch/machincast/issues/441)) : un appel se lit sans ouvrir la définition.
	Un paramètre booléen est nommé obligatoire (`*,` avant lui) : `finish_play(play, instant, cut=True)`, jamais `…, True`.
	Ruff le refuse dans `src/` (`FBT001`, `FBT002`).
	Seule exception, le paramètre d'un signal de Qt, que Qt passe par sa position (un slot connecté) : `# noqa: FBT001  # signal de Qt…`.
	Un `threading.Thread` passe ses arguments par `kwargs`, un signal ne se connecte jamais à une fonction à booléen nommé.
	Une fonction qui reçoit plus d'une poignée de paramètres de lecture reçoit un objet : `PlayStart` pour `begin_play`, `TrackOptions` pour `Engine.play` et `Track`.
- Docstrings et petits nettoyages ([#443](https://github.com/dascritch/machincast/issues/443)) : une fonction ou une méthode publique (sans `_` initial) de plus de 15 lignes a une docstring en français qui dit ce qu'elle fait, hors du code généré de `interface/ui/` ; un scénario de `code_rules.feature` le vérifie.
	Ruff refuse une affectation à soi-même (`PLW0127`) et un `subprocess.run` sans `check` explicite (`PLW1510`, `check=False` quand le code de retour est lu à la main).
	Les règles `G` de ruff restent inactives : elles réclament des logs en `%s`, que le projet n'écrit pas.
	Le code mort, sans appelant, est retiré, pas gardé « au cas où ».
- Ces règles valent pour tout le code Python de `src/` et de `tests/`, hors écrans compilés par `pyside6-uic`.
	Deux scénarios de [`code_rules.feature`](../../../tests/features/code_rules.feature) les vérifient, avec des exemples de code accepté et refusé (`tests/style.py`, [#103](https://github.com/dascritch/machincast/issues/103), [#340](https://github.com/dascritch/machincast/issues/340)) ; la règle SIM108 de ruff, qui réclame une expression conditionnelle à la place d'un `if`, est désactivée ; les règles SIM110 et C4 de ruff sont actives.
- **Indentation par tabulations**, pour des raisons d'accessibilité.
	Ne jamais convertir en espaces.
	Dans la configuration ruff : `indent-style = "tab"` pour le formateur, règle `W191` désactivée.
- **Pas de longueur de ligne maximale** ([#384](https://github.com/dascritch/machincast/issues/384)) : la règle `E501` de ruff est désactivée, une contrainte d'éditeurs qui n'a plus cours.
	`ruff format` coupe encore le code à 120 caractères (`line-length`) ; une docstring, un commentaire ou une chaîne plus longs ne sont plus refusés.
- Ressources ([#187](https://github.com/dascritch/machincast/issues/187)) : une socket, un fichier ou un processus s'ouvre dans un `with`, ou se ferme dans un `try` dont l'échec la referme avant de remonter l'erreur ; un pipeline GStreamer finit à `Gst.State.NULL`, et un gestionnaire de signal qui retient son objet est déconnecté ([#149](https://github.com/dascritch/machincast/issues/149)).
	Un tampon rempli par une socket a une taille maximale.
	Une boucle qui s'arrête sur une erreur referme d'abord ce qu'elle a ouvert, comme la socket d'état de `Machin player`.
- Commandes système (`subprocess.run`) : toujours avec un `timeout`, et une réponse inattendue (sortie vide, valeur illisible) rattrapée comme une absence, jamais par un plantage de l'écran qui l'a demandée.
	Un processus lancé sans l'attendre (`Popen`) est relevé ensuite, pour ne pas laisser de zombie.
- HTML ([#736](https://github.com/dascritch/machincast/issues/736)) : le code Python n'écrit pas de HTML ; il prépare les valeurs, et un gabarit Jinja2 écrit la page, échappée automatiquement.
	Les documents autonomes (page publique de la diffusion, simulation, audit de l'indexation, export de l'onglet Airplay) viennent de `src/machincast/templates/`, étendent `document.html.jinja` et prennent leurs tableaux à la macro de `tables.html.jinja` ; les pages de l'intranet, la grille horaire et les feuilles de style et scripts des plugins (`assets.html.jinja`) compris, viennent de `src/machincast/webserver/templates/` ; un plugin rend les siens, ceux du répertoire `templates/` de son paquet, par `machincast.templating.Templates("<son paquet>", gettext=t)`, comme le planning par jour de « calendar » et la section de « cartwall » ; un modèle de document que l'utilisateur adapte, comme ceux de « push », est un fichier du plugin, pas une chaîne du code.
	Tous ces environnements sont réglés par `machincast.templating.environment` : échappement automatique, variable absente refusée, textes par `_()` et `ngettext()`, que le catalogue relève dans les gabarits.
	Seul le texte enrichi des écrans de Qt reste du HTML dans le code.
	Une page de l'intranet prend ses boutons, ses champs et ses tableaux aux classes de Pure, et ses couleurs aux variables d'`intranet.css`, jamais en dur ([#727](https://github.com/dascritch/machincast/issues/727), [le style d'une page](../developpement/plugins.md#le-style-dune-page)).
	`pure-min.css` ne se modifie pas : une nouvelle version remplace le fichier et sa licence, tels que publiés, et leurs empreintes dans [`test_intranet_style.py`](../../../tests/intranet/test_intranet_style.py).
	Un scénario de [`document_templates.feature`](../../../tests/features/document_templates.feature) vérifie les modules des documents.
- Vocabulaire : « sonore », « banque », « événement ».
	« Playlist » désigne uniquement la liste exportée en .pls, .csv ou .html, jamais un objet en base ou à l'écran.
- Le nom du projet s'écrit toujours « MachinCast ».

## Dépendances et exécutables

- Une nouvelle dépendance Python se déclare dans `pyproject.toml`, jamais en paquet apt `python3-*` : le venv n'utilise pas les paquets Python du système ([#51](https://github.com/dascritch/machincast/issues/51)).
	Sa version exacte s'ajoute à `constraints.txt`, que `install.sh` passe à pip pour des installations reproductibles ([#438](https://github.com/dascritch/machincast/issues/438)).
- Un `# noqa` doit supprimer quelque chose : la règle `RUF100` de ruff refuse celui qui vise une règle non appliquée.
	Une explication se garde dans un commentaire à côté, jamais dans le `# noqa` ([#438](https://github.com/dascritch/machincast/issues/438)).
- Le code de `src/machincast/shared/protocol/` est généré à partir de `player.proto` et de `cast.proto` par `python -m harness.player_contract`, et ne se modifie jamais à la main ([contrat des échanges avec Machin player](../developpement/contrat-player.md), [#1088](https://github.com/dascritch/machincast/issues/1088)).
- Tout exécutable s'appelle `Machin_<nom>` et est déclaré dans `pyproject.toml` (aucune compilation).
- Les binaires sans interface se lancent par convention via le wrapper `Machin` (voir [wrapper.md](wrapper.md)).
