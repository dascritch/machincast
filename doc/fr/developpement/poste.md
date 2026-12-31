# Poste de développement

[Guide du développement](README.md) › Poste de développement

**Le poste de développement et de test est en Ubuntu 26.04 LTS**, la cible de MachinCast, avec sa version de GStreamer, la 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)). Les défauts de GStreamer dépendent de sa version : un résultat de test, ou une mesure, obtenu sur une autre version ne vaut pas pour la cible. Un scénario de `installation.feature` échoue sur un poste dont GStreamer est plus ancien. Un compte rendu de test, un ticket ou une PR donne la version d'Ubuntu et celle de GStreamer du poste (`gst-inspect-1.0 --version`).

Un poste installé par `install.sh` suffit pour lancer les tests : le compte n'a besoin d'aucun droit PostgreSQL particulier, puisqu'il est propriétaire de la base de test et endosse déjà les quatre rôles. Les tests ne créent jamais de compte PostgreSQL et n'attribuent jamais de rôle.

En plus, installer les outils de développement et les dépendances de test ([#77](https://github.com/dascritch/machincast/issues/77)) :

```bash
./install.sh --dev
```

`--dev` fait tout ce que fait l'installation, puis ajoute les paquets apt `bats`, `shellcheck`, `desktop-file-utils` (pour `desktop-file-validate`, qui vérifie le raccourci de l'interface), `pipewire` et `wireplumber` (pour les scénarios du verrou des sorties, sur un PipeWire à part, [#345](https://github.com/dascritch/machincast/issues/345) ; déjà présents sur une Ubuntu de bureau), et installe dans le venv les dépendances de test (`pip install --constraint constraints.txt --editable ".[dev]"` : pytest, pytest-bdd, pytest-qt, ruff, mypy, coverage ; `constraints.txt` fixe leurs versions, [#438](https://github.com/dascritch/machincast/issues/438)). Il est relançable, et `./install.sh --dev --simulation` montre ce qu'il fera. À la main, c'est l'équivalent de :

```bash
sudo apt install bats shellcheck desktop-file-utils pipewire wireplumber
.venv/bin/pip install --constraint constraints.txt --editable ".[dev]"
```

`nginx` n'est pas nécessaire sur un poste de développement : sans lui, les scénarios qui le lancent pour de vrai sont ignorés, et la suite complète de la CI les joue ([#1183](https://github.com/dascritch/machincast/issues/1183)).

Deux commandes du wrapper servent ensuite :

- **`Machin dev`** ouvre un nouveau shell dans le répertoire de MachinCast, environnement virtuel activé, avec l'invite `(MachinCast dev)`. Le `.bashrc` du compte est lu. `exit` en sort et ramène au shell de départ. Un programme ne peut pas activer le venv du shell qui l'a lancé : c'est pourquoi un nouveau shell s'ouvre.
- **`Machin dev-test`** lance toutes les vérifications, depuis le répertoire de MachinCast, avec les outils du venv, sans qu'il soit activé : `ruff check`, `ruff format --check` (tous deux sans cache), `mypy --strict`, `shellcheck`, `pytest` puis `bats`. Chacun est lancé, même après l'échec d'un précédent. À la fin, un bilan donne le résultat de chaque outil (`réussi`, `échec (code N)` ou `absent`). Le code de sortie est 0 si tous ont réussi, 1 sinon.
- **`Machin dev-test --scenarios NOM…`** fait les mêmes vérifications pour un ticket, mais `pytest` n'y lance que les scénarios des fonctionnalités nommées, avec ceux du style, des catalogues de traduction et de la documentation, toujours lancés. Un nom désigne un fichier de `tests/features` : `streams`, `streams.feature` ou `tests/features/streams.feature`. `bats` ne tourne que si l'un des noms est `wrapper` ; sinon, le bilan le dit `non lancé`. Une fonctionnalité inconnue arrête tout avant le premier outil, avec le code 2. La touche Tab propose les noms.
- **`Machin dev-test --coverage`**, seul ou suivi de `--scenarios NOM…` ([#438](https://github.com/dascritch/machincast/issues/438)), lance `pytest` sous `coverage`, **sous-processus compris** : les binaires que les scénarios lancent (`Machin_player`, `Machin_indexer`…) sont mesurés aussi (`patch = ["subprocess"]` et `parallel = true`, dans `[tool.coverage.run]` de `pyproject.toml`). Les mesures d'une exécution précédente sont d'abord effacées ; chaque processus écrit son fichier dans `.coverage/`, non versionné, que `coverage combine` réunit. Le bilan ajoute `coverage combine` et `coverage report` : le pourcentage de chaque module de `src/machincast`, avec les lignes jamais exécutées. La couverture n'est qu'une mesure : aucun seuil ne fait échouer `dev-test`. Les scénarios qui ne tournent pas (base injoignable, sortie audio absente) laissent leurs lignes hors de la mesure. Quels tests lancer, et quand lancer la suite complète : [règles des tests](../regles/tests.md#quels-tests-lancer).
- **`Machin dev-test --failed`** ([#1024](https://github.com/dascritch/machincast/issues/1024)) ne relance que les tests échoués de la dernière vérification, sans ruff, mypy ni shellcheck. Après le bilan, chaque `dev-test` en donne la liste, prête à copier : ceux de MachinCast, des plugins et de `bats`. Elle est gardée dans `tests-echoues.txt`, à la racine du dépôt, non versionné, et se remplit au fil de la suite : interrompue, elle garde ce qui a déjà échoué. `--failed` y laisse les tests qui échouent encore.

Sans `--dev`, ces deux commandes restent disponibles : il manque alors un outil ou le venv, et le message nomme ce qui manque et propose `./install.sh --dev` (code 1 pour `dev-test` quand un outil manque, 127 sans venv).

## Poste de développement dans un conteneur Ubuntu 26.04

([#1197](https://github.com/dascritch/machincast/issues/1197)) Le dépôt fournit `docker-compose.yml`, `docker/Dockerfile` et `docker/entrypoint.sh` pour jouer les vérifications sur la cible Ubuntu 26.04 LTS depuis un poste non Linux, avec Docker Compose, par exemple OrbStack ou Docker Desktop.

```bash
docker compose build
docker compose run --rm dev bin/Machin dev-test --scenarios interruption plugin_intranet
docker compose run --rm dev .venv/bin/pytest -q plugins/cartwall/tests
```

- L’image `machincast-dev:26.04` installe les paquets apt de `install.sh --dev` et de la suite complète : GStreamer 1.28, PyGObject, PySide6, PostgreSQL, `bats`, `shellcheck`, PipeWire et WirePlumber.
- Le dépôt est monté dans `/work`.
	Le venv Linux `/work/.venv` et le cache pip sont deux volumes Docker nommés (`machincast-venv` et `machincast-pip-cache`) : le premier lancement installe les dépendances Python avec `constraints.txt`, les suivants les réutilisent.
	Le venv est réinstallé quand `pyproject.toml` ou `constraints.txt` change.
- L’entrée du conteneur démarre PostgreSQL 18, crée la base `machincast_test`, les rôles `machincast_player`, `machincast_cast`, `machincast_indexer`, `machincast_interface` et `machincast_webserver`, et leurs `GRANT … WITH INHERIT FALSE, SET TRUE` au compte du conteneur.
	La base reste dans le conteneur : chaque `docker compose run --rm` repart d’un cluster propre.
- Le conteneur tourne en `root`, sans `systemd` ; PostgreSQL est démarré par `pg_ctlcluster`.
	Ce conteneur sert les tests et le développement, pas à installer le service de diffusion.
- Pour garder le conteneur allumé et enchaîner plusieurs commandes :

```bash
docker compose up -d
docker compose exec dev bin/Machin dev-test --scenarios interruption plugin_intranet
docker compose exec dev bash
```

`docker compose down -v` retire aussi les volumes du venv et du cache pip.

Les tests se lancent aussi un par un, depuis `Machin dev` ou après avoir activé le venv :

```bash
. .venv/bin/activate
pytest
bats tests/wrapper
```

Les tests lisent `tests/configuration-test.toml`, qui désigne la base de test `machincast_test`, celle du modèle de configuration. Ils ne touchent jamais à la base de production. Si `database.test` porte un autre nom dans `machincast.toml`, copier `tests/configuration-test.toml` dans le répertoire de MachinCast, y changer `database.test`, et désigner cette copie par la variable `MACHINCAST_CONFIG_TEST` :

```bash
cp tests/configuration-test.toml configuration-test-locale.toml   # puis y changer database.test
MACHINCAST_CONFIG_TEST=configuration-test-locale.toml pytest
```

Si PostgreSQL est injoignable, ou si le compte n'endosse pas les quatre rôles, les scénarios de base de données sont ignorés avec la commande à lancer.

Pour essayer une branche à la main, `bin/Machin demo` lance la diffusion, le serveur intranet et l'interface dans un seul terminal ([Machin demo](../administration/commandes.md#essayer-sans-le-service--machin-demo)).

Les règles du projet sont dans [doc/fr/regles](../regles/developpement.md), et les commandes du quotidien dans [AGENTS.md](../../../AGENTS.md). Pour travailler avec un agent de code : [Agent de code](agent.md).

## Préparer la base de test à la main

`install.sh` la prépare déjà. Sans lui, faire d'abord les étapes 1 et 2 de [Installer à la main](../../../INSTALL.fr.md#installer-à-la-main), les paquets et l'environnement virtuel, puis ([#988](https://github.com/dascritch/machincast/issues/988)) :

```bash
.venv/bin/pip install --constraint constraints.txt --editable ".[dev]"
sudo -u postgres createuser "$(id -un)"
sudo -u postgres createdb --owner="$(id -un)" machincast_test
sudo -u postgres psql -c "CREATE ROLE machincast_player NOLOGIN" -c "CREATE ROLE machincast_cast NOLOGIN" \
	-c "CREATE ROLE machincast_indexer NOLOGIN" \
	-c "CREATE ROLE machincast_interface NOLOGIN" -c "CREATE ROLE machincast_webserver NOLOGIN"
sudo -u postgres psql -c "GRANT machincast_player, machincast_cast, machincast_indexer, machincast_interface, machincast_webserver TO \"$(id -un)\" WITH INHERIT FALSE, SET TRUE"
```

Il faut PostgreSQL 16 ou plus récent, avec l'authentification `peer`. Le compte ne reçoit ni `CREATEDB` ni `CREATEROLE` : propriétaire de la base, il endosse les quatre rôles sans en hériter les droits. Une erreur `role … already exists` signifie qu'ils existent déjà.

Les tests appliquent eux-mêmes le schéma. Pour l'appliquer à la main :

```bash
.venv/bin/yoyo apply --batch --database "postgresql+psycopg:///machincast_test?host=/var/run/postgresql" src/machincast/migrations/
```

## Captures d'écran du guide de l'antenne

Le [guide de l'antenne](../utilisateur/README.md) montre les écrans de l'interface ([#128](https://github.com/dascritch/machincast/issues/128)). Ses captures, dans `doc/fr/captures` pour le guide en français et `doc/en/captures` pour le guide en anglais ([#766](https://github.com/dascritch/machincast/issues/766)), se refont d'une commande, à la préparation d'une release seulement, sauf si le responsable du projet le demande expressément ([#208](https://github.com/dascritch/machincast/issues/208), [Publier une version](release.md)) :

```bash
Machin dev-screenshots                   # dans doc/fr/captures, doc/en/captures et plugins/*/illustrations
Machin dev-screenshots /tmp/essai        # dans /tmp/essai/fr, /tmp/essai/en et /tmp/essai/plugins, pour comparer
```

- **Base de démonstration** : la commande vide la **base de test** de la configuration des tests, la remplit d'une radio de démonstration, « Radio Exemple », puis ouvre l'interface hors de l'écran, sans fenêtre visible, le mercredi 21 octobre 2026 à 09:41:30. Elle n'ouvre jamais la base de production, et ses fichiers sonores sont des copies d'un fichier de test, dans le répertoire temporaire `machincast-demonstration`.
- **Deux langues** : la commande fait les captures en français, puis en anglais, chaque langue dans son propre processus, puisque la langue de MachinCast se fixe à son chargement : elle relance `tests/screenshots.py` avec `MACHINCAST_SCREENSHOTS_LANGUAGE`, que `tests/__init__.py` donne à `LANGUAGE` à la place du français des scénarios. La démonstration a sa version anglaise, « Example Radio » : chaque texte de la démonstration passe par `local()`, qui prend sa traduction dans `ENGLISH`. Ses incidents sont notés en anglais, comme les note Machin player, et l'interface les traduit à l'affichage.
- **Reproductible** : mêmes données, même heure, même style, même taille de fenêtre (1280 × 800) : seule une modification des écrans change les images.
- **Style de KDE** : les captures du guide sont celles d'un bureau KDE, au thème clair. `MACHINCAST_SCREENSHOTS_STYLE=desktop`, dans une session KDE, les dessine par le style du bureau, et non par Fusion ([#728](https://github.com/dascritch/machincast/issues/728)) ; hors de l'écran, Qt demande aussi `QT_QPA_PLATFORMTHEME=kde`. La même variable vaut pour le tour des écrans : `MACHINCAST_SCREENSHOTS_STYLE=desktop QT_QPA_PLATFORMTHEME=kde .venv/bin/python -m tests.legibility /tmp/coupes.txt`.
- **Liste** : les captures sont nommées dans `SCREENSHOTS`, dans `tests/screenshots.py`. Une capture ajoutée doit être citée par le guide de l'antenne dans chaque langue, et une image de `doc/fr/captures` ou de `doc/en/captures` doit être une capture de la commande ; un texte ajouté à la démonstration a sa traduction dans `ENGLISH` : les scénarios de `screenshots.feature` le vérifient.
- **Sonores** : les sonores de la démonstration sont en stéréo, copies de `tests/fichiers-sonores/sain.flac` passées à deux canaux ; « Respiration », celui de la pré-écoute, est `tests/fichiers-captures/DeepNoteTHX-soundtweet.mp3`, un son stéréo de 21 secondes, libre de droits, dont les graves, les médiums et les aigus colorent sa forme d'onde, le plugin `spectrum_wave` étant activé pour les captures ([#872](https://github.com/dascritch/machincast/issues/872)).
- **Polices** : la police des horloges, DSEG7 Classic, est livrée avec MachinCast (`src/machincast/fonts`, licence SIL OFL 1.1, [#732](https://github.com/dascritch/machincast/issues/732)) ; les symboles (↺, ⇤, ⇥) et les emoji (🟩, ❌, ➕) demandent les polices Noto d'un bureau Ubuntu, `fonts-noto-core` et `fonts-noto-color-emoji` ; sans elles, ils s'affichent en carrés vides sur les captures.
- **Attente** : chaque écran a une minute pour se remplir, formes d'onde comprises ; au-delà, la commande s'arrête en erreur, plutôt que de livrer une capture incomplète.
- **Relire** les images avant de les livrer : une capture est un écran tel que l'utilisateur le verra, défauts compris.

### Captures des plugins

La même commande refait ensuite, dans chaque langue, les captures des plugins, que l'onglet « Plugins » montre à côté de leur icône ([#940](https://github.com/dascritch/machincast/issues/940), [Écrire un plugin](plugins.md)). `tests/plugin_screenshots.py` ouvre la même démonstration avec tous les plugins livrés activés, y ajoute quelques réglages d'exemple, puis cadre ce que chaque plugin ajoute à l'interface. Elles se refont seules, sans celles du guide, langue par langue :

```bash
MACHINCAST_SCREENSHOTS_LANGUAGE=fr .venv/bin/python -m tests.plugin_screenshots plugins
MACHINCAST_SCREENSHOTS_LANGUAGE=en .venv/bin/python -m tests.plugin_screenshots plugins
```

- **Liste** : `CAPTURES` nomme les captures de chaque plugin, et `Studio` a une méthode par plugin, de son nom. Un plugin livré qui s'accroche à `Machin_interface` doit en avoir une : un scénario de `screenshots.feature` le vérifie.
- **Style** : celles des plugins livrés sont dans le style de KDE, comme celles du guide. Un cadre se calcule d'après les éléments qu'il montre, jamais en pixels comptés sur un écran : leur taille change avec le style et la langue.
- **Taille** : une capture fait 200 pixels de haut, deux fois sa hauteur à l'écran ; la première de chaque plugin fait 1 080 pixels de large au plus, pour tenir à côté de l'icône.

## Mesurer les blocages de GStreamer

Certains défauts de GStreamer, sur l'AIFF surtout, ont demandé des contournements : décodage repris au démarrage ([#280](https://github.com/dascritch/machincast/issues/280)), voie bloquée remplacée ([#281](https://github.com/dascritch/machincast/issues/281)), lecteur `playbin3` ([#284](https://github.com/dascritch/machincast/issues/284)). Leur fréquence se mesure hors du code de MachinCast, à refaire à chaque mise à jour de GStreamer, avant d'écrire ou de retirer un contournement :

```bash
.venv/bin/python -m tests.gstreamer_measures                  # 1 000 essais par pipeline et par format
.venv/bin/python -m tests.gstreamer_measures -n 200 -j 4      # quatre mesures à la fois
.venv/bin/python -m tests.gstreamer_measures --load --pipelines playbin3 -n 200   # processeur saturé
.venv/bin/python -m tests.gstreamer_measures --synchronous --pipelines playbin playbin3 --formats aiff   # en temps réel
```

Chaque essai décode un fichier de `tests/fichiers-sonores`, par le pipeline de la vérification (`decodebin`), ses variantes (`queue ! decodebin`, `decodebin3`) ou un lecteur (`playbin`, `playbin3`). Le bilan donne le poste, la version de GStreamer et la charge ajoutée, puis un tableau Markdown des essais sains, bloqués au démarrage, bloqués en cours, en erreur, ou qui ne rendent plus la main ; puis, pour chaque pipeline, s'il rend la main sur un fichier dont la lecture se bloque (tube nommé). Le tableau se recopie tel quel dans un ticket.

`--load` sature le processeur : pendant la mesure, un calcul sans fin de plus par cœur, ou le nombre donné, `--load 8`. C'est la mesure à refaire avant chaque version et après une mise à jour de GStreamer ([#1212](https://github.com/dascritch/machincast/issues/1212)), `playbin3` ne se bloquant que sous charge. Les essais et les calculs ont la même priorité, alors que le service de diffusion passe avant les autres programmes du poste (`Nice=-10`) : la mesure est plus sévère que l'antenne.

Mesures d'Ubuntu 26.04 LTS, GStreamer 1.28.2 ([#284](https://github.com/dascritch/machincast/issues/284)), en AIFF, les autres formats ne se bloquant pas au démarrage :

| Pipeline | Bloqués au démarrage | Remarque | Décision |
| --- | --- | --- | --- |
| `decodebin` | 44 sur 1 000 | rend la main sur un tube | gardé pour la vérification, avec ses six tentatives |
| `queue ! decodebin` | 0 sur 1 000 | bloqués en cours : 9 WAV, 1 M4A et 1 AIFF sur 1 000 | écarté |
| `decodebin3` | 0 sur 1 000 | ne rend pas la main sur un tube | écarté |
| `playbin` | 62 sur 1 000 ; 36 sur 300 en temps réel | | remplacé |
| `playbin3` | 0 sur 1 000 ; 0 sur 300 en temps réel | bloqué parfois, tous formats confondus, processeur saturé | lecteur de l'antenne et de la pré-écoute, relancé s'il se bloque |

Au vu de ces mesures, **l'AIFF n'est plus pris en charge** ([#284](https://github.com/dascritch/machincast/issues/284)) : l'indexation l'ignore, la documentation ne le cite plus parmi les formats, et la suite de tests ne le décode plus. `tests/fichiers-sonores/sain.aiff` ne sert qu'à ces mesures. Les contournements restent, pour les AIFF déjà en base. Si une version de GStreamer ne bloque plus l'AIFF, ces mesures le montreront : son retour passera par un ticket.

### État des signalements

Au 27 octobre 2026, le défaut est référencé dans le suivi de MachinCast : [#236](https://github.com/dascritch/machincast/issues/236) (exemples AIFF des tests mis de côté sous GStreamer 1.24), [#280](https://github.com/dascritch/machincast/issues/280) (décodage repris), [#281](https://github.com/dascritch/machincast/issues/281) (voie bloquée remplacée) et [#284](https://github.com/dascritch/machincast/issues/284) (mesures sur 1.28 et passage à `playbin3`).

**Aucun signalement de ce défaut précis**, un démarrage d'AIFF bloqué dans `decodebin` ou `playbin`, n'a été trouvé chez GStreamer, chez une distribution ou dans une application. Les recherches portaient sur le suivi de GStreamer, Launchpad (Ubuntu), le Bugzilla de Red Hat (Fedora) et les dépôts d'applications GStreamer. Les signalements voisins :

- **Même famille de défaut, autres éléments** : le lecteur de musique [Ferrous](https://github.com/Tiaxi/ferrous) (KDE, Rust et Qt 6) constate des démarrages bloqués au hasard, sous charge, dans `parsebin`, donc par `uridecodebin3` et `playbin3`, sur des MP3 : 49 sur 3 600 essais avec GStreamer 1.24.2, 10 sur 600 avec 1.28.8 ([ticket 223 de Ferrous](https://github.com/Tiaxi/ferrous/issues/223)). Il les contourne en relançant le morceau ([PR 228 de Ferrous](https://github.com/Tiaxi/ferrous/pull/228)). La correction de GStreamer est sur la branche principale ([commit 51cb58de](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/commit/51cb58deb133e1b7ffca69189377684d81666068), [MR !12700](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/12700)), et sur la branche 1.28 après la 1.28.8 ([commit 228f1734](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/commit/228f1734cd1f89039ef46706750e3e1af0629983), [MR !12716](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/12716)) : Ubuntu 26.04, en 1.28.2, ne l'a pas. Une autre course de `parsebin` et `decodebin3`, corrigée pour GStreamer 1.26 ([MR !7609](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/7609)), touchait aussi Ubuntu 24.04 ([PR 222 de Ferrous](https://github.com/Tiaxi/ferrous/pull/222)). Processeur saturé, `playbin3` se bloque aussi à l'antenne et dans la pré-écoute, sur des FLAC : 43 fois sur 800 avec GStreamer 1.24.2, 14 sur 360 avec 1.28.2 ([#1202](https://github.com/dascritch/machincast/issues/1202), [#504](https://github.com/dascritch/machincast/issues/504)). `decodebin3` n'y crée jamais de décodeur ; rien ne prouve encore que ce soit le même défaut.
- **`aiffparse`, plus anciens** : `aiffparse` est dans les greffons « bad », ceux que GStreamer juge encore peu éprouvés. Plusieurs de ses défauts ont été corrigés en 2013, pour gst-plugins-bad 1.1.4 ([notes de version](https://gstreamer.freedesktop.org/releases/gst-plugins-bad/1.1.4.html) : GNOME [705674](https://bugzilla.gnome.org/show_bug.cgi?id=705674) « aiffparse broken », [705675](https://bugzilla.gnome.org/show_bug.cgi?id=705675), [705993](https://bugzilla.gnome.org/show_bug.cgi?id=705993)). Le convertisseur SoundConverter a signalé la même année « AIFF and FLAC break GStreamer pipeline » ([Launchpad, bogue 1121132](https://bugs.launchpad.net/soundconverter/+bug/1121132)). Ces défauts sont différents : ils ne bloquaient pas un démarrage sur vingt-cinq.
- **Notes de version de GStreamer 1.28.3 à 1.28.8** : aucune ne corrige `aiffparse`, ni un blocage au démarrage de `decodebin` ou `playbin`.

Le défaut reste à signaler chez GStreamer, avec `tests/gstreamer_measures.py` pour le reproduire. Un signalement ouvert depuis, chez GStreamer ou ailleurs, s'ajoute à cette liste.

## Mesurer le rythme du VU-mètre de l'antenne

Après l'écoute de l'antenne sur la pré-écoute, le VU-mètre de l'onglet Antenne se rafraîchissait moins souvent ([#627](https://github.com/dascritch/machincast/issues/627)). Sur le poste, avec sa configuration, la mesure ouvre le moniteur de l'antenne, puis écoute l'antenne sur la pré-écoute, comme la fenêtre de pré-écoute, l'arrête et recommence. Pour chaque phase, elle donne les relevés du moniteur par seconde (20 attendus), le retard d'un minuteur de 50 ms de Qt, les fils du processus, les nœuds PipeWire de MachinCast et l'état du moniteur ; rien ne joue à l'antenne. Le témoin passe les mêmes phases sans écouter l'antenne : un rythme qui baisse quand même vient du moniteur seul. Sous PipeWire, `--facon` ne fait qu'une part de l'écoute : les liens de `pw-link` seuls (`lien`), la seconde capture du port de monitoring seule (`mesure`), ou, sans lien, le pipeline qui joue ce port sur la pré-écoute (`relais`) ; la colonne des décrochages lit celle ERR de `pw-top`, et le moniteur ne rouvre pas un port ralenti :

```bash
.venv/bin/python -m tests.vu_measures                        # machincast.toml, 3 écoutes, phases de 5 secondes
.venv/bin/python -m tests.vu_measures --config <fichier> --ecoutes 5 --duree 10
.venv/bin/python -m tests.vu_measures --temoin               # les mêmes phases, sans écoute : le témoin
.venv/bin/python -m tests.vu_measures --facon lien          # une seule part de l'écoute : lien, mesure ou relais
```

## Mesurer la liste des périphériques audio

Avec GStreamer 1.28.2, celui d'Ubuntu 26.04, lister les périphériques audio tuait parfois le processus ([#289](https://github.com/dascritch/machincast/issues/289)) : l'interface se fermait d'un coup à l'ouverture de la pré-écoute ou des préférences audio. La cause est chez GStreamer :

- depuis 1.28.0, `gst_device_monitor_start()` démarre les fournisseurs de périphériques dans un fil, qui annonce la fin par un message `DEVICE_MONITOR_STARTED` sur le bus du moniteur ;
- en 1.28.2, `gst_device_monitor_get_devices()` n'attend pas ce fil. La liste lue aussitôt est incomplète, et `gst_device_monitor_stop()` appelé pendant le démarrage corrompt une liste chaînée de GLib quand un fournisseur n'a pas pu démarrer. Le processus meurt alors dans `g_slist_delete_link`, sur un `abort()` ou une erreur de segmentation, ou ne rend plus la main ;
- GStreamer 1.28.3 fait attendre `gst_device_monitor_get_devices()` ([commit 85b37b18](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/commit/85b37b18ba4d8a215d9bf5220110401c134128f4), [MR !11554](https://gitlab.freedesktop.org/gstreamer/gstreamer/-/merge_requests/11554), « devicemonitor: Wait for start thread to finish when listing devices »). Le fil de démarrage interrompu par `stop()` garde son défaut, même dans la 1.28.8 ; il n'est plus atteint quand on attend le démarrage.

`machincast.audio.appliances` attendait donc le message de démarrage, au plus 5 secondes (`MONITOR_STARTUP`), avant de lire et d'arrêter le moniteur. Cela ne suffisait pas : avec PipeWire 1.6.2, arrêter un moniteur pendant que des sorties apparaissent ou disparaissent tue aussi le processus, dans un fil de PipeWire ([#305](https://github.com/dascritch/machincast/issues/305)), comme au verrouillage de la session ou à la mise en veille d'un écran qui porte une sortie HDMI. Depuis [#305](https://github.com/dascritch/machincast/issues/305), le processus garde **un seul moniteur, jamais arrêté** : la première liste le démarre et attend le message de démarrage ; les suivantes le lisent. Avant GStreamer 1.28, sans ce message, il n'y a rien à attendre. La mesure, hors du code de MachinCast, compare les façons de lister ; `--switch` fait apparaître et disparaître une sortie pendant la mesure, par `pactl` :

```bash
.venv/bin/python -m tests.device_measures                    # 20 processus de 50 listes, chaque façon
.venv/bin/python -m tests.device_measures -n 40 --ways moniteur moniteur-attendu
.venv/bin/python -m tests.device_measures -n 20 -r 300 --switch   # des sorties vont et viennent
```

Mesures du 28 octobre 2026 :

| Poste | Façon | Processus tués |
| --- | --- | --- |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, sans serveur audio | `moniteur` : démarré, lu, arrêté, comme avant [#289](https://github.com/dascritch/machincast/issues/289) | 8 sur 20, puis 8 sur 40 |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, sans serveur audio | `moniteur-attendu` : attend le démarrage, comme depuis [#289](https://github.com/dascritch/machincast/issues/289) | 0 sur 40 |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, sans serveur audio | `moniteur-sans-arret`, `moniteur-unique`, `sondage` | 0 sur 20 chacune |
| Ubuntu 26.04.1 LTS, GStreamer 1.28.2, PipeWire actif (poste d'antenne) | `moniteur`, `moniteur-attendu` | 0 sur 40 chacune |
| Ubuntu 24.04 LTS, GStreamer 1.24.2, sans serveur audio | `moniteur`, `moniteur-attendu` | 0 sur 20 chacune |
| Ubuntu 26.04 LTS, GStreamer 1.28.2, PipeWire 1.6.2 et WirePlumber, 300 listes par processus, `--switch` | `moniteur` | 6 sur 20 |
| idem | `moniteur-attendu`, comme de [#289](https://github.com/dascritch/machincast/issues/289) à [#305](https://github.com/dascritch/machincast/issues/305) | 5 sur 20 |
| idem | `moniteur-unique` : un seul moniteur, jamais arrêté, comme depuis [#305](https://github.com/dascritch/machincast/issues/305) | 0 sur 20 |
| idem | `sondage` | 1 sur 20 |
| idem, sans `--switch` | `moniteur-attendu`, `moniteur-unique` | 0 sur 20 chacune |

Avec PipeWire actif, sur le poste d'antenne, aucun processus n'est tombé tant que les sorties ne changent pas. Quand elles vont et viennent, l'arrêt du moniteur tombe dans un fil de PipeWire (`libgstpipewire.so`, `libpipewire-module-protocol-native.so`, `libpipewire-module-metadata.so`), comme le plantage de l'interface du 26 octobre 2026 relevé dans [#305](https://github.com/dascritch/machincast/issues/305). Le moniteur gardé ouvert suit ces changements, et sa liste est à jour.

**Reproduire sur un poste sans session audio**, comme la racine Ubuntu 26.04 de développement : installer `pipewire`, `wireplumber`, `pipewire-pulse` et `pulseaudio-utils`, puis, dans `dbus-run-session`, lancer `pipewire`, `wireplumber` et `pipewire-pulse` avec un `XDG_RUNTIME_DIR` à soi, et créer une sortie nulle (`pactl load-module module-null-sink sink_name=antenne`). Le scénario « La liste des périphériques du poste, en boucle, ne fait jamais tomber son processus » (`tests/features/device_list.feature`) la rejoue à chaque passage des tests.
