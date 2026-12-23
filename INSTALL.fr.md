# Installer MachinCast

*[English version](INSTALL.md)*

Ce document décrit l'installation de MachinCast sur un poste de diffusion, sa vérification, sa mise à jour et l'ajout d'autres comptes. Il s'adresse à l'administrateur du poste : il ne demande pas de connaître le code. L'usage des programmes une fois installés est décrit dans le [guide d'administration](doc/fr/administration/README.md), et celui de l'interface graphique dans le [guide de l'antenne](doc/fr/utilisateur/README.md). Le poste de développement est décrit dans le [guide du développement](doc/fr/developpement/poste.md).

Le script `install.sh` fait tout le travail. La section [Installer à la main](#installer-à-la-main) détaille chacune de ses étapes, pour qui veut les faire soi-même ou comprendre ce qu'il fait.

> **État du projet** : MachinCast 0.9.4 est la dernière version, avant la 1.0 ([RELEASE.md](RELEASE.fr.md)). L'indexation vérifie les sonores, `Machin player` diffuse la grille, depuis un terminal ou comme service, et l'interface graphique (`Machin interface`) la programme et la suit. Ce qui manque encore est dans les [tickets ouverts](https://github.com/dascritch/machincast/issues).

## Sommaire

- [En bref](#en-bref)
- [Prérequis](#prérequis)
- [Récupérer MachinCast](#récupérer-machincast)
- [Installer avec install.sh](#installer-avec-installsh)
- [Adapter la configuration](#adapter-la-configuration)
- [Choisir la langue](#choisir-la-langue)
- [Préparer le poste d'antenne](#préparer-le-poste-dantenne)
- [Vérifier l'installation](#vérifier-linstallation)
- [Service de diffusion](#service-de-diffusion)
- [Ajouter un autre compte](#ajouter-un-autre-compte)
- [Mettre à jour](#mettre-à-jour)
- [Réimporter une sauvegarde](#réimporter-une-sauvegarde)
- [Installer à la main](#installer-à-la-main)
- [Désinstaller](#désinstaller)
- [En cas de problème](#en-cas-de-problème)

## En bref

```bash
git clone https://github.com/dascritch/machincast.git ~/machincast
cd ~/machincast
./install.sh --simulation   # affiche ce qui sera fait, sans rien changer
./install.sh
```

`install.sh` ouvre sur la bannière de MachinCast et son numéro de version ([#517](https://github.com/dascritch/machincast/issues/517)). Il ne montre que les étapes, les avertissements (en jaune), les échecs (en jaune vif sur fond rouge sombre) et ce qu'il faut lire ; `--verbose` ajoute toutes les lignes techniques (liens créés, opérations SQL, fichiers déjà à jour), et `--simulation` les montre aussi. Les couleurs n'apparaissent que sur un terminal, jamais avec la variable `NO_COLOR`. Chaque question s'affiche en blanc et en gras, ou dans une fenêtre de kdialog sur un poste graphique, quand ce dernier est installé et que le script n'est pas lancé par ssh.

Sur un poste graphique, à la fin d'une installation neuve, une fenêtre de [prise en main](doc/fr/administration/commandes.md#prise-en-main-dune-installation--machin-prepare), **Machin prepare**, demande la langue, le nom de la radio et le cas d'usage, crée les premières banques et le fil musical, et propose les plugins et les cartes son.

Ensuite : adapter `machincast.toml` au besoin ([voir plus bas](#adapter-la-configuration)), puis redémarrer le poste pour lire le journal du service.

## Prérequis

- **Ubuntu 26.04 LTS**. Les autres versions LTS (24.04…) sont acceptées, avec un avertissement ; les versions qui ne sont pas LTS sont refusées. MachinCast est vérifié avec la version de GStreamer d'Ubuntu 26.04, la 1.28 : avec une version plus ancienne, comme la 1.24 d'Ubuntu 24.04, l'installation avertit, et rien n'est garanti ([#284](https://github.com/dascritch/machincast/issues/284)).
- **Le compte qui utilisera MachinCast, avec le droit `sudo`**. L'installation est mono-utilisateur : un seul compte Unix utilise MachinCast, celui qui l'installe. Le script se lance avec ce compte, jamais avec `sudo` : il demande le mot de passe pour les seules étapes qui l'exigent.
- **Un poste dédié**, avec un processeur à 1 GHz au minimum, 2 Go de mémoire vive et 50 Go d'espace disque pour les sonores ([#338](https://github.com/dascritch/machincast/issues/338)). En production, le [service de diffusion](#service-de-diffusion) y est installé.
- **Un accès à Internet**, pour apt et pip.
- **PostgreSQL 16 ou plus récent**, installé par le script s'il manque. Ubuntu 26.04 fournit une version qui convient.

Paquets installés par apt : uniquement ce que pip ne peut pas fournir. Toutes les bibliothèques Python, elles, viennent de pip, dans un environnement isolé ([#51](https://github.com/dascritch/machincast/issues/51)).

| Paquet | Rôle |
| --- | --- |
| `python3-venv` | Création de l'environnement virtuel Python. |
| `python3-dev` | En-têtes Python, pour compiler PyGObject lors du `pip install`. |
| `build-essential` | Compilateur C, pour PyGObject. |
| `pkg-config` | Recherche des bibliothèques lors de la compilation. |
| `libgirepository-2.0-dev` | Introspection GObject, dont PyGObject a besoin pour accéder à GStreamer. |
| `libcairo2-dev` | Cairo, dépendance de compilation de PyGObject. |
| `gir1.2-gstreamer-1.0` | Description de GStreamer pour PyGObject. |
| `gstreamer1.0-plugins-base` | Décodage Ogg Vorbis, conversion et rééchantillonnage audio. |
| `gstreamer1.0-plugins-good` | Décodage MP3, FLAC et WAV ; découpage des fichiers AAC bruts (`.aac`) ; lecture des streams HTTP et HTTPS. |
| `gstreamer1.0-plugins-bad` | Décodage AAC (fichiers `.m4a` et `.aac`). |
| `gstreamer1.0-alsa` | Sortie audio `alsa`. |
| `gstreamer1.0-pulseaudio` | Sortie audio `pulseaudio`. |
| `gstreamer1.0-pipewire` | Sortie audio `pipewire`. |
| `pipewire-bin` | `pw-link`, qui relie l'antenne à la pré-écoute pour l'écouter sous PipeWire ([#24](https://github.com/dascritch/machincast/issues/24)). Déjà présent avec PipeWire sur une Ubuntu de bureau. |
| `libmagic1t64` | Reconnaissance du type réel des fichiers sonores, sans se fier à leur extension ([#121](https://github.com/dascritch/machincast/issues/121)). |
| `postgresql` | Serveur de base de données. |
| `bash-completion` | Chargement de l'autocomplétion de `Machin`. Déjà présent sur une Ubuntu standard, absent d'une installation minimale. |
| `acl` | `setfacl`, qui laisse le service de diffusion lire MachinCast et les banques, sans changer leur propriétaire ni leur mode ([#381](https://github.com/dascritch/machincast/issues/381)). |
| `wireplumber` | Gestionnaire de session du PipeWire propre au service de diffusion ([#381](https://github.com/dascritch/machincast/issues/381)). Déjà présent avec PipeWire sur une Ubuntu de bureau. |

## Récupérer MachinCast

MachinCast s'installe **en place** : le répertoire où il se trouve devient le répertoire d'installation, et `/opt/machincast` pointe vers lui. Il ne faut donc plus le déplacer après l'installation.

L'installation est mono-utilisateur : MachinCast se place dans le répertoire personnel du compte qui l'utilise, par exemple `~/machincast`. Seule l'installation du [service de diffusion](#service-de-diffusion) le déplace, avec accord, vers `/opt/machincast`, que le service peut lire ([#381](https://github.com/dascritch/machincast/issues/381)).

```bash
git clone https://github.com/dascritch/machincast.git ~/machincast
cd ~/machincast
```

Chaque version publiée a aussi son archive, `machincast-<version>.tar.gz`, dans les [releases du dépôt](https://github.com/dascritch/machincast/releases) ([#41](https://github.com/dascritch/machincast/issues/41)). Elle s'utilise de la même façon : la décompresser dans le répertoire choisi, puis lancer `./install.sh` depuis ce répertoire. Ses notes sont dans [RELEASE.md](RELEASE.fr.md).

```bash
tar -xzf machincast-0.9.4.tar.gz -C ~
mv ~/machincast-0.9.4 ~/machincast
cd ~/machincast
```

Hors d'un dépôt git, **Aide → Version** donne la version et sa date de publication ; une mise à jour se fait alors en décompressant l'archive suivante à la place, `machincast.toml` gardé.

## Installer avec install.sh

Depuis le répertoire de MachinCast, avec son propre compte :

```bash
./install.sh --simulation   # affiche les commandes sans rien exécuter
./install.sh --verbose      # installe, en montrant aussi les lignes techniques
./install.sh                # installe
./install.sh --dev          # installe, avec les outils du poste de développement
./install.sh --service      # installe, avec le service de diffusion : ordinateur dédié à l'antenne seulement
./install.sh --desktop       # installe, et dépose le raccourci de l'interface sur le bureau sans le demander
./install.sh --no-desktop  # installe, sans raccourci sur le bureau ni question
./install.sh --stop-programs  # arrête sans le demander les programmes de MachinCast en cours
./install.sh --leave-programs  # les laisse tourner, sans le demander
./install.sh --no-restore   # ne propose pas de réimporter une sauvegarde ; --restore FICHIER la réimporte sans le demander
./install.sh --help         # aide
```

`--dev` se combine avec `--simulation`. Voir [Poste de développement](doc/fr/developpement/poste.md).

**Relançable** : chaque étape déjà faite est laissée telle quelle. En cas d'échec, corriger ce que le message indique, puis relancer le script. À la relance, PostgreSQL signale par des lignes `NOTICE:  role … has already been granted membership …` que le compte était déjà autorisé : ce n'est pas une erreur.

**Ce qu'il demande** : le mot de passe `sudo`, pour apt, pour les commandes passées en tant qu'utilisateur `postgres`, pour l'ajout au groupe `systemd-journal`, pour les liens dans `/opt`, `/usr/local/bin` et `/usr/share`, et, avec `--service`, pour le compte du service, ses répertoires, ses unités systemd et la règle polkit. Deux questions au plus, sans `--service` ; celles du service sont décrites avec lui ([Service de diffusion](#service-de-diffusion)). Si des programmes de MachinCast tournent : « Les arrêter pendant l'installation, puis les relancer ? [o/N] » ; Entrée répond non. `--stop-programs` et `--leave-programs` y répondent d'avance ; sans terminal, elle n'est pas posée, et ils continuent. À la première installation : « Déposer aussi le raccourci de MachinCast sur le bureau ? [O/n] » ; Entrée répond oui. `--desktop` et `--no-desktop` y répondent d'avance ; sans terminal, par exemple dans un script, elle n'est pas posée, et le raccourci ne va pas sur le bureau. Si le service de diffusion est déjà installé, sans `--service` ni `--remove-service`, l'installation le met à jour aussi, comme `--service`, sans redemander de dédier le poste, ses minuteurs comme ils étaient ([#557](https://github.com/dascritch/machincast/issues/557)) : une mise à jour du poste n'oublie pas le service. Quand il vient de créer la base de production : « Vous semblez faire une installation neuve de MachinCast. L'aviez-vous déjà fait tourner sur ce poste ou sur un autre ? Faut-il récupérer sa base de données ? » ([Réimporter une sauvegarde](#réimporter-une-sauvegarde)).

**Ce qu'il fait**, dans l'ordre :

| Étape | Ce qui se passe | Ce qui est modifié sur le poste |
| --- | --- | --- |
| Système | Vérifie qu'il est lancé sans `sudo`, sur une Ubuntu LTS. | Rien. |
| Accès au réseau | Vérifie que le poste joint internet ([#376](https://github.com/dascritch/machincast/issues/376)) : une seule de ces adresses qui répond suffit, `https://dascritch.net/machincast_test_its_connection`, `https://cpu.pm/machincast_test_its_connection`, `https://google.com`, par `curl --head`, ou le `python3` du système sans `curl`. Sans réseau, une **première installation** s'arrête : apt et pip en ont besoin. Une **mise à jour** continue, sans mettre à jour les paquets système ni les dépendances Python : la relancer une fois le réseau revenu. | Rien. |
| Programmes de MachinCast en cours | Liste ceux qui tournent, sous tous les comptes du poste : `Machin player` (le service de diffusion, une diffusion d'essai, une simulation), `Machin indexer`, `Machin interface`. Une mise à jour, et ses migrations de la base, ne doit pas se faire sous eux : selon la réponse à la question, il les arrête, le service par `systemctl stop`, les autres par un signal, avec `sudo` pour ceux d'un autre compte ([#254](https://github.com/dascritch/machincast/issues/254)). **Arrêtée, la diffusion se tait jusqu'à la fin de l'installation** ; l'interface perd les fiches qui n'étaient pas enregistrées. | Rien, ou programmes arrêtés. |
| Paquets système | Installe les paquets du [tableau des prérequis](#prérequis). | Paquets apt. |
| Environnement virtuel Python | Crée `.venv` dans le répertoire de MachinCast, sans accès aux paquets Python du système, et y installe MachinCast et ses dépendances. | `.venv` dans le répertoire de MachinCast. |
| Configuration | Copie `machincast.exemple.toml` en `machincast.toml` s'il n'existe pas. Un `machincast.toml` existant n'est jamais modifié. Ajoute à la [liste des fichiers créés par MachinCast](doc/fr/administration/configuration.md#fichiers-créés-par-machincast), `fichiers-machincast.txt`, ceux qu'une version d'avant la liste avait créés, s'ils existent, et les énumère ([#652](https://github.com/dascritch/machincast/issues/652)) : à la main, `python3 -m machincast.created_files --list fichiers-machincast.txt adopt FICHIER…`, avec `PYTHONPATH=src`. Ensuite, `install.sh` ne remplace ni ne retire aucun fichier hors de la liste, et y inscrit ceux qu'il installe. | `machincast.toml`, `fichiers-machincast.txt`. |
| Machin webserver, autrefois Machin intranet | Sur un poste installé avant le renommage ([#654](https://github.com/dascritch/machincast/issues/654)) : arrête et retire `machincast-intranet.service`, renomme le compte système, son groupe et les rôles PostgreSQL de Machin intranet, qui gardent leurs droits, et déplace son répertoire d'état et son certificat ([Mettre à jour](#mettre-à-jour)). Rien sur un poste neuf. | Compte et groupe système, rôles PostgreSQL, `/var/lib/machincast-webserver`. |
| PostgreSQL | En tant qu'utilisateur `postgres` : crée le rôle PostgreSQL du compte, **sans aucun droit particulier** sur le serveur ; crée les bases de production et de test nommées dans `machincast.toml`, dont le compte devient propriétaire ; crée les quatre rôles de groupe de MachinCast. Une base de production qu'il vient de créer peut reprendre une sauvegarde d'une installation précédente ([Réimporter une sauvegarde](#réimporter-une-sauvegarde)). Puis, avec le compte : applique le schéma aux deux bases. | Serveur PostgreSQL. |
| Rôles | En tant qu'utilisateur `postgres` : autorise le compte à endosser les quatre rôles de MachinCast, sans en hériter les droits. | Serveur PostgreSQL. |
| Paramètres | Importe dans la base de production, table `parameters`, au rôle `machincast_interface`, les paramètres des sections `[parameters.<portée>.<nom>]` de `machincast.toml` plus récents que leur ligne en base (Machin player et Machin interface le font aussi à leur démarrage), puis retire du fichier chaque secret de leurs sous-sections `secret`, chiffré en base, remplacé par un commentaire ([#123](https://github.com/dascritch/machincast/issues/123), [Secrets des plugins](doc/fr/administration/securite.md#secrets-des-plugins)). Sans clé `parameters.key`, en écrit d'abord une, au hasard, dans `machincast.toml`. | `machincast.toml`, base de production. |
| Journal système | Ajoute le compte au groupe `systemd-journal`, pour lire le journal du service. Effectif après le redémarrage du poste. | Groupes du compte. |
| Liens | `/opt/machincast` vers le répertoire de MachinCast ; `/usr/local/bin/Machin` vers le wrapper ; l'autocomplétion bash dans `/usr/share/bash-completion/completions/Machin`. | Trois liens symboliques. |
| Version et greffons GStreamer, sortie audio | Avertit si GStreamer ou ses greffons sont plus anciens que la version 1.28, avec laquelle MachinCast est vérifié, en nommant le paquet à mettre à jour ([#284](https://github.com/dascritch/machincast/issues/284)). Vérifie que GStreamer sait décoder MP3, M4A, AAC, Ogg, FLAC et WAV, lire les streams HTTP et HTTPS, et créer la sortie audio de `machincast.toml`, sans jouer aucun son. | Rien. |
| Raccourci de l'interface | Installe le raccourci **MachinCast**, avec son icône, dans le menu des applications du compte, rubrique Multimédia. Dépose aussi sur le Bureau le document éditable **« Votre installation MachinCast.md »**, depuis son modèle, s'il n'y est pas : l'équipe le complète, et **Aide → Votre installation…** l'ouvre ([#451](https://github.com/dascritch/machincast/issues/451), `python -m machincast.notes create`) ; il n'est jamais remplacé. Selon la réponse à la question, ou `--desktop`, le dépose aussi sur le bureau du compte (le dossier que donne `xdg-user-dir DESKTOP`, « Bureau » en français), exécutable pour que Plasma le lance sans avertissement. Un raccourci déjà sur le bureau est mis à jour sans question ; `--no-desktop` le laisse tel quel ([#62](https://github.com/dascritch/machincast/issues/62)). | `~/.local/share/applications/machincast.desktop`, et `machincast.desktop` sur le bureau ; l'icône de MachinCast dans le thème d'icônes du compte, `~/.local/share/icons/hicolor/512x512/apps/machincast.png`, que le réglage du son montre devant les programmes de MachinCast ([#296](https://github.com/dascritch/machincast/issues/296)). |

**Relance des programmes de MachinCast** : avant d'afficher `Installation terminée`, et même après un échec, il relance ceux qu'il a arrêtés : le service de diffusion (sauf avec `--remove-service`), et, pour son compte, la diffusion d'essai dans un terminal et l'interface dans la session graphique, avec leurs arguments. Il dit ce qui reste à rouvrir : une indexation interrompue, la simulation de l'interface, et les programmes des autres comptes, que leur compte relance.

À la fin, il affiche `Installation terminée`. Le service de diffusion n'est installé que sur demande : voir [Service de diffusion](#service-de-diffusion).

**Rôles PostgreSQL.** Chaque programme de MachinCast agit avec ses propres droits : `machincast_player` pour la diffusion, `machincast_indexer` pour l'indexation, `machincast_interface` pour l'interface graphique, `machincast_webserver` pour le serveur intranet ([#537](https://github.com/dascritch/machincast/issues/537)). Un compte de la radio se connecte avec son propre rôle PostgreSQL, qui ne donne accès à rien en lui-même : chaque programme endosse son rôle dès la connexion. Le détail est dans la [spécification, § 3.2](doc/fr/spec/3-base-de-donnees.md#32-rôles-et-droits).

## Adapter la configuration

La configuration est le fichier `machincast.toml`, dans le répertoire de MachinCast. Il n'est jamais versionné par git. Le modèle `machincast.exemple.toml` commente chaque clé, et le [tableau des clés de la spécification](doc/fr/spec/9-configuration.md) en donne le type et le rôle.

À adapter au moins :

- `audio.output` : `pipewire` (valeur du modèle), `pulseaudio`, `alsa`, ou `dummy`, la sortie factice, pour un essai sans aucun son ; avec `alsa`, le VU-mètre de l'interface est indisponible, faute de port de monitoring ([#24](https://github.com/dascritch/machincast/issues/24)) ;
- `audio.device` : le périphérique de l'antenne, **obligatoire pour diffuser** (sauf avec `dummy`) ; `"dummy"`, l'entrée « sortie factice », fait jouer l'antenne sans aucun son, pour une installation sans service de diffusion ([#339](https://github.com/dascritch/machincast/issues/339)). Sans lui, `Machin player` refuse de démarrer. Il peut aussi se choisir dans l'interface, **Fichier → Paramètres du service…**, page **Audio**, qui l'écrit dans `machincast.toml`. `.venv/bin/python -m machincast.installation devices` liste les périphériques de la sortie configurée, avec leur identifiant à recopier ; s'il n'en trouve aucun, il dit tout ce que voit GStreamer, et `gst-device-monitor-1.0 Audio/Sink` en donne le détail ;
- `audio.preview` : le périphérique de pré-écoute de l'interface, différent de celui de l'antenne ; il peut aussi se choisir ensuite dans la fenêtre de pré-écoute de l'interface ; `"dummy"`, l'entrée « sortie factice », désactive la pré-écoute ([#339](https://github.com/dascritch/machincast/issues/339)) ;
- `metadata.public_text` : le nom affiché sur la page publique à la place d'un titre masqué ;
- `player.state_socket` : facultatif, la socket d'état lue par l'interface ; par défaut dans le répertoire d'exécution du service de diffusion (`/run/machincast/lecture.sock`) quand il est installé, sinon dans celui du compte (`$XDG_RUNTIME_DIR/machincast/lecture.sock`) ;
- `[outputs]` : les chemins de l'airplay CSV (un fichier par jour), de la playlist et de la page HTML publique, dans le dossier `sorties` du répertoire de MachinCast par défaut. Pour publier la page sur le site de la radio, la copier ou la servir depuis ce chemin.

Les noms des bases (`database.production` et `database.test`) se choisissent **avant** de lancer `install.sh`, qui crée les bases sous ces noms. La base de test doit porter un autre nom que la base de production : MachinCast refuse sinon la configuration.

Toute clé inconnue est refusée, pour détecter les fautes de frappe. Après une modification, relancer `./install.sh` vérifie la configuration et la sortie audio.

Sans l'option `--config`, les programmes lisent toujours le `machincast.toml` du répertoire de MachinCast, quel que soit le répertoire d'où ils sont lancés ([#76](https://github.com/dascritch/machincast/issues/76)). `Machin --help` indique son chemin complet. Une autre configuration, placée elle aussi dans le répertoire de MachinCast, se désigne par `--config` :

```bash
Machin indexer                                         # lit ~/machincast/machincast.toml
Machin indexer --config ~/machincast/essai.toml        # lit essai.toml
```

## Choisir la langue

MachinCast parle français ou anglais, selon la langue de la session ([#360](https://github.com/dascritch/machincast/issues/360)) : `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` puis `LANG`, la première renseignée, comme pour les autres programmes. L'interface, les messages des binaires, leur aide, `Machin` et `install.sh` la suivent ; une langue que MachinCast ne parle pas donne l'anglais. Sur un poste en français, il n'y a rien à faire. Pour lancer un programme dans une autre langue :

```bash
LANGUAGE=en Machin interface      # interface en anglais, sur un poste en français
LANGUAGE=fr Machin indexer        # messages en français, sur un poste en anglais
```

Le service de diffusion et le serveur intranet parlent la langue du système (`localectl status`, `sudo localectl set-locale LANG=fr_FR.UTF-8`), sauf si `service.language` en impose une ([langue des services](doc/fr/administration/configuration.md#langue-des-services), [#855](https://github.com/dascritch/machincast/issues/855)). Le log de la base, lui, est écrit en anglais et traduit à l'affichage : l'écran des incidents le montre dans la langue de l'interface, quelle que soit celle du service.

## Préparer le poste d'antenne

Le poste qui diffuse est aussi un ordinateur de bureau : tout ce qu'il joue sur le périphérique de l'antenne part à l'antenne. Deux réglages du bureau l'évitent ([#250](https://github.com/dascritch/machincast/issues/250)). Une fois le [service de diffusion](#service-de-diffusion) installé, ils ne sont plus nécessaires : la carte de l'antenne lui est réservée, cachée aux sessions du poste, et aucun programme du bureau ne peut plus y jouer ([#381](https://github.com/dascritch/machincast/issues/381)). Ils valent pour une diffusion sans service, comme une diffusion d'essai. Les chemins ci-dessous sont ceux de la configuration du système de KDE Plasma, le bureau d'Ubuntu 26.04 LTS utilisé à l'antenne ; leurs noms peuvent varier d'une version ou d'un bureau à l'autre.

**1. L'antenne n'est pas la sortie par défaut du bureau.** La sortie par défaut est celle de tous les programmes qui n'en choisissent pas : le navigateur, une visioconférence, un lecteur de vidéos, les sons du système. Sur l'antenne, ils passeraient à l'air. MachinCast n'en a pas besoin : `Machin player` joue toujours sur `audio.device`, et la pré-écoute sur `audio.preview`, qu'ils soient ou non la sortie par défaut.

- Dans **Configuration du système → Son**, page des périphériques de lecture, choisir comme sortie par défaut un autre périphérique que celui de l'antenne : le casque de la régie, ou les haut-parleurs du poste.
- Pour vérifier, en ligne de commande : `wpctl status`, sous PipeWire, marque d'une `*` la sortie par défaut parmi les « Sinks » ; `pactl get-default-sink` donne son identifiant, à comparer à `audio.device`. `wpctl set-default <numéro>` en choisit une autre, d'après les numéros de `wpctl status`.

**2. Les sons de notification sont coupés.** Une notification, un message reçu, une clé USB branchée, le volume réglé au clavier font un son, sur la sortie par défaut, ou sur l'antenne si elle l'est encore. Avec le service de diffusion, ils ne sont plus actifs sur l'antenne ; sans lui :

- dans **Couleurs et thèmes → Thème global → Sons du système**, décocher, en haut à droite, **Activer les sons de notification** ;

  ![Sons du système de KDE Plasma : la case « Activer les sons de notification », en haut à droite, décochée](doc/fr/administration/images/kde-sons-du-systeme.png)

- dans **Son**, partie **Flux de lecture**, sur la ligne **Sons de notification**, couper le son par son bouton, à gauche de la réglette, qui passe à 0 %.

  ![Page Son de KDE Plasma : la ligne « Sons de notification » des flux de lecture, son coupé, à 0 %](doc/fr/administration/images/kde-sons-de-notification.png)

**L'économiseur d'écran et le verrouillage de la session peuvent rester actifs.** Le [VU-mètre](doc/fr/utilisateur/prise-en-main.md#vu-mètre-de-lantenne) se met en pause pendant la veille, et reprend au retour ([#346](https://github.com/dascritch/machincast/issues/346)) ; la diffusion, elle, continue. La mise en veille du poste, qui couperait l'antenne, demande le mot de passe d'un administrateur une fois le service installé ([La protection du poste](#service-de-diffusion), [#448](https://github.com/dascritch/machincast/issues/448)) : elle ne doit pas être programmée dans **Configuration du système → Gestion de l'énergie**.

## Vérifier l'installation

Redémarrer d'abord le poste, pour que le groupe `systemd-journal` soit pris en compte. Sous Ubuntu Desktop, se déconnecter puis se reconnecter ne suffit pas toujours : les nouveaux terminaux peuvent garder les anciens groupes de la session. Puis :

```bash
id -nG                                     # doit citer systemd-journal
Machin --help                              # aide du wrapper, liste des programmes
Machin indexer --help                   # aide de l'indexation
Machin indexer                          # indexation rapide
```

`Machin indexer` affiche un bilan, par exemple `2026-10-15T08:15:00+02:00 indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 0 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu`, et se termine avec le code 0. Sur un poste neuf, aucune banque n'existe encore, donc aucun répertoire à parcourir : les banques se créent dans l'interface ([#31](https://github.com/dascritch/machincast/issues/31), [guide de l'antenne](doc/fr/utilisateur/sonores.md#fiche-dune-banque)).

**Première indexation.** L'indexation rapide, par défaut, ne décode que les sonores nouvellement découverts (état « aperçu ») et vérifie seulement la présence des autres fichiers. L'audit complet décode tous les sonores, ce qui peut être long sur une grande discothèque :

```bash
Machin indexer                   # rapide
Machin indexer --full-audit   # complet, à lancer une fois après la première indexation
```

Les anomalies (fichier endommagé, illisible ou introuvable) s'affichent sur la sortie d'erreur avec le chemin du fichier ; elles ne bloquent pas l'indexation.

**Journal du service.** `Machin logs` suit le journal du service de diffusion. Tant que le service n'est pas installé ([#22](https://github.com/dascritch/machincast/issues/22)), il n'affiche rien, ce qui est normal.

## Service de diffusion

**Pour un ordinateur dédié à l'antenne seulement** ([#22](https://github.com/dascritch/machincast/issues/22)). Sans service, `Machin player` se lance à la main, et s'arrête avec son terminal : c'est ce qui convient pour essayer MachinCast. Avec le service, `machincast.service`, la diffusion démarre avec le poste, sans connexion de personne, et redémarre seule après un plantage.

```bash
./install.sh --service            # installe le service, ou le met à jour
./install.sh --service --no-timers   # sans les minuteurs des tâches, pilotées par un autre outil
./install.sh --remove-service    # le retire
```

`--service` se combine avec `--simulation`. `--no-timers` n'installe pas les minuteurs des tâches, et retire ceux d'une installation précédente : pour un poste dont un outil de déploiement, comme Ansible, pilote déjà les tâches ([#455](https://github.com/dascritch/machincast/issues/455)). **Ce qu'il fait**, après les étapes habituelles :

| Étape | Ce qui se passe | Ce qui est modifié sur le poste |
| --- | --- | --- |
| Poste dédié | Avant tout, dit que l'installation modifie le poste, qui devient dédié à l'antenne : un compte à part, la carte son de l'antenne réservée — aucune autre application ne pourra plus s'en servir —, les répertoires personnels fermés au service, leurs droits jamais changés. Demande de l'accepter ; refusé, ou sans terminal, rien n'est installé (`--dedicated` accepte sans le demander). | Rien. |
| Emplacement de MachinCast | Si MachinCast est dans un répertoire personnel (`/home`, `/root`, celui du compte), propose de le déplacer vers `/opt/machincast`, un lien symbolique prenant sa place ; install.sh reprend alors depuis là, avec les mêmes options, et refait l'environnement virtuel. Refusé, rien n'est installé : le service ne lit jamais un répertoire personnel. | MachinCast déplacé, un lien. |
| Antenne | Vérifie, par `python -m machincast.installation on-air`, que l'antenne joue sur une carte son ([#339](https://github.com/dascritch/machincast/issues/339)) : sur la sortie factice (`audio.output = "dummy"`, ou l'entrée « Sortie factice », `audio.device = "dummy"`), ou sur la sortie PulseAudio, que le service n'a pas ([#381](https://github.com/dascritch/machincast/issues/381)), install.sh s'arrête, sans rien installer du service, et recommande une autre sortie. Une antenne à renseigner est seulement signalée : le service refusera de démarrer sans elle. | Rien. |
| Compte du service | Crée le compte système et le groupe `machincast` (sans mot de passe ni shell, répertoire `/var/lib/machincast`), et ajoute le compte qui installe au groupe : il lit les logs du service et pré-écoute l'antenne. Le groupe vaut à la prochaine connexion. | Un compte et un groupe. |
| Base | Crée le rôle PostgreSQL `machincast`, qui se connecte par authentification peer et n'endosse que `machincast_player`, sans en hériter les droits. | Un rôle PostgreSQL. |
| Répertoire des sonores | Crée `/home/machincast`, au compte qui installe, groupe `machincast`, mode `2750` : les sonores s'y déposent ; le service les lit sans qu'aucun droit ne change. | Un répertoire. |
| Sonores dans un répertoire personnel | Liste les répertoires de banque et les fichiers ajoutés de la base qui sont dans un répertoire personnel, et que le service ne lit pas ; ceux qu'il lit déjà restent en place. Au choix : les **déplace** dans `/home/machincast` (un répertoire de banque garde son nom, un fichier ajouté va dans `fichiers`, un nom pris reçoit `-2`…), et la base suit, en une transaction, les fichiers revenant à leur place si elle échoue — la seule exception à [#96](https://github.com/dascritch/machincast/issues/96), acceptée à chaque fois ; les **retire** de la base, sans toucher aucun fichier ; ou les **laisse**, sans passer à l'antenne. Sans terminal, ils sont laissés. | Des fichiers déplacés, ou des lignes de la base. |
| Répertoires | Installe `/etc/tmpfiles.d/machincast.conf` (`python -m machincast.installation tmpfiles`) et crée, à chaque démarrage du poste, `/run/machincast`, `/var/log/machincast` et `/var/log/machincast/crash-dump`, à `machincast`, mode `2770` ; et `/etc/logrotate.d/machincast` (`logrotate`) : les logs tournent chaque semaine, 8 semaines gardées. | Deux fichiers de configuration, trois répertoires. |
| Bannière des shells | Installe `/etc/profile.d/machincast.sh` (`profile`) : à chaque nouveau shell interactif, sur un terminal, il lance `Machin banner` : la bannière de MachinCast, avec à sa droite son numéro de version, la radio, le serveur, si `Machin player` tourne ou est arrêté et, s'il tourne, l'événement en cours et le suivant ([#517](https://github.com/dascritch/machincast/issues/517)). Avant chaque invite de bash, il y met aussi l'état de `Machin player`, `[ON AIR] ` s'il joue, `[stopped] ` sinon, en blanc brillant gras sur fond rouge ([#707](https://github.com/dascritch/machincast/issues/707)). | Un fichier. |
| PipeWire du service | Installe `/etc/systemd/system/machincast-pipewire.service` et `machincast-wireplumber.service` (`pipewire-unit`, `wireplumber-unit`) : un PipeWire et un WirePlumber à lui, sous `machincast`, sans aucune session ; la socket de PipeWire est `/run/machincast/pipewire-0`. WirePlumber ne lit que `/etc/machincast/wireplumber` (`wireplumber-service` : les cartes son seulement) et la configuration du paquet. | Deux unités systemd, un fragment WirePlumber. |
| Carte de l'antenne | Installe `/etc/wireplumber/wireplumber.conf.d/50-machincast.conf` (`wireplumber-desktop`) : les sessions PipeWire du poste ne voient plus la carte de l'antenne, qui est au service — deux PipeWire n'ouvrent pas la même carte en même temps ; le WirePlumber de la session en cours est relancé. Après un changement de carte d'antenne, relancer `./install.sh --service`. | Un fragment WirePlumber. |
| Unité systemd | Installe `/etc/systemd/system/machincast.service`, rédigé par `python -m machincast.installation unit`, puis recharge systemd. | Une unité systemd. |
| Règle polkit | Installe `/etc/polkit-1/rules.d/50-machincast.rules`, rédigée par `python -m machincast.installation rule`. | Une règle polkit. |
| Protection du poste | Installe `/etc/systemd/logind.conf.d/50-machincast.conf` (`python -m machincast.installation logind`) et le relit par `systemctl reload systemd-logind`, sans fermer les sessions ; installe `/etc/systemd/system.conf.d/50-machincast.conf` (`system-conf`) et le relit par `systemctl daemon-reexec` ; masque `ctrl-alt-del.target` ([#448](https://github.com/dascritch/machincast/issues/448)). | Deux fragments de systemd, une cible masquée. |
| Cartes son éveillées | Installe `/etc/modprobe.d/machincast.conf` (`python -m machincast.installation power-save`), qui ôte l'économie d'énergie des cartes son intégrées (`options snd_hda_intel power_save=0`), et `/etc/udev/rules.d/50-machincast-usb.rules` (`usb-power`), qui laisse éveillés les périphériques USB, cartes son USB comprises ; puis les applique aussitôt, par `python -m machincast.power_save wake` ([#499](https://github.com/dascritch/machincast/issues/499)). Une carte qui s'endort coupe ou fait claquer l'antenne à son réveil ; le surcoût électrique est de quelques watts au plus ([Dépannage](TROUBLESHOOTING.fr.md#lantenne-claque-ou-perd-son-début-quand-une-carte-son-se-réveille)). Sans service, en essai, la case **Cartes son toujours éveillées**, page **Audio** de **Fichier → Paramètres du service…**, les règle depuis l'interface. | Un réglage de module, une règle udev. |
| Activation | Active le PipeWire du service, son WirePlumber et le service au démarrage du poste, et les démarre ; une unité ou une configuration modifiée les redémarre. | Services activés. |
| Service déjà installé, sans `--service` | Le met à jour, comme `--service` ([#557](https://github.com/dascritch/machincast/issues/557)), sans redemander de dédier le poste : les minuteurs des tâches restent installés, ou absents, comme avant. Il nomme d'abord ce qui n'est plus à jour pour cette version ([#376](https://github.com/dascritch/machincast/issues/376)). | Le service à jour. |
| Tâches | Sauf avec `--no-timers`, installe `/etc/systemd/system/machincast-indexing.service` et son minuteur `machincast-indexing.timer` (`python -m machincast.installation indexing-unit` et `indexing-timer`), et `machincast-tasks.service` et son minuteur `machincast-tasks.timer` (`tasks-unit` et `tasks-timer`), qui lance `bin/Machin tasks` tous les quarts d'heure, puis active les deux minuteurs ([#455](https://github.com/dascritch/machincast/issues/455)). L'ancien minuteur de la purge à midi, `machincast-purge.timer`, est retiré avec son unité : la purge passe à 10 h, par défaut, suivie de l'audit complet. | Deux unités et deux minuteurs systemd, un répertoire d'état. |

**Le service** tourne sous son propre compte système, `machincast` ([#381](https://github.com/dascritch/machincast/issues/381)) : il n'a besoin d'aucune session ouverte, et redémarre au démarrage du poste sans connexion de personne. Il joue par son propre PipeWire, son rôle en base est `machincast_player` seul, et il ne fait que lire MachinCast et les banques. Il lance `bin/Machin player`, avec le `machincast.toml` du répertoire de MachinCast, et le relance 5 secondes après un plantage. Son arrêt envoie `SIGTERM`, qui termine proprement le passage en cours. Ses messages vont dans le journal du système, que suit `Machin logs`, et dans `/var/log/machincast/Machin_player.log` ; ses rapports de crash dans `/var/log/machincast/crash-dump`. Le compte qui installe les lit, membre du groupe `machincast`.

**Le serveur intranet**, une fois allumé, tourne sous un autre compte système, `machincast-webserver` ([#549](https://github.com/dascritch/machincast/issues/549)), hors du groupe `machincast` : son rôle en base est `machincast_webserver` seul, il ne lit ni les sonores, ni le PipeWire du service, ni ses logs, et ne peut écrire que dans son répertoire d'état, `/var/lib/machincast-webserver`. Il suit l'antenne par une socket que Machin player lui réserve. Ses messages vont dans le journal du système : `journalctl -u machincast-webserver`.

**La lecture des sonores.** Le service ne lit jamais un répertoire personnel, et MachinCast ne change jamais les droits d'un répertoire personnel, ni des arborescences du système (`/etc`, `/usr`, `/media`, `/mnt`…). Les sonores vont dans `/home/machincast` ; une discothèque peut aussi être sous `/home/machincast`, `/opt`, `/srv` ou `/var`, dont la racine doit déjà se traverser, jamais changée, et hors des répertoires du système de `/var` (`lib`, `log`…) : `Machin grant-read` y donne la lecture. Sur un disque monté ailleurs, une banque est acceptée si le service la lit déjà ; hors de ces arborescences, `Machin grant-read` lui en donne la lecture, par des ACL, sans rien changer d'autre ([Commandes](doc/fr/administration/commandes.md#lecture-par-le-service-de-diffusion--machin-grant-read)). Ce que le service lit déjà est toujours accepté, même sous `/home` (un répertoire comme `/home/musiques`, ouvert à `machincast` par l'administrateur) ; l'interface du service refuse un sonore d'un répertoire personnel qu'il ne lit pas, et propose ailleurs d'en donner la lecture. Un fichier qu'il ne lit pas n'est pas joué, et le log le dit (`fichier illisible`).

**Les tâches** ([#455](https://github.com/dascritch/machincast/issues/455)) tournent sous le compte qui installe, propriétaire de la base :

- **l'indexation rapide**, `bin/Machin indexer`, toutes les heures ; une heure manquée, poste éteint, passe à son démarrage ;
- **la tâche quotidienne**, une fois par jour à partir de l'heure de `schedule.daily`, 10:00 par défaut, quand quelqu'un est probablement au studio pour voir un souci : `bin/Machin purge`, qui efface de la base ce qui dépasse la durée de péremption, `database.retention`, 60 jours par défaut, et jamais un fichier ([Purge de la base](doc/fr/administration/commandes.md#purge-de-la-base--machin-purge)) ; puis l'audit complet, `bin/Machin indexer --full-audit`. Elle remplace la purge de midi. Le minuteur `machincast-tasks.timer` lance tous les quarts d'heure `bin/Machin tasks`, qui fait ce qui est dû ([Commandes](doc/fr/administration/commandes.md#tâches-régulières--machin-tasks)) : `python -m machincast.schedule claim` ne laisse passer la tâche quotidienne que due, et note son passage dans `/var/lib/machincast-tasks`. Une tâche manquée, poste éteint, passe au quart d'heure qui suit son démarrage ; une tâche en échec n'est pas relancée avant le lendemain, et son échec est dans le journal et dans le log de la base.

À la main :

```bash
python -m machincast.installation indexing-unit --config machincast.toml | sudo install -D --mode=644 /dev/stdin /etc/systemd/system/machincast-indexing.service
python -m machincast.installation indexing-timer --config machincast.toml | sudo install -D --mode=644 /dev/stdin /etc/systemd/system/machincast-indexing.timer
python -m machincast.installation tasks-unit --config machincast.toml | sudo install -D --mode=644 /dev/stdin /etc/systemd/system/machincast-tasks.service
python -m machincast.installation tasks-timer --config machincast.toml | sudo install -D --mode=644 /dev/stdin /etc/systemd/system/machincast-tasks.timer
sudo systemctl daemon-reload
sudo systemctl enable --now machincast-indexing.timer machincast-tasks.timer
```

L'heure se règle dans `machincast.toml`, section `[schedule]`, ou dans l'interface, **Fichier → Paramètres du service…**, page **Tâches**, sans droit d'administrateur : les minuteurs ne changent pas, et la nouvelle heure vaut dès le jour même. Une indexation du même mode déjà en cours, lancée depuis l'interface, laisse sortir la tâche avec le code 3, qui n'est pas un échec. `systemctl list-timers 'machincast-*'` donne les prochains passages ; `journalctl --unit=machincast-indexing.service --unit=machincast-tasks.service`, ce qu'ils ont fait.

**Surveiller les répertoires des banques** par systemd (unités `.path`), pour relancer l'indexation dès qu'un fichier arrive, a été écarté ([#455](https://github.com/dascritch/machincast/issues/455)) : elles reposent sur inotify, qui ne suit ni les sous-répertoires, ni les disques réseau (NFS, SMB), et leur liste serait à réécrire, en administrateur, à chaque banque. L'indexation horaire et le menu **Maintenance** de l'interface y suffisent.

**La règle polkit** n'autorise que trois actions sur `machincast.service`, au seul compte de MachinCast : le démarrer, l'arrêter et le redémarrer, avec le mot de passe, ou l'empreinte, d'un administrateur du poste. Elle n'autorise rien d'autre, ni sur une autre unité. Jamais de `sudo` pour piloter la diffusion :

```bash
systemctl start machincast.service
systemctl stop machincast.service
systemctl restart machincast.service
systemctl status machincast.service machincast-pipewire.service machincast-wireplumber.service
```

**La protection du poste** ([#448](https://github.com/dascritch/machincast/issues/448)) : sur un poste d'antenne, une extinction, un redémarrage ou une mise en veille par mégarde coupe l'antenne. Ubuntu les permet sans mot de passe à toute session ouverte, et à l'écran de connexion. La même règle polkit les soumet au mot de passe, ou à l'empreinte, d'un administrateur, pour tout compte : éteindre, redémarrer, arrêter, mettre en veille ou en hibernation le poste (les actions `power-off`, `reboot`, `halt`, `suspend` et `hibernate` de `org.freedesktop.login1`, et leurs variantes `-multiple-sessions` et `-ignore-inhibit`). L'écran de connexion, qui n'a pas d'agent pour demander un mot de passe, ne peut plus éteindre le poste : ouvrir une session d'abord, ou `sudo poweroff` en console. logind éteindrait encore, sans polkit, à l'appui d'une touche ou à la fermeture du capot : son fragment les ignore tous (`HandlePowerKey`, `HandleRebootKey`, `HandleSuspendKey`, `HandleHibernateKey`, leur appui long, et `HandleLidSwitch` sur secteur, sur batterie et à la station d'accueil). Dans une session, le bureau garde la main sur la touche, et passe par logind, donc par la règle. Un appui long sur le bouton d'alimentation, que le matériel traite seul, éteint toujours, en dernier recours. En console, Ctrl+Alt+Suppr ne redémarre plus : `ctrl-alt-del.target` est masqué, et le fragment de systemd annule la rafale de sept appuis (`CtrlAltDelBurstAction=none`). À la main :

```bash
python -m machincast.installation logind --config machincast.toml | sudo install -D --mode=644 /dev/stdin /etc/systemd/logind.conf.d/50-machincast.conf
sudo systemctl reload systemd-logind
python -m machincast.installation system-conf --config machincast.toml | sudo install -D --mode=644 /dev/stdin /etc/systemd/system.conf.d/50-machincast.conf
sudo systemctl daemon-reexec
sudo systemctl mask ctrl-alt-del.target
```

**Depuis l'interface**, le menu **Diffusion** fait la même chose, avec la même authentification ([guide de l'antenne](doc/fr/utilisateur/antenne.md#piloter-la-diffusion), [#25](https://github.com/dascritch/machincast/issues/25)). Tant que le service n'est pas installé, la barre d'état de l'interface affiche `Installation non définitive : diffusion sans service`, et le menu **Diffusion** pilote une diffusion d'essai : `Machin player` dans une fenêtre de terminal, que l'interface sait arrêter et redémarrer.

**Avant d'installer le service**, arrêter tout `Machin player` lancé à la main : un second Machin player est refusé, tant que la socket d'état est occupée, et le service redémarrerait sans fin.

**Mise à jour d'un service installé avant [#381](https://github.com/dascritch/machincast/issues/381)** : il tournait sous le compte qui installe, dont la session restait active au démarrage. `./install.sh --service` le passe sous le compte `machincast` ; `sudo loginctl disable-linger "$(id -un)"` rend ensuite à la session son fonctionnement habituel.

`--remove-service` arrête et désactive le service, son PipeWire, son WirePlumber et les minuteurs des tâches, retire leurs unités, la règle et les fichiers de configuration, rend la carte de l'antenne aux sessions du poste, retire les fragments de logind et de systemd, démasque `ctrl-alt-del.target` et relit logind et systemd : le poste s'éteint, redémarre et se met en veille de nouveau comme le veut Ubuntu ([#448](https://github.com/dascritch/machincast/issues/448)), retire les réglages des cartes son, dont l'économie d'énergie revient au prochain redémarrage ([#499](https://github.com/dascritch/machincast/issues/499)), retire le rôle PostgreSQL `machincast`, puis le compte et le groupe `machincast`. Les logs restent dans `/var/log/machincast`, les sonores dans `/home/machincast`, et MachinCast dans `/opt/machincast`. **Aucun répertoire qui contient un fichier sonore n'est jamais retiré**, ni `/home/machincast`, même vide ([#430](https://github.com/dascritch/machincast/issues/430)) : install.sh ne retire que les répertoires qu'il a créés, une fois vérifié qu'ils ne contiennent aucun fichier sonore (toute extension des [formats indexés](doc/fr/spec/6-binaire-indexation.md#62-indexation-des-répertoires-de-banques), quelle que soit sa casse), et dit ceux qu'il garde. La purge se lance ensuite à la main, par `Machin purge`.

## Ajouter un autre compte

MachinCast est prévu pour un seul compte Unix, celui qui l'installe, et `install.sh` n'autorise que lui. Si un autre compte doit exceptionnellement y accéder, un administrateur (un compte avec `sudo`) lance, en remplaçant `programmation` par le nom du compte :

```bash
COMPTE=programmation
# Rôle PostgreSQL du compte, sans aucun droit particulier sur le serveur
sudo -u postgres createuser "${COMPTE}"
# Autorisation à endosser les quatre rôles de MachinCast, sans en hériter les droits
sudo -u postgres psql -c "GRANT machincast_player, machincast_indexer, machincast_interface, machincast_webserver TO \"${COMPTE}\" WITH INHERIT FALSE, SET TRUE"
# Lecture du journal du service, effective après le redémarrage du poste
sudo usermod --append --groups systemd-journal "${COMPTE}"
```

Pour ne lui donner qu'une partie des droits, ne nommer que les rôles voulus dans le `GRANT` : par exemple `machincast_indexer` seul pour un compte qui ne fait qu'indexer.

Le compte doit aussi pouvoir lire le répertoire de MachinCast. Sous Ubuntu, un répertoire personnel n'est lisible que par son propriétaire : une installation dans `~/machincast` reste donc inaccessible aux autres comptes tant que ces droits ne sont pas changés.

Pour retirer l'accès d'un compte :

```bash
COMPTE=programmation
sudo -u postgres psql -c "REVOKE machincast_player, machincast_indexer, machincast_interface, machincast_webserver FROM \"${COMPTE}\""
```

## Mettre à jour

Depuis le répertoire de MachinCast :

```bash
git pull
./install.sh
```

`install.sh` met à jour les dépendances Python et applique les nouvelles migrations du schéma aux deux bases. **Avec le service de diffusion**, il met aussi à jour le service installé, même sans `--service` ([#557](https://github.com/dascritch/machincast/issues/557)), et nomme ce qui n'était plus celui de cette version ([#376](https://github.com/dascritch/machincast/issues/376)) : un service d'avant peut appeler un programme qui n'existe plus, comme `Machin lecture`, devenu `Machin player` ; il ne démarre alors plus, et s'arrête avec le code 2, ce que dit l'interface. Si des programmes de MachinCast tournent, il propose d'abord de les arrêter, puis les relance à la fin ([Installer avec install.sh](#installer-avec-installsh)) : pour ne pas faire taire l'antenne au mauvais moment, lancer la mise à jour hors d'une émission. `machincast.toml` n'est pas modifié : comparer avec `machincast.exemple.toml` pour y ajouter les nouvelles clés, que MachinCast signale sinon comme manquantes.

À la main, sans relancer `install.sh` :

```bash
git pull
.venv/bin/pip install --constraint constraints.txt --editable .
.venv/bin/python -m machincast.installation migrate --config machincast.toml
```

`migrate` applique le schéma aux bases de production et de test de la configuration. Pour une seule base, la même chose avec yoyo :

```bash
.venv/bin/yoyo apply --batch --database "postgresql+psycopg:///machincast?host=/var/run/postgresql" src/machincast/migrations/
```

**Entretenir la base.** `Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127)) sauvegarde la base de production avec `pg_dump`, dans le répertoire des sauvegardes (le répertoire personnel du compte par défaut, [#347](https://github.com/dascritch/machincast/issues/347)), applique les migrations manquantes, vérifie les rôles, puis l'optimise (`VACUUM ANALYZE`). L'interface la lance aussi, après confirmation, menu **Maintenance → Maintenance de la base de données…**. Détails et restauration : [Maintenance de la base](doc/fr/administration/commandes.md#maintenance-de-la-base--machin-maintenance-db).

**Purger la base.** `Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268)) efface de la base de production l'airplay et le log plus vieux que la durée de péremption (`database.retention`, 60 jours par défaut), et les éléments supprimés depuis plus longtemps ; jamais un fichier. Le service de diffusion l'installe avec un minuteur, chaque jour à l'heure de `schedule.daily`, 10:00 par défaut, suivie de l'audit complet ; l'indexation rapide passe toutes les heures ([#455](https://github.com/dascritch/machincast/issues/455)) : une installation qui a déjà le service les reçoit en relançant `./install.sh`, qui propose de le mettre à jour et remplace l'ancien minuteur de midi. Détails : [Purge de la base](doc/fr/administration/commandes.md#purge-de-la-base--machin-purge).

**Configuration en anglais** ([#357](https://github.com/dascritch/machincast/issues/357)). Les sections, clés et valeurs de `machincast.toml` sont en anglais : `[database]`, `[outputs]`, `[metadata]`, `[player]`, `[dead_air]`, `audio.output`, `audio.device`, `audio.preview`, `dummy` pour la sortie factice… Un ancien `machincast.toml` est refusé, en nommant la nouvelle section : le refaire depuis `machincast.exemple.toml`.

**Machin webserver** ([#654](https://github.com/dascritch/machincast/issues/654)). `Machin intranet` s'appelle désormais `Machin webserver`, et l'ancien nom n'est plus reconnu. `./install.sh` reprend un poste installé avant : il arrête et retire l'unité `machincast-intranet.service`, renomme le compte système, son groupe et les rôles PostgreSQL `machincast-intranet` et `machincast_intranet` en `machincast-webserver` et `machincast_webserver`, qui gardent leurs droits, et déplace le répertoire d'état, avec le certificat généré, en `/var/lib/machincast-webserver` ; `./install.sh --service` installe ensuite `machincast-webserver.service`. Le journal `Machin_intranet.log` reste ; le nouveau est `Machin_webserver.log`. À la main : `sudo -u postgres psql -c 'ALTER ROLE machincast_intranet RENAME TO machincast_webserver'`. Une sauvegarde d'avant se réimporte telle quelle.

**Les plugins de l'intranet** ([#999](https://github.com/dascritch/machincast/issues/999)). Depuis MachinCast 0.9.4, l'intranet et son API ne s'ouvrent qu'avec leurs plugins, désactivés par défaut. Sur un poste où l'intranet est allumé, cocher **API**, et **Espace web** pour ses pages, dans l'onglet **Plugins** des **Paramètres du service…** ; ou les ajouter dans `machincast.toml` à ceux de la section `[plugins]`, `enabled = ["api", "web_space"]`, puis `sudo systemctl restart machincast-webserver`. Jusque-là, Machin webserver s'arrête aussitôt, code 4, et son journal dit pourquoi.

**Noms anglais des commandes** ([#356](https://github.com/dascritch/machincast/issues/356)). `Machin lecture` s'appelle désormais `Machin player`, `Machin indexation` `Machin indexer`, `Machin dev-captures` `Machin dev-screenshots`, et leurs options sont en anglais (`--full-audit`, `--sound`, `--window`, `--force`, `--seed`, `--name`, `--directory`, `--backups`, `--keep-open`), comme celles d'`install.sh` (`--desktop`, `--no-desktop`, `--stop-programs`, `--leave-programs`, `--remove-service`) et les étapes de `python -m machincast.installation`. Les anciens noms ne sont plus reconnus : une installation existante se refait de zéro, `./install.sh --service` compris pour réécrire l'unité du service, qui lance `bin/Machin player`.

**Schéma en anglais** ([#358](https://github.com/dascritch/machincast/issues/358)). Les tables, colonnes, types, valeurs et rôles de la base sont en anglais : `sounds`, `banks`, `events`, `event_items`, `airplay`, `log`…, rôles `machincast_player`, `machincast_indexer` et `machincast_interface`. Une base créée avec l'ancien schéma, aux noms français, ne se met pas à jour, et MachinCast ne la reconnaît plus ([#384](https://github.com/dascritch/machincast/issues/384)) : la sauvegarder si elle contient quelque chose d'utile, puis la recréer, base de test comprise. **Cela efface son contenu** : ce n'est possible que tant que MachinCast n'est pas en production. Les commandes de ce document utilisent les noms de bases du modèle, `machincast` et `machincast_test` : les remplacer par ceux de `database.production` et `database.test` dans `machincast.toml`.

```bash
sudo -u postgres dropdb machincast
sudo -u postgres dropdb machincast_test
./install.sh
```

`install.sh` crée les nouveaux rôles. Les anciens, `machincast_lecture` et `machincast_indexation`, ne servent plus : une fois les deux bases recréées, ils se suppriment par `sudo -u postgres psql -c "DROP ROLE machincast_lecture, machincast_indexation"`. Une requête écrite à la main sur les anciens noms est à réécrire.

## Réimporter une sauvegarde

Pour repartir vite après une panne, ou en changeant de poste ([#347](https://github.com/dascritch/machincast/issues/347)), une installation neuve reprend la base d'une installation précédente : celle d'une sauvegarde faite par `Machin backup-db`, l'entrée **Maintenance → Exporter la base…** de l'interface, ou `Machin maintenance-db` ([Export et réimportation de la base](doc/fr/administration/commandes.md#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db)). Les sauvegardes vont dans le répertoire personnel du compte, ou dans celui réglé dans **Fichier → Paramètres du service…**, page **Sauvegarde**, qui copie aussi `machincast.toml` ailleurs, comme sur une clé USB.

Sur le poste neuf, recopier les fichiers sonores aux mêmes chemins, et le `machincast.toml` copié, renommé en `machincast.toml`, dans le répertoire de MachinCast ; puis lancer `./install.sh`. **Quand il vient de créer la base de production**, et seulement alors, il demande s'il faut récupérer une base de données :

- **sur un bureau graphique**, par une fenêtre de kdialog : **Oui, importer une sauvegarde** ouvre le sélecteur de fichiers, depuis le répertoire personnel, sur les sauvegardes `.sql` ; **Non, on repart de zéro** passe à la suite ;
- **sans affichage graphique**, comme par ssh, dans le terminal : `[o/N]`, puis le chemin du fichier, `~` compris ;
- **sans terminal ni affichage**, rien n'est demandé, et rien n'est réimporté : `./install.sh --restore FICHIER` en réimporte une sans rien demander, et `--no-restore` ne la propose pas.

Il la réimporte par `Machin restore-db`, qui la vérifie : une sauvegarde de MachinCast, d'une version qui n'est pas plus récente que celle installée. Une sauvegarde refusée repose la question : en choisir une autre, ou repartir de zéro. Puis il applique à la base les migrations qui lui manquent, et continue. Avec `--restore`, une sauvegarde refusée arrête `./install.sh`, avant le schéma : la base reste vide ; corriger, puis réimporter à la main par `Machin restore-db FICHIER` avant de relancer `./install.sh`.

Une base de production qui existe déjà n'est jamais écrasée : la question n'est pas posée, et `Machin restore-db` refuse une base qui n'est pas vide.

## Installer à la main

Les commandes ci-dessous sont celles qu'enchaîne `install.sh`. Elles se lancent depuis le répertoire de MachinCast, avec son propre compte. Les noms de bases sont ceux du modèle de configuration : `machincast` et `machincast_test`.

**1. Paquets système.**

```bash
sudo apt install python3-venv python3-dev build-essential pkg-config libgirepository-2.0-dev libcairo2-dev \
	gir1.2-gstreamer-1.0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
	gstreamer1.0-alsa gstreamer1.0-pulseaudio gstreamer1.0-pipewire pipewire-bin libmagic1t64 postgresql bash-completion acl wireplumber
```

**2. Environnement virtuel Python.** Jamais `--system-site-packages` : MachinCast ne doit pas dépendre des versions des paquets Python de la distribution.

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install --constraint constraints.txt --editable .
```

`constraints.txt` fixe la version exacte de chaque dépendance Python, de développement comprises ([#438](https://github.com/dascritch/machincast/issues/438)) : `pyproject.toml` ne donne que des minimums, et sans lui deux postes installés à des dates différentes n'auraient pas les mêmes versions. `install.sh` le passe toujours à pip.

**3. Configuration.**

```bash
cp machincast.exemple.toml machincast.toml
```

Puis l'adapter (voir [Adapter la configuration](#adapter-la-configuration)).

**4. PostgreSQL.** Tout ce qui demande des droits sur le serveur passe par l'utilisateur `postgres` : le compte ne reçoit ni `CREATEDB`, ni `CREATEROLE`. Il devient seulement propriétaire des deux bases, ce qui lui permet d'y appliquer le schéma.

```bash
sudo -u postgres createuser "$(id -un)"
sudo -u postgres createdb --owner="$(id -un)" machincast
sudo -u postgres createdb --owner="$(id -un)" machincast_test
sudo -u postgres psql -c "CREATE ROLE machincast_player NOLOGIN" -c "CREATE ROLE machincast_indexer NOLOGIN" \
	-c "CREATE ROLE machincast_interface NOLOGIN" -c "CREATE ROLE machincast_webserver NOLOGIN"
.venv/bin/python -m machincast.installation migrate --config machincast.toml
```

Les quatre rôles de groupe appartiennent au serveur, pas à une base : ils servent aux deux bases, et ne se créent qu'une fois. Une erreur `role … already exists` signifie qu'ils existent déjà.

**5. Rôles du compte.**

```bash
sudo -u postgres psql -c "GRANT machincast_player, machincast_indexer, machincast_interface, machincast_webserver TO \"$(id -un)\" WITH INHERIT FALSE, SET TRUE"
```

**Paramètres.** Importer les paramètres de `machincast.toml` en base, chiffrer leurs secrets, et les retirer du fichier ([#123](https://github.com/dascritch/machincast/issues/123)) :

```bash
.venv/bin/python -m machincast.installation parameters --config machincast.toml
```

**6. Journal système.**

```bash
sudo usermod --append --groups systemd-journal "$(id -un)"
```

**7. Liens.**

```bash
sudo ln --symbolic --force --no-dereference "$(pwd)" /opt/machincast
sudo ln --symbolic --force --no-dereference /opt/machincast/bin/Machin /usr/local/bin/Machin
sudo ln --symbolic --force --no-dereference /opt/machincast/bash-completion/Machin /usr/share/bash-completion/completions/Machin
```

Sans ces liens, le wrapper s'appelle par `bin/Machin` depuis le répertoire de MachinCast, et l'autocomplétion se charge dans le shell courant par `source bash-completion/Machin`.

**Raccourci de l'interface.** Dans le menu des applications, puis, si on le veut, sur le bureau, exécutable :

```bash
.venv/bin/python -m machincast.installation shortcut --config machincast.toml >machincast.desktop
install -D --mode=644 machincast.desktop ~/.local/share/applications/machincast.desktop
install -D --mode=755 machincast.desktop "$(xdg-user-dir DESKTOP)/machincast.desktop"
rm machincast.desktop
install -D --mode=644 src/machincast/interface/machincast.png ~/.local/share/icons/hicolor/512x512/apps/machincast.png
```

Le raccourci lance `bin/Machin interface` depuis le répertoire de MachinCast, avec l'icône `src/machincast/interface/machincast.png`, le logo des équipes techniques de la radio ([#213](https://github.com/dascritch/machincast/issues/213)), ou l'image de `interface.icon` quand elle existe ([#111](https://github.com/dascritch/machincast/issues/111)) ; une icône choisie dans les préférences de l'interface réécrit aussitôt les raccourcis installés. Déplacer le répertoire de MachinCast demande de le refaire. La dernière commande installe l'icône de MachinCast dans le thème d'icônes du compte : le réglage du son de Plasma la montre devant « MachinCast lecteur », « MachinCast interface » et « MachinCast installation », les noms sous lesquels les programmes se présentent à PipeWire ([#296](https://github.com/dascritch/machincast/issues/296)).

**8. Vérification des greffons GStreamer et de la sortie audio.**

```bash
.venv/bin/python -m machincast.installation check --config machincast.toml
```

Pour chaque greffon manquant, la commande nomme le paquet apt à installer.

## Désinstaller

```bash
./install.sh --remove-service   # si le service de diffusion est installé
sudo rm /opt/machincast /usr/local/bin/Machin /usr/share/bash-completion/completions/Machin   # /opt/machincast : le lien seulement
rm --force ~/.local/share/applications/machincast.desktop "$(xdg-user-dir DESKTOP)/machincast.desktop"
sudo -u postgres dropdb machincast
sudo -u postgres dropdb machincast_test
```

Les noms de bases sont ceux du modèle : reprendre ceux de `database.production` et `database.test` dans `machincast.toml`. Sur un poste de développement, la base de test peut servir à d'autres copies de MachinCast : ne la supprimer que si elle n'est plus utilisée.

**Les deux commandes `dropdb` effacent la programmation et l'historique de diffusion.** Les fichiers sonores, eux, ne sont jamais modifiés ni supprimés par MachinCast ([#96](https://github.com/dascritch/machincast/issues/96)) : ils restent en place, ni la désinstallation ni la suppression des bases n'y touchent. Le répertoire de MachinCast peut ensuite être supprimé. Si l'installation du service l'a déplacé en `/opt/machincast`, ce n'est plus un lien mais le répertoire lui-même : `rm` le refuse sans `--recursive`, et c'est ce répertoire qu'il reste à supprimer. Les rôles PostgreSQL et les paquets apt restent en place : ils peuvent servir à d'autres logiciels.

## En cas de problème

| Message | Cause et solution |
| --- | --- |
| `install.sh : lancer install.sh avec son propre compte, sans sudo` | Le script a été lancé avec `sudo` ou en `root`. Le relancer avec son compte. |
| `install.sh : Ubuntu LTS requis (cible : 26.04 LTS)` | Le système n'est pas une Ubuntu LTS. `./install.sh --simulation` montre tout de même les commandes. |
| `install.sh : configuration … à corriger, puis relancer install.sh` | `machincast.toml` est invalide : le message précédent nomme la clé en cause. |
| `antenne sur la sortie factice : le service de diffusion ne jouerait aucun son ; …`, puis `install.sh : service de diffusion non installé : l'antenne ne lui convient pas` | `./install.sh --service` sur une configuration dont l'antenne ne joue aucun son ([#339](https://github.com/dascritch/machincast/issues/339)). Choisir la carte son de l'antenne dans l'interface, **Fichier → Paramètres du service…**, page **Audio** (la sortie factice y est alors grisée si le service est déjà installé), ou dans `audio.output` et `audio.device` de `machincast.toml`, puis relancer `./install.sh --service`. |
| `antenne sur la sortie PulseAudio : le service de diffusion joue par son propre PipeWire ; …`, puis `install.sh : service de diffusion non installé : l'antenne ne lui convient pas` | `./install.sh --service` sur une configuration dont l'antenne est sur la sortie PulseAudio ([#381](https://github.com/dascritch/machincast/issues/381)) : le service n'a pas de serveur PulseAudio. Choisir la sortie PipeWire dans l'interface, **Fichier → Paramètres du service…**, page **Audio**, ou dans `audio.output` de `machincast.toml`, puis relancer `./install.sh --service`. |
| `périphérique de l'antenne non renseigné : …` | `audio.device` manque : le donner dans `machincast.toml`, ou dans l'interface, **Fichier → Paramètres du service…**, page **Audio**. Puis relancer la diffusion. |
| `sortie audio indisponible : …` | La sortie de `audio.output` ne peut pas être créée : installer le greffon nommé, ou vérifier `audio.device`. Relancer `install.sh` vérifie la sortie. |
| `indexation refusée : une autre indexation rapide est en cours sur cette base`, ou `un autre audit complet` (code 3) | Une indexation du même mode tourne déjà sur la base, lancée d'un terminal, de l'interface ou d'un autre poste. Attendre sa fin, puis relancer. Sa fenêtre, si elle vient de l'interface, peut l'arrêter. |
| `--window demande un affichage graphique …` | `--window` a été donné sans session graphique, par exemple en SSH : lancer `Machin indexer` sans `--window`, son journal s'affiche dans le terminal. |
| `base de données injoignable` | PostgreSQL n'est pas démarré (`sudo systemctl start postgresql`), ou `database.socket` ne désigne pas sa socket. |
| `droits insuffisants pour appliquer le schéma dans la base …` | La base existait déjà et appartient à un autre compte, ou ses tables ont été créées par un autre compte. Tant qu'elle ne contient rien d'utile, la supprimer (`sudo -u postgres dropdb …`) puis relancer `install.sh`, qui la recrée. |
| `… : greffon GStreamer absent, installer …` | Un format sonore ou la sortie audio configurée ne peut pas fonctionner. Installer le paquet nommé, puis relancer `install.sh`. |
| `GStreamer 1.24.2 : MachinCast est vérifié avec la version 1.28 (Ubuntu 26.04 LTS) ; mettre à jour libgstreamer1.0-0` | Avertissement : GStreamer, ou l'un de ses greffons, est plus ancien que la version vérifiée. L'installation continue, mais la version installée n'a pas été vérifiée. Passer le poste en Ubuntu 26.04 LTS, ou mettre à jour le paquet nommé. |
| `install.sh : … existe et n'est pas un lien symbolique` | Un fichier ou un répertoire occupe déjà la place d'un lien, par exemple une ancienne installation dans `/opt/machincast`. Le déplacer, puis relancer `install.sh`. |
| `configuration invalide : …` (code 2) | Le message nomme le fichier et la clé en cause. `fichier de configuration introuvable` : le `machincast.toml` du répertoire de MachinCast n'existe pas ; le copier depuis `machincast.exemple.toml`, ou relancer `install.sh`. |
| `install.sh` : `attention : … est superutilisateur de PostgreSQL` | Le compte peut tout faire sur le serveur PostgreSQL, et endosse les rôles de MachinCast sans autorisation, ce que MachinCast ne demande pas. S'il ne sert pas à autre chose, retirer ce droit avec la commande donnée. Tant qu'il est superutilisateur, le scénario de `roles.feature` qui vérifie les autorisations du compte de test échoue, en donnant les commandes à lancer. |
| `erreur de base de données : … permission denied to set role …` | Le compte n'est pas autorisé à endosser le rôle : voir [Ajouter un autre compte](#ajouter-un-autre-compte). |
| Fenêtre « MachinCast : base de données injoignable », au lancement de `Machin interface` | L'interface n'accède pas à la base de `database.production`. Le bouton « Ouvrir INSTALL.md » ouvre ce document, et les détails de la fenêtre donnent l'erreur de PostgreSQL. `connection … failed` ou `No such file or directory` : PostgreSQL n'est pas démarré (`sudo systemctl start postgresql`), ou `database.socket` ne désigne pas sa socket. `database … does not exist` : relancer `install.sh`, qui crée la base. `permission denied to set role` : voir [Ajouter un autre compte](#ajouter-un-autre-compte). |
| `sauvegarde impossible : pg_dump introuvable, installer postgresql-client` | `pg_dump` manque : `sudo apt install postgresql-client`, puis relancer. Rien n'a été modifié. |
| `sauvegarde impossible : … ; maintenance arrêtée, rien n'a été modifié` | Le répertoire des sauvegardes ne peut pas être écrit, le disque est plein, ou `pg_dump` a échoué : son erreur suit. Corriger, ou donner un autre répertoire avec `--backups`. |
| `rôle … : absent du serveur, ou non endossable par le compte` | Lancer, avec un compte administrateur, les deux commandes données par le message, puis relancer la maintenance. Voir aussi [Ajouter un autre compte](#ajouter-un-autre-compte). |
| `Machin logs` réclame le groupe `adm` ou `systemd-journal`, ou n'affiche que des messages de son propre compte | Le groupe n'est pas encore pris en compte par la session. Si `id -nG "$(id -un)"` cite `systemd-journal` mais pas `id -nG`, l'ajout est fait : redémarrer le poste. Sinon, relancer `install.sh`. |
| `Style de KDE non chargé : le système n'a pas Qt …` | Sous KDE, une mise à jour du système a changé la version de Qt : l'interface garde un style neutre, et fonctionne. Mettre MachinCast à jour, puis relancer `./install.sh`. |

Les messages d'information s'affichent sur la sortie standard ; les anomalies et les erreurs sur la sortie d'erreur. Chaque ligne commence par son heure, en ISO 8601, avec le décalage horaire du poste, par exemple `2026-10-23T07:55:19+02:00 sortie audio indisponible : …` ([#253](https://github.com/dascritch/machincast/issues/253)) ; le tableau ci-dessus la laisse de côté. Celles de `install.sh` commencent par `install.sh :`.
