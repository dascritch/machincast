# Règles — Tests

À lire avant d'écrire ou de lancer un test.

## Outils

| Partie | Outil |
| --- | --- |
| Binaires Python (lecture, indexation) | pytest + pytest-bdd (scénarios Gherkin) |
| Interface graphique | pytest-qt |
| Wrapper `Machin` | bats |

Les scénarios Gherkin sont écrits en français (`# language: fr`).

## Poste de test

- La suite de tests tourne sur **Ubuntu 26.04 LTS**, la cible, avec sa version de GStreamer, la 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)) : les défauts de GStreamer changent d'une version à l'autre, et un résultat obtenu sur une autre version ne vaut pas pour la cible.
	Le scénario « GStreamer et ses greffons sont au moins dans la version vérifiée », de `installation.feature`, échoue sur un poste plus ancien.
- Un compte rendu de test ou de mesure (ticket, PR, commentaire) donne la version d'Ubuntu et celle de GStreamer du poste.
- Les scénarios marqués `@release` (marqueur pytest `release`) ne tournent pas avec `pytest` ni `bin/Machin dev-test` : lents ou avec un serveur à part, ils se lancent avant chaque version, par `pytest -m release`, et après une mise à jour de GStreamer ou de libsoup ([#278](https://github.com/dascritch/machincast/issues/278), [#208](https://github.com/dascritch/machincast/issues/208), [TROUBLESHOOTING.md](../../../TROUBLESHOOTING.fr.md#scénarios-à-lancer-avant-une-version)).
- Un défaut de GStreamer se mesure hors du code de MachinCast, avec `python -m tests.gstreamer_measures` ([poste de développement](../developpement/poste.md#mesurer-les-blocages-de-gstreamer)), avant d'écrire ou de retirer un contournement.
	Avant chaque version, et après une mise à jour de GStreamer, cette mesure se refait processeur saturé, par `python -m tests.gstreamer_measures --load --pipelines playbin3 -n 200` ([#1212](https://github.com/dascritch/machincast/issues/1212)) : `playbin3` ne se bloque au démarrage que sous charge, et son bilan se recopie dans le ticket.

## Catégories de tests

Les modules de `tests/` sont rangés par famille, et trois dossiers rassemblent ceux que la CI ne joue pas ([`tests/README.md`](../../../tests/README.md), qui liste aussi les échecs connus).

- `integration_ci/` : joué par la CI à chaque push d'une PR (job `decodage` de [`tests-ci.yml`](../../../.github/workflows/tests-ci.yml)), sur l'exécuteur GitHub, sans carte son (décodage et tests d'intégration en mémoire, dont la diffusion sur moteur simulé, [#772](https://github.com/dascritch/machincast/issues/772)).
- `contrat/` : joué par la CI à chaque push d'une PR (job `contrat` de [`tests-ci.yml`](../../../.github/workflows/tests-ci.yml)) : une même suite pour chaque adaptateur d'un port, dont PostgreSQL, lancé par Testcontainers (dépôts de l'ordonnanceur, des sonores et de l'airplay, [#772](https://github.com/dascritch/machincast/issues/772), [#773](https://github.com/dascritch/machincast/issues/773), et recherche de l'interface, [#1005](https://github.com/dascritch/machincast/issues/1005)).
	Le même job joue celle de chaque plugin, `plugins/<nom>/tests/contrat/` ([#913](https://github.com/dascritch/machincast/issues/913)).
- `socle/test_code_rules.py` : les règles d'écriture du code ([`code_rules.feature`](../../../tests/features/code_rules.feature), [#1017](https://github.com/dascritch/machincast/issues/1017)), jouées par la CI à chaque PR, quels que soient les fichiers modifiés (job `regles` de [`tests-ci.yml`](../../../.github/workflows/tests-ci.yml)).
- `socle/test_protected_code.py` : le garde-fou des fichiers ([`protected_code.feature`](../../../tests/features/protected_code.feature), [#1270](https://github.com/dascritch/machincast/issues/1270)), joué dans le même job, à chaque PR.
	Le même job joue `socle/test_architecture.py`, les règles d'architecture ([où sont les écarts](architecture.md#où-sont-les-écarts), [#1160](https://github.com/dascritch/machincast/issues/1160)).
	Ces scénarios ne font que lire le code, avec pytest et pytest-bdd pour seules dépendances : une règle qui demande Qt, GStreamer ou la base va dans `base.feature`, que joue la suite complète.
- `socle/test_documentation.py` : les règles d'écriture de la documentation ([`documentation.feature`](../../../tests/features/documentation.feature), [#1078](https://github.com/dascritch/machincast/issues/1078)), jouées par la CI à chaque PR (job `documentation` de [`metriques.yml`](../../../.github/workflows/metriques.yml)), avec les mêmes seules dépendances.
	Le scénario qui lance `install.sh` et les binaires que cite `INSTALL.md` demande Qt et GStreamer : seule la suite complète le joue.
- `interface/`, `lecture/`, `indexation/`, `intranet/`, `plugins/` et `socle/` : joués par la suite complète, lancée à la demande par déclenchement manuel de la CI, et sur un poste.
- `plugins/<nom>/tests/`, dans le dossier de chaque plugin : tous ceux des plugins qu'une PR modifie, et eux seuls, sont joués par la CI à chaque push (job `plugins` de [`tests-ci.yml`](../../../.github/workflows/tests-ci.yml), [#1278](https://github.com/dascritch/machincast/issues/1278)), sous Ubuntu 26.04 avec PostgreSQL, Qt et GStreamer.
	Le job est sauté quand la PR ne modifie aucun plugin, ou seulement sa documentation (`doc/`, `*.md`).
	Une PR qui modifie seulement le cœur ne les joue pas : la suite complète les a tous.
- `poste/` et `long/` : hors CI, sur un poste de développement.
- `release/` : `pytest -m release`, à la release candidate.

Un module qui réclame une carte son, ou qui dure plus d'une minute, n'entre pas dans `integration_ci/`.

Chaque job de la CI publie un rapport des tests au format JUnit ([#846](https://github.com/dascritch/machincast/issues/846)).
Sur la PR, un check « Rapport · <job> » donne le nombre de tests réussis, échoués et ignorés.
Pour les jobs `regles`, `decodage`, `contrat` et `plugins`, il annote chaque test, par son titre, à son fichier et à sa ligne ; un test en échec y porte son message.
La suite complète, des milliers de tests, n'annote que ses échecs.
Le résumé du run, page Summary de GitHub Actions, liste chaque test, groupé par fichier, avec son résultat et sa durée.
Pytest écrit pour cela le format `xunit1` (`-o junit_family=xunit1`) : son défaut, `xunit2`, perd le fichier et la ligne de chaque test.
Un scénario pytest-bdd y est situé dans son fichier `.feature`, à la ligne de son titre, et non dans `pytest_bdd/scenario.py` où pytest-bdd génère sa fonction : `tests/conftest.py` corrige cet emplacement à la collecte ([`tests/junit_location.py`](../../../tests/junit_location.py)).
Les fichiers XML, un par lancement de pytest ou de bats, se téléchargent dans les artefacts du run, `rapports-<job>`.
Un nouveau lancement de pytest ou de bats en CI écrit son rapport dans `rapports/` (`--junitxml`, `--report-formatter junit`), ce que vérifie [`test_ci_reports.py`](../../../tests/integration_ci/test_ci_reports.py).

## Quels tests lancer

Ce qui tourne dépend du moment ([#408](https://github.com/dascritch/machincast/issues/408)) : la suite complète dure plusieurs minutes, et la plupart de ses scénarios sont hors de la portée d'un ticket.

**Pour chaque ticket**, `bin/Machin dev-test --scenarios <fonctionnalités…>` :

- toujours, `ruff check`, `ruff format --check`, `mypy --strict` et `shellcheck`, sur tout le dépôt, puis les scénarios du style (`code_rules.feature`), de l'architecture (`architecture.feature`), des catalogues de traduction (`language.feature`) et de la documentation (`documentation.feature`, `guide.feature`), qu'un ticket peut casser sans y toucher ;
- les fonctionnalités du ticket, et celles qui utilisent les modules qu'il modifie : chaque nom désigne un fichier de `tests/features` (`streams`, `streams.feature` ou `tests/features/streams.feature`), donc son module `tests/test_*.py`, celui dont `scenarios(…)` le charge, seul ou avec d'autres ([#715](https://github.com/dascritch/machincast/issues/715)) ;
- `wrapper` en plus, pour lancer `bats tests/wrapper`, si le wrapper, `bin/i18n.bash`, l'autocomplétion, `install.sh` ou la configuration change ; sans lui, bats n'est pas lancé et le bilan le dit.

La PR dit quelles fonctionnalités ont tourné, et pourquoi celles-là.
La PR d'un ticket, vers `preprod`, ne lance jamais la suite complète ; celle d'une release candidate, de `preprod` vers `qualif`, la lance toujours ([Branches](developpement.md#branches), [#480](https://github.com/dascritch/machincast/issues/480)).

**Tous les 10 tickets fermés, et à chaque release candidate**, un ticket « Tests, revue de code et performances » : `bin/Machin dev-test` complet sous Ubuntu 26.04, les scénarios `@release` (`pytest -m release`), une revue de la qualité du code (doublons, code mort, respect de ces règles) et une mesure des performances (durée de la suite, lancement, charge de `Machin player`).
Les tickets se comptent depuis le précédent ticket de ce type ; ce ticket se crée à la fermeture du dixième, et avant de commencer la [préparation d'une version](../developpement/release.md).
Les échecs qu'il trouve deviennent des tickets, ou des corrections dans le sien quand elles sont petites.

## Données fictives

Un exemple ou un test ne contient ni numéro, ni adresse, ni compte qui puisse être à quelqu'un :

- un numéro de téléphone se prend dans la plage de mobiles réservée à la fiction en France, **06 39 98 XX XX** (`+3363998XXXX`) ;
- un nom de domaine finit par `.example` ou `.test`.

## Sortie des tests

Un agent de code garde en contexte chaque ligne qu'il lit ([#989](https://github.com/dascritch/machincast/issues/989)) : il ne lit que le bilan et les échecs.

- En direct, `pytest -q --tb=short tests/<famille>/test_<sujet>.py` : un point par test réussi, et quelques lignes par échec.
	Jamais `-v`, qui nomme chaque test réussi.
- La sortie de `bin/Machin dev-test`, avec ou sans `--scenarios`, et celle d'une suite complète vont dans un fichier :

```bash
bin/Machin dev-test --scenarios streams >/tmp/dev-test.txt 2>&1
grep -E '^(FAILED|ERROR|not ok)' /tmp/dev-test.txt   # les tests en échec
tail -12 /tmp/dev-test.txt                           # le bilan, un résultat par outil
```

- Un échec se lit ensuite en relançant son seul module, par `pytest -q --tb=short`.

## Base de test

- Les tests lisent `tests/configuration-test.toml`, ou le fichier désigné par la variable d'environnement `MACHINCAST_CONFIG_TEST` ([#5](https://github.com/dascritch/machincast/issues/5)).
- Les tests n'utilisent **jamais** la base de production, uniquement la base de test.
	Une configuration dont `database.test` vaut `database.production` est refusée au chargement, et `tests/database_fixtures.py` arrête la session s'il rencontre ce cas.
- Un scénario qui a besoin de la base demande la fixture `empty_database` (`tests/conftest.py`) : base migrée, tables vides, identifiants remis à 1. Le schéma est recréé une fois par session, puis seulement purgé ([#280](https://github.com/dascritch/machincast/issues/280)) : yoyo ne repasse que s'il manque une migration, après un scénario qui en a annulé, et les tables se vident par `DELETE`, dans l'ordre de `tests.database_fixtures.PURGE_ORDER`, dix fois plus vite qu'un `TRUNCATE`.
	Une table ajoutée à `machincast.database.TABLES` s'y ajoute aussi : un scénario de `schema.feature` le vérifie.
- Le schéma de la base de test est appliqué par les mêmes migrations yoyo que la production (voir [base-de-donnees.md](base-de-donnees.md)).
- Les tests ne créent jamais de compte PostgreSQL et n'attribuent jamais de rôle ([PR #72](https://github.com/dascritch/machincast/pull/72)).
	Le compte qui les lance doit déjà endosser les quatre rôles de MachinCast (`WITH INHERIT FALSE, SET TRUE`), comme après `install.sh`, sans aucun droit particulier sur le serveur.
	Sinon, `empty_database` ignore les scénarios de base en indiquant la commande `postgres` à lancer ([poste de développement](../developpement/poste.md#préparer-la-base-de-test-à-la-main)).
	Un compte superutilisateur endosse les rôles sans autorisation : les scénarios de base passent, mais celui de `roles.feature` qui vérifie les autorisations du compte échoue, en expliquant pourquoi et en donnant les commandes à lancer.
- Un message d'erreur du système suit la langue du poste : un test en attend le numéro, « [Errno 111] », jamais le texte, « Connection refused » ou « Connexion refusée » ([#680](https://github.com/dascritch/machincast/issues/680)).
- Un ordre attendu ne dépend jamais de la collation de la base de test, qui suit la langue du poste : en `C.UTF-8`, « Élodie » vient après « Les Gaufres » ; en français, avant ([#134](https://github.com/dascritch/machincast/issues/134)).
	Une liste rangée en base ne compare pas, dans un scénario, des noms qui commencent par une lettre accentuée, ou qui ne diffèrent que par les majuscules.
	Pour vérifier, une configuration de test peut désigner une base créée en collation française : `CREATE DATABASE … TEMPLATE template0 LOCALE_PROVIDER icu ICU_LOCALE 'fr-FR' LOCALE 'C.UTF-8'`, puis `MACHINCAST_CONFIG_TEST`.
- Entre deux tests, les tables sont **purgées** (`DELETE`, puis les séquences des identifiants remises à 1).
	Chaque test recrée les entrées dont il a besoin, dans la fonction ou dans la classe de test.
	Aucun test ne dépend des données d'un autre.

## Fichiers sonores

- Les fichiers sonores de test sont versionnés dans `tests/fichiers-sonores/` : une seconde de sinusoïde en mono, la plus petite taille utile (5 secondes au plus), un fichier sain par format de la spec, AAC brut (`sain.aac`) compris (revue de [PR #65](https://github.com/dascritch/machincast/pull/65)).
	Les fichiers `sain.*` n'ont aucun tag ; les fichiers `tags.*` portent `tests.sounds.TEST_TAGS` ([#8](https://github.com/dascritch/machincast/issues/8)).
	`sain.aiff` ne sert qu'aux mesures de `tests.gstreamer_measures` : l'AIFF n'est pas pris en charge, et la suite de tests ne le décode pas ([#284](https://github.com/dascritch/machincast/issues/284)).
- Les étapes partagées par plusieurs fonctionnalités (fichiers, sonores en base, passage de l'indexeur) sont dans `tests/indexing_steps.py`, chargé comme greffon par `tests/conftest.py`.
- Un scénario en copie un dans son répertoire temporaire (`tests.sounds.sample_copy`), puis peut le tronquer ou le corrompre de façon déterministe ; le dépôt n'est jamais modifié.
- Pour les régénérer, avec les encodeurs GStreamer : `python -m tests.sounds`.

## Hasard et temps

- Tout tirage aléatoire passe par un `random.Random` reçu en paramètre, créé par `machincast.randomness.create_randomness(graine)` : même graine, mêmes tirages.
- L'heure courante passe par une `machincast.clock.Clock` reçue en paramètre : `SystemClock` en production, `FixedClock` dans les tests, que le test fait avancer avec `advance()`.
	Les heures ont toujours un fuseau.
- Un scénario de [`tests/features/code_rules.feature`](../../../tests/features/code_rules.feature) refuse, dans `src/`, tout appel direct à `datetime.now()`, `time.time()` ou au module `random` en dehors de ces deux modules.

## Wrapper

- Les tests bats sont dans `tests/wrapper` et se lancent par `bats tests/wrapper` (bats ≥ 1.5).
- Tout tri ou toute comparaison de texte dans un test fixe la locale à `C` (`LC_ALL=C sort`) : les tests donnent le même résultat en français, en anglais ou en `C` ([#79](https://github.com/dascritch/machincast/issues/79)).
- Ils copient le wrapper dans un projet factice dont le venv ne contient que des bouchons des binaires, et placent un bouchon de `journalctl` en tête du `PATH` (`tests/wrapper/aide_test.bash`) : ils ne lancent jamais la diffusion ni ne lisent le journal système.
- Les tests qui demandent les vrais binaires sont ignorés si le venv du dépôt (`.venv`) n'existe pas.
- `tests/wrapper/dev.bats` vérifie `Machin dev` et `Machin dev-test` avec des bouchons des outils, qui notent leurs appels ; `Machin dev` y reçoit ses commandes sur l'entrée standard, avec un `HOME` temporaire ([#77](https://github.com/dascritch/machincast/issues/77)).
- `tests/screenshots.py` ([#128](https://github.com/dascritch/machincast/issues/128)) est l'outil de `Machin dev-screenshots`, pas un test : il remplit la base de test d'une démonstration et capture l'interface hors de l'écran.
	`tests/plugin_screenshots.py` ([#940](https://github.com/dascritch/machincast/issues/940)) le suit, pour les captures des plugins.
	`screenshots.feature` vérifie qu'il produit une image par capture, dans chaque langue, et que `doc/fr/captures`, `doc/en/captures` et le guide de l'antenne de leur langue les ont toutes, et seulement elles.
- `tests/legibility.py` ([#978](https://github.com/dascritch/machincast/issues/978)) est l'outil de `legibility.feature`, pas un test : il ouvre chaque écran sur la même démonstration, avec tous les plugins, et mesure la place de chaque texte ; il dure moins d'une minute par langue.
	Ses périphériques audio sont les siens, aux noms longs, jamais ceux du poste ([#1033](https://github.com/dascritch/machincast/issues/1033)).
- La couverture : `Machin dev-test --coverage`, sous-processus compris ([#438](https://github.com/dascritch/machincast/issues/438), [poste de développement](../developpement/poste.md)).
- Toutes les vérifications d'un coup : `Machin dev-test`, qui lance ruff sans cache (un cache peut masquer un import mal rangé quand un module est créé après coup) ; celles d'un ticket : `Machin dev-test --scenarios …` ([Quels tests lancer](#quels-tests-lancer)) ; les seuls tests échoués de la dernière vérification : `Machin dev-test --failed` ([#1024](https://github.com/dascritch/machincast/issues/1024)).

## Configuration

Les tests utilisent leur propre fichier de configuration, passé par le paramètre de configuration du wrapper ou du binaire, jamais `machincast.toml`.
Un binaire lancé sans `--config` lirait le `machincast.toml` du dépôt, donc la base de production : aucun test ne lance un binaire sans `--config`.
Les scénarios du fichier par défaut appellent `machincast.cli.launch` en remplaçant `machincast.configuration.PROJECT_DIRECTORY` par un répertoire temporaire ([#76](https://github.com/dascritch/machincast/issues/76)).

`tests/configuration-test.toml` nomme comme base de production une base qui n'existe pas, différente de celle du modèle `machincast.exemple.toml` : un scénario de `base.feature` le vérifie.
Un scénario qui lance un binaire avec une configuration valide lui donne une socket PostgreSQL qui n'existe pas : le binaire ne peut joindre aucune base, et surtout pas la base de production que nomme cette configuration.
Les scénarios qui ont besoin de la base appellent les fonctions Python avec une connexion à la base de test.

## Interface graphique

- Un écran s'ouvre avec le son en mémoire ([#1015](https://github.com/dascritch/machincast/issues/1015)) : la fixture `sound_ports` de `tests/conftest.py` donne les doublures ; un module dont les scénarios vérifient le vrai son y remplace l'adaptateur dont il a besoin par celui de GStreamer, comme `test_vu_meter.py`.
	Une règle du son se vérifie sur la doublure, l'horloge fictive, sans attendre (`antenna_monitor.feature`).
- Les écrans s'ouvrent avec pytest-qt (fixture `qtbot`), hors de l'écran du poste : `tests/conftest.py` règle `QT_QPA_PLATFORM=offscreen` avant toute création d'application Qt ([#23](https://github.com/dascritch/machincast/issues/23)).
	Aucune fenêtre ne s'ouvre pendant les tests, même sur un poste avec affichage.
- `QTest` ne sait taper que l'ASCII : une étape qui tape du texte insère les lettres accentuées directement dans le champ (`insert`), comme une méthode de saisie.
- Une attente se fait par `qtbot.waitUntil`, avec un délai : jamais de `sleep`.
	Les étapes « bientôt » d'un scénario attendent ainsi un état publié par la socket.
- Une attente attend un signal, pas la fin d'un délai ([#280](https://github.com/dascritch/machincast/issues/280)) : une demande ignorée sur la socket se voit dans le journal du binaire (`caplog`), un tube nommé se ferme quand la vérification abandonne le décodage.
	Seule l'absence d'un événement (« reste », « toujours », « aucun ») se vérifie après un court délai fixe.
	Un scénario ne dure que le temps de ce qu'il vérifie : une simulation de quelques minutes suffit à montrer qu'aucun fichier n'est touché.
	Un fichier dont un test attend l'existence n'apparaît qu'entier ([#1045](https://github.com/dascritch/machincast/issues/1045)) : le faux programme qui l'écrit le remplit sous un autre nom, puis le renomme (`mv`) ; s'il en écrit deux, celui que le test attend vient en dernier.
- Une fenêtre se libère à la fin de son scénario : pytest-qt la ferme et demande sa suppression (`deleteLater`), que la fixture `interface` fait aussitôt (`QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)`).
	Sans elle, les fenêtres des scénarios qui n'attendent rien s'accumulent, et le premier scénario qui attend les supprime toutes, au détriment de son délai ([#262](https://github.com/dascritch/machincast/issues/262)).
	Un widget de l'interface sans onglet ni fenêtre appartient à la fenêtre, caché, pour ne pas lui survivre.
- Les fenêtres de dialogue des fiches (`machincast.interface.dialogs`) sont remplacées par le fixture `interface` (`tests/interface_steps.py`) : il donne les réponses du scénario et note chaque question posée.
	Les vraies fenêtres sont vérifiées à part (`dialogs.feature`) : un minuteur y clique dès que la fenêtre modale est ouverte, et la ferme si l'étape échoue.
	Les boutons standard de Qt s'y trouvent par leur rôle, puisque les tests ne chargent pas la traduction `qtbase_fr`.
- Un dépôt depuis le navigateur de fichiers se simule en envoyant à la zone de la liste (`viewport()`) les événements `QDragEnterEvent`, `QDragMoveEvent` puis `QDropEvent`, avec Maj enfoncée : l'action proposée est alors le déplacement, que l'écran doit changer en copie.
	Les fichiers déposés sont créés dans le répertoire temporaire du scénario, noté « …/ » dans les scénarios ; un vrai glisser à la souris ne se simule pas hors écran.
- Le test d'un flux depuis l'interface se vérifie sur le serveur de flux local (`tests/stream.py`) : il compte ses connexions ouvertes, et un flux « avare » n'envoie qu'une demi-seconde de son, moins que ce qu'attend le test.
	Le délai du test se raccourcit en remplaçant `stream_trial.DELAY`.
	Ses règles, une seconde de son, délai et verdict, se vérifient sur un flux en mémoire (`stream_trial.feature`).
	Une fonction d'étape ne commence jamais par `test` : pytest la prendrait pour un test.
- Les règles d'une forme d'onde, pas des mesures, budget d'une relève et échec, se vérifient sur un décodage en mémoire (`tests/doubles/waves.py`) ; son dessin et son cache, sur de vrais fichiers.
- Les étapes partagées par plusieurs écrans sont des greffons chargés par `tests/conftest.py`, découpés par domaine ([#444](https://github.com/dascritch/machincast/issues/444)) : `tests/interface_steps.py` (fixture `interface`, fenêtre, fiches, bases de départ), `menu_steps.py` (barre de menus, questions posées), `list_steps.py` (listes), `tab_steps.py` (onglets), `airplay_steps.py` (historique des passages), `player_socket_steps.py` (Machin player imaginaire sur la socket d'état) et `indexer_launch_steps.py` (Machin indexer imité).
	Celles d'un écran sont dans son fichier de test.
	Une étape qui sert à deux fichiers de test se déplace dans le greffon de son domaine, sans copie ; un fichier d'étapes ne dépasse pas 1 500 lignes (un scénario de `code_rules.feature` le vérifie).
- Un test n'attend jamais une durée fixe : `tests/waiting.py` donne `settle` (laisse l'application traiter ses événements en attente, puis attend une condition si on lui en donne une) et `quiet` (attend l'absence d'un événement, en disant lequel).
	`qtbot.wait` et `time.sleep` ne s'appellent que dans une boucle de sondage ou dans `waiting.py` : un scénario de `code_rules.feature` le vérifie ([#444](https://github.com/dascritch/machincast/issues/444)).
	Une fixture que plusieurs fichiers utilisent, comme `origin_palette`, est dans `tests/conftest.py`.
	Une variable qu'un module de l'interface garde pour la session (`global`, comme la pré-écoute désactivée de `display` ou les préférences de `preferences`), que la fenêtre règle à son ouverture, se nomme dans `SESSION_STATE` de `tests/conftest.py`, dont la fixture `session_state` la remet après chaque scénario : sinon un scénario la laisse aux suivants, et leur résultat dépend de l'ordre des fichiers ([#346](https://github.com/dascritch/machincast/issues/346)).
	Un scénario de `base.feature` vérifie qu'aucune ne manque.
	Le presse-papiers se vide de même après chaque scénario, par la fixture `empty_clipboard` ([#1252](https://github.com/dascritch/machincast/issues/1252)).
- Les scénarios qui ont besoin de `setfacl` (`acl`) ou de PipeWire sont ignorés sans eux : installer `acl`, `pipewire-bin`, `pipewire` et `wireplumber` pour les jouer (`install.sh --dev`).
	Ceux des pannes de la carte virtuelle (`virtual_card_failures.feature`) imitent pw-cli et tournent partout.
- La socket d'état d'un scénario est un vrai serveur du binaire lecture (`machincast.player.state.StateSocket`), ouvert dans le répertoire temporaire du scénario, qui y publie les états comme la diffusion.
- Un scénario qui lance le binaire `Machin_interface` lui donne une configuration dont la socket PostgreSQL n'existe pas : il s'arrête avec le code 1, sans fenêtre, puisque le processus hérite de `QT_QPA_PLATFORM=offscreen`.
	La fenêtre d'erreur se vérifie en appelant `main` dans le processus des tests, sa méthode `exec` remplacée : aucune fenêtre modale n'attend un clic.

## Audio

Les tests du binaire lecture n'utilisent pas de sortie sonore réelle : la configuration de test choisit la sortie factice, `dummy` (élément GStreamer `fakesink`), ou le mode simulation, qui n'ouvre aucune sortie ([#21](https://github.com/dascritch/machincast/issues/21)).
`machincast.audio.play_test_sound` vérifie qu'un son traverse une sortie jusqu'au bout.
