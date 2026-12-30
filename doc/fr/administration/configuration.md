# Configuration et droits

[Guide d'administration](README.md) › Configuration et droits

- [Configuration](#configuration)
- [Sections et pages de l'interface](#sections-et-pages-de-linterface)
- [Cache des formes d'onde](#cache-des-formes-donde)
- [Les fichiers sonores ne sont jamais modifiés](#les-fichiers-sonores-ne-sont-jamais-modifiés)
- [Sorties de la diffusion](#sorties-de-la-diffusion)
- [Fiches vierges](#fiches-vierges)
- [Réglages de l'interface, par compte](#réglages-de-linterface-par-compte)
- [Fichiers créés par MachinCast](#fichiers-créés-par-machincast)
- [Plugins](#plugins)
- [Paramètres des plugins, et leurs secrets](#paramètres-des-plugins-et-leurs-secrets)
- [Durée de péremption](#durée-de-péremption)
- [Premier jour de la semaine](#premier-jour-de-la-semaine)
- [Langue des services](#langue-des-services)
- [Droits de chaque programme dans la base](#droits-de-chaque-programme-dans-la-base)
- [Comptes de l'intranet](#comptes-de-lintranet)

## Configuration

Chaque programme lit sa configuration dans le fichier `machincast.toml` **du répertoire de MachinCast**, quel que soit le répertoire d'où il est lancé ([#76](https://github.com/dascritch/machincast/issues/76)). `Machin --help` affiche son chemin complet. Une autre configuration, placée elle aussi dans le répertoire de MachinCast, se désigne par `--config`.

Le modèle commenté est `machincast.exemple.toml`, et le [tableau des clés de la spécification](../spec/9-configuration.md) donne le type et le rôle de chacune. Toute clé inconnue est refusée, pour détecter les fautes de frappe : le programme s'arrête alors avec le code 2 et un message qui nomme le fichier et la clé, par exemple :

```text
2026-10-15T08:15:00+02:00 configuration invalide : /home/xavier/machincast/machincast.toml : clé audio.sortei inconnue
```

Les chemins relatifs du fichier (sorties CSV, HTML et .pls) se comprennent depuis le répertoire du fichier de configuration.

## Sections et pages de l'interface

L'interface règle presque tout, dans **Fichier → Préférences de l'interface…** et **Fichier → Paramètres du service…** ; le reste se règle dans le fichier.

| Section | Ce qu'elle règle | Page de l'interface |
| --- | --- | --- |
| `[database]` | Les bases, leur socket, la [durée de péremption](#durée-de-péremption) | Paramètres du service, « Tâches », pour `retention` seulement |
| `[audio]` | La sortie, les cartes de l'antenne et de la pré-écoute, les entrées audio | Paramètres du service, « Audio » ; la carte de la pré-écoute, dans la page « Audio » des préférences |
| `[outputs]` | Les chemins des [sorties de la diffusion](#sorties-de-la-diffusion) | — |
| `[metadata]` | Le nom de la radio et le masquage par défaut | — (le nom, par [Machin prepare](commandes.md#prise-en-main-dune-installation--machin-prepare)) |
| `[player]` | Les [sockets](securite.md#les-sockets-de-machin-player) de Machin player | — |
| `[crossfades]` | Les fondus : durées, position, seuil de crête, granularité | Paramètres du service, « Ajustements de sonores » ; la granularité, « Précision des réglages » des préférences, « Interface » |
| `[silences]` | Le seuil de la [détection de silence](indexation.md#détection-de-silence) | Paramètres du service, « Ajustements de sonores » |
| `[dead_air]` | Le blanc dans un sonore, et le blanc entendu à l'antenne | Paramètres du service, « Audio » |
| `[interface]` | L'onglet Antenne (voyant de saturation, décompte), l'instance unique, l'icône, le document et le lien de l'équipe, les lignes chargées ; le [cache des formes d'onde](#cache-des-formes-donde), dans le fichier seulement | Préférences, « Interface » ; le voyant de saturation, « Audio » |
| `[blank_cards]` | Les [fiches vierges](#fiches-vierges) | Préférences, « Réglages par défaut » |
| `[grid]` | Le [premier jour de la semaine](#premier-jour-de-la-semaine) et le début d'un jour | Paramètres du service, « Préférences locales » |
| `[service]` | La [langue des services](#langue-des-services) | Paramètres du service, « Préférences locales » |
| `[schedule]` | L'heure de la [tâche quotidienne](commandes.md#tâches-régulières--machin-tasks) | Paramètres du service, « Tâches » |
| `[backup]` | Le répertoire des [sauvegardes](commandes.md#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db) | Paramètres du service, « Tâches » |
| `[intranet]` | Le [serveur intranet](commandes.md#serveur-intranet--machin-webserver) ; l'adresse d'écoute et le certificat, qui ne servent qu'avec le service, et la durée d'une session, dans le fichier seulement ; `system_nginx`, pour [passer par le nginx du poste](commandes.md#quel-nginx-répond) | Paramètres du service, « Intranet » |
| `[plugins]` | Les [plugins](#plugins) activés, et leurs réglages | Paramètres du service, « Plugins », et le menu **Plugins** |
| `[parameters]` | La clé des secrets, et les [paramètres](#paramètres-des-plugins-et-leurs-secrets) à importer en base | — |

## Cache des formes d'onde

L'interface garde sur le disque les formes d'onde déjà décodées ([#945](https://github.com/dascritch/machincast/issues/945)), pour montrer aussitôt la frise d'un sonore : dans `$XDG_CACHE_HOME/machincast/waveforms`, `~/.cache/machincast/waveforms` par défaut.
`interface.waveform_cache` en fixe la taille, 200 Mo par défaut ; `0` le supprime.
Il laisse toujours 10 % d'espace libre sur son disque : en dessous, il efface ses entrées les moins récemment lues, puis n'écrit plus, et les fichiers se décodent à chaque fois.
**Maintenance → Espace disque…** dit s'il écrit encore ([#947](https://github.com/dascritch/machincast/issues/947)).
Il s'efface sans risque : il se refait à l'usage.

## Les fichiers sonores ne sont jamais modifiés

MachinCast ne fait que **lire** les fichiers sonores ([#96](https://github.com/dascritch/machincast/issues/96)). Aucun de ses programmes ne les supprime, ne les renomme, ne les déplace, ne les remplace ni n'y écrit, quoi qu'il arrive à leur entrée dans la base :

- un sonore passé à l'état `introuvable`, `désactivé`, `expiré` ou `erroné` garde son fichier tel quel ;
- un sonore dont l'emplacement, l'artiste ou le titre change garde son fichier tel quel ;
- un sonore supprimé de la base, depuis [sa fiche](../utilisateur/listes.md#supprimer-un-élément), garde son fichier : s'il est encore dans le répertoire d'une banque, la prochaine indexation l'enregistre de nouveau, comme un nouveau sonore à l'état `aperçu`, puis `actif` une fois vérifié.

Supprimer un fichier sonore du disque reste une décision humaine, prise hors de MachinCast.

Pour la même raison, une sortie ne peut pas être placée sur un fichier sonore. La configuration refuse un chemin de `outputs.csv`, `outputs.pls`, `outputs.html` ou `player.state_socket` qui se termine par l'extension d'un fichier sonore (`.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac`, `.wav`, `.aiff`, `.aif`, en majuscules comme en minuscules), avec le code de sortie 2 :

```text
2026-10-15T08:15:00+02:00 configuration invalide : /home/xavier/machincast/machincast.toml : clé outputs.csv : « musique/airplay.mp3 » porte l'extension d'un fichier sonore, et MachinCast n'écrit jamais dans un fichier sonore
```

Si une sortie devait malgré tout tomber sur un tel chemin, elle n'est pas écrite : elle est signalée dans le log par l'alerte `sortie inaccessible`, qui mentionne `fichier sonore protégé`, et la diffusion continue. De même, la socket d'état n'est alors pas ouverte : l'alerte `socket d'état indisponible` est notée, et la diffusion continue sans elle. Les fichiers d'une simulation finissent toujours par `.csv`, `.pls` ou `.html` : quel que soit leur nom, ils ne remplacent jamais un fichier sonore.

## Sorties de la diffusion

`Machin player` publie ce qu'il diffuse sur plusieurs sorties ([#19](https://github.com/dascritch/machincast/issues/19)), aux chemins de la section `[outputs]` de la configuration, compris depuis le répertoire du fichier de configuration (par défaut, le dossier `sorties` du répertoire de MachinCast, créé au besoin) :

| Sortie | Pour qui | Contenu |
| --- | --- | --- |
| Sortie standard | équipe | Une ligne `à l'antenne : artiste – titre (événement)` à chaque passage, et une ligne à chaque début ou fin d'événement ou de séquence, comme dans le log : `début d'événement : « Journal », émission, de 20:00 à 20:30` ([#153](https://github.com/dascritch/machincast/issues/153)). |
| Sortie d'erreur | équipe | Les alertes et incidents du log, et les erreurs du programme. |
| CSV (`outputs.csv`) | équipe | Un fichier par jour, nommé avec sa date : `airplay.csv` donne `airplay-2026-10-15.csv`. Une ligne par passage terminé : début, fin, durée, artiste, titre, emplacement, événement, séquence, banque, sans incident (`oui` ou `non`). Séparateur `;`, s'ouvre directement dans LibreOffice ou Excel. Jamais réécrit. |
| Playlist `.pls` (`outputs.pls`) | équipe | Les 100 derniers fichiers joués, streams compris, du plus ancien au plus récent : pour réécouter ce qui est passé. |
| Page HTML (`outputs.html`) | public | Le sonore à l'antenne et les 20 précédents, avec l'heure. Page statique, à publier sur le site de la radio ; elle se recharge toute seule toutes les 30 secondes et ne montre jamais l'emplacement d'un fichier. |

**Masquage de l'artiste et du titre.** Sur la page publique seulement, l'artiste et le titre d'un passage peuvent être masqués. Le choix se fait à cinq niveaux : l'événement, puis la séquence qui a fait jouer le sonore ([#99](https://github.com/dascritch/machincast/issues/99)), puis la banque qui l'a fourni, puis le sonore, puis `metadata.hide` dans la configuration. C'est le premier niveau renseigné qui décide : un événement qui dit « afficher » l'emporte sur un sonore qui dit « masquer ». Masqués, l'artiste et le titre laissent la place au premier nom public renseigné, dans le même ordre : celui de l'événement, puis de la séquence, puis de la banque ; s'il n'y en a aucun, à `metadata.public_text`. Les autres sorties disent toujours tout.

Une sortie impossible à écrire (dossier sans droit d'écriture, disque plein) est signalée une fois dans le log par l'alerte `sortie inaccessible`, avec le chemin et l'erreur. La diffusion continue.

## Fiches vierges

La section `[blank_cards]` ([#667](https://github.com/dascritch/machincast/issues/667)) donne ce dont part une nouvelle fiche ; l'interface la règle aussi, **Fichier → Préférences de l'interface…**, page **Réglages par défaut**.
Une nouvelle fiche d'événement, de séquence, de banque ou de stream en prend les valeurs ; une fiche déjà enregistrée, ou une copie, garde les siennes.
Un nouveau fichier que trouve `Machin indexer` prend celles d'un sonore : `sound_silence_detection`, `sound_start_crossfade` et `sound_end_crossfade`.
Une nouvelle banque a par défaut 2 secondes de durée minimale des sonores : un sonore plus court est souvent un fichier raté.
Une valeur inconnue, ou une durée négative, est refusée (code 2) ; `machincast.exemple.toml` donne chaque clé.

## Réglages de l'interface, par compte

L'interface garde, pour chaque compte, la disposition des colonnes de chacun de ses tableaux : leur ordre, les colonnes cachées, les largeurs et la hauteur choisies ([#207](https://github.com/dascritch/machincast/issues/207), [Colonnes des tableaux](../utilisateur/listes.md#colonnes-des-tableaux)). Ce n'est pas un réglage du poste : il n'est pas dans `machincast.toml`, mais dans `~/.config/machincast/vues.ini` (ou `$XDG_CONFIG_HOME/machincast/vues.ini`), une section par tableau, comme `[liste-sonores]` ou `[fiche-banque-sonores]`. Supprimer ce fichier rend à tous les tableaux du compte leur disposition d'origine ; « Rétablir les colonnes », dans l'interface, le fait pour un seul.

## Fichiers créés par MachinCast

MachinCast tient la liste des fichiers qu'il a créés ([#652](https://github.com/dascritch/machincast/issues/652)) : `fichiers-machincast.txt`, à côté du fichier de configuration, un chemin complet par ligne, dans l'ordre alphabétique. Ce sont **les seuls fichiers qu'il modifie, remplace ou efface**, et ceux à **sauvegarder pour reprendre l'activité** sur un autre poste, avec une sauvegarde de la base :

- la configuration et les réglages : `machincast.toml`, les réglages des vues de chaque compte (`vues.ini`), les unités, règles et fragments qu'installe `./install.sh --service` dans `/etc` et `/usr/share/polkit-1`, le raccourci de l'interface, celui de son démarrage à la connexion et son icône, les réglages des cartes son toujours éveillées ;
- les données : les sorties de `Machin player` (le CSV de chaque jour, la playlist `.pls`, la page HTML), les fichiers de `Machin player --simulation`, les rapports de l'audit complet, les exports de l'interface (airplay, tableaux, simulation), les sauvegardes de la base de `Machin backup-db` et `Machin maintenance-db`, le document « Votre installation », et **les certificats et clés de l'intranet**, ceux que désignent `intranet.certificate` et `intranet.key` comme ceux que génère `Machin webserver` (dans `/var/lib/machincast-webserver` avec le service, que la sauvegarde lit en administrateur).

N'y sont pas : les logs (`/var/log/machincast`), les fichiers d'exécution (sockets, PID, rapports de plantage, fichiers temporaires, fichiers de l'onglet Simulation), l'environnement virtuel et le dépôt.

**Un fichier qui existe hors de la liste n'est jamais touché**, même s'il porte le nom qu'attend MachinCast : une sortie posée sur un document de la radio, un export qui tomberait sur un fichier existant. L'écriture est refusée avec le message :

```text
/home/xavier/machincast/sorties/airplay.html : pas créé par MachinCast, il n'est pas dans /home/xavier/machincast/fichiers-machincast.txt : MachinCast n'y touche pas
```

Pour une sortie de `Machin player`, c'est l'alerte `sortie inaccessible`, et la diffusion continue ; pour un export de l'interface, la barre d'état le dit ; pour `install.sh`, l'installation s'arrête en nommant le fichier. Des réglages des vues hors de la liste restent tels quels : les tableaux se règlent alors le temps de la session, et le journal le dit une fois. Pour que MachinCast reprenne un tel fichier, le déplacer, ou ajouter son chemin complet à la liste.

À la mise à jour, `install.sh` ajoute à la liste les fichiers qu'une version d'avant la liste avait créés, s'ils existent, et les énumère : ceux que la configuration désigne, ceux qu'il installe. Avec le service de diffusion, la liste appartient au compte de MachinCast et au groupe `machincast`, en `0660` : le service y inscrit ses sorties. Le serveur intranet, sous son propre compte, ne peut que la lire : `./install.sh --service` y inscrit d'avance le certificat et la clé qu'il génère.

## Plugins

Un plugin ajoute une fonction à MachinCast ([#348](https://github.com/dascritch/machincast/issues/348)) : c'est un répertoire de `plugins/`, dans le répertoire de MachinCast.
Il s'active dans la section `[plugins]`, et ses réglages, s'il en a, vont dans sa propre section ([#585](https://github.com/dascritch/machincast/issues/585)) :

```toml
[plugins]
enabled = ["cartwall"]

[plugins.cartwall]
# Les réglages du plugin, que décrit son README.md.
```

Sans éditer le fichier, l'onglet « Plugins » des « Paramètres du service… » (menu « Fichier ») liste chaque plugin, avec son nom et sa version ; déplié, sa description, un lien vers sa documentation, son icône et des captures de ce qu'il ajoute à l'interface, et, s'il ne peut pas être activé, pourquoi, par exemple sa table qui manque tant que son `install.sh` n'a pas été lancé ; sa case l'active ou le désactive, dans `[plugins] enabled`, sans toucher aux réglages des plugins ([#587](https://github.com/dascritch/machincast/issues/587)).
Le menu « Plugins » de la fenêtre principale ouvre la fenêtre de chaque plugin activé : son nom, sa version, sa description et les réglages qu'il apporte. Un plugin y signale ce qui demande d'agir dans sa fenêtre, après son nom, avec l'icône d'avertissement : « Push… — implant PHP à regénérer : site », par exemple ([#781](https://github.com/dascritch/machincast/issues/781)).
Un plugin dit « virtuel » n'apporte pas de code : il offre ou masque une fonction de MachinCast, pour simplifier l'interface ([#374](https://github.com/dascritch/machincast/issues/374)). Il est désactivé tant que vous ne le cochez pas.
L'intranet et son API ne s'ouvrent au réseau qu'avec les leurs, « API » et « Espace web », même allumés ([#999](https://github.com/dascritch/machincast/issues/999)).
Cocher un plugin coche aussi ceux qu'il demande, et en décocher un décoche ceux qui le demandent ([#374](https://github.com/dascritch/machincast/issues/374)).
L'activation vaut au démarrage de chaque programme : relancer la diffusion, l'indexation, l'interface et le serveur intranet.
À la validation des « Paramètres du service… », l'intranet allumé se relance de lui-même si un plugin qui le concerne est coché ou décoché ([#999](https://github.com/dascritch/machincast/issues/999)).
Chaque programme ne charge que les plugins qui le concernent, et seulement s'ils sont activables : une version de MachinCast qui leur convient, les plugins qu'ils demandent, leurs bibliothèques, leurs programmes et leurs tables.
Un plugin écarté l'est dans le journal du programme (`Machin logs` pour la diffusion), avec ses raisons, par exemple `plugin « cartwall » pas chargé : le programme « ffmpeg » manque` ; le programme démarre quand même.
Un nom de plugin mal écrit, ou donné deux fois, refuse la configuration (code 2).

Les tables d'un plugin ne sont créées que par son `install.sh`, après une sauvegarde de la base ([#586](https://github.com/dascritch/machincast/issues/586)), toutes préfixées de son nom et de `__` (`cartwall__buttons`) : à la validation des « Paramètres du service… », chaque plugin qu'ils activent lance son `install.sh` ([#587](https://github.com/dascritch/machincast/issues/587)) ; la barre d'état dit la fin, ou l'échec et sa raison.
`./install.sh`, celui de MachinCast, relance aussi l'`install.sh` de chaque plugin activé, après la base et ses rôles, pour ses mises à jour ; `./install.sh --simulation` lui transmet `--simulation`.
À la main, `plugins/cartwall/install.sh` crée ses tables, après une sauvegarde de la base, `--simulation` dit ce qu'il ferait, `--remove` les retire, toujours après une sauvegarde ; désactiver un plugin ne retire pas ses tables.
Tant que ses tables ne sont pas créées, chaque programme l'écarte, et son journal dit comment l'installer.
Chaque programme le vérifie sous son seul rôle, en lisant les migrations appliquées ([#759](https://github.com/dascritch/machincast/issues/759)) : sous le service de diffusion, Machin cast charge ainsi un plugin qui a des tables, comme « color_the_shows » pour la grille que pousse « push ».
Une base d'avant MachinCast 0.9.4 reçoit ce droit de lecture à `./install.sh` ou à `Machin maintenance-db` ; jusque-là, le journal du service dit `plugin « color_the_shows » pas chargé : ses tables ne peuvent pas être vérifiées : …`.
Ni l'un ni l'autre ne touche aux tables de MachinCast ni aux fichiers sonores.
`Machin maintenance-db` ne touche pas aux tables des plugins.

## Paramètres des plugins, et leurs secrets

Certains plugins, comme « push » et ses destinations, gardent leurs réglages en base, dans la table `parameters`, leurs secrets (mot de passe, jeton, clé d'API) chiffrés ([#123](https://github.com/dascritch/machincast/issues/123)).
La clé qui les chiffre est `parameters.key`, 32 caractères au moins, dans `machincast.toml`, jamais en base : `./install.sh` en écrit une, au hasard, quand elle manque ; sans elle, l'interface refuse d'enregistrer un secret, en le disant.
Une clé trop courte refuse la configuration (code 2).

Pour déployer un poste sans saisir les secrets à la main, par Ansible par exemple, `machincast.toml` peut donner les paramètres, chacun dans sa section `[parameters.<portée>.<nom>]`, ses secrets dans sa sous-section `secret` :

```toml
[parameters]
key = "…"

[parameters.push_destination.rds]
url = "https://rds.example/push/{filename}"
authentication = "bearer"

[parameters.push_destination.rds.secret]
token = "…"
```

L'étape « Paramètres » de `./install.sh` (`.venv/bin/python -m machincast.installation parameters --config machincast.toml`) les écrit en base de production, puis retire chaque secret du fichier, remplacé par un commentaire, `# token : enregistré chiffré en base le 2026-12-01, retiré de ce fichier` ; les autres lignes et les commentaires restent.
À chaque installation, et à chaque démarrage de Machin player et de Machin interface, un paramètre du fichier se relit s'il est absent de la base, ou si le fichier a été modifié après sa dernière modification en base : ses réglages en clair remplacent ceux de la base, ses secrets s'y ajoutent, et les secrets déjà importés restent en base.
Un canal réglé dans l'interface après la dernière modification du fichier garde donc ses réglages.
Le service de diffusion, sous son propre compte, ne peut pas toujours réécrire le fichier : il importe alors les secrets sans les retirer, et son journal dit de lancer `./install.sh`, qui les retire.
Sans clé, au démarrage, seuls les réglages en clair se relisent, et le journal le dit.
Un échec, base injoignable ou clé qui ne déchiffre pas les secrets déjà en base, arrête l'installation (code 1), sans toucher le fichier.
Voir aussi [Sécurité, secrets des plugins](securite.md#secrets-des-plugins).

## Durée de péremption

`database.retention` ([#268](https://github.com/dascritch/machincast/issues/268)) est la durée, en jours entiers, 1 au moins, après laquelle [`Machin purge`](commandes.md#purge-de-la-base--machin-purge) efface de la base les passages de l'airplay, les lignes du log, et les éléments supprimés ou dont le fichier a disparu. 60 jours par défaut ; un nombre décimal, un texte ou 0 sont refusés (code 2). L'interface la règle aussi, **Fichier → Paramètres du service…**, page **Tâches**, qui l'écrit dans la section `[database]`, et la fiche d'un élément supprimé donne le jour où il sera effacé.

```toml
[database]
retention = 90
```

## Premier jour de la semaine

`grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762)) dit quand commence la semaine, pour tous les programmes : les calendriers de l'interface, l'ordre des jours dans la fiche d'un événement et dans les listes, l'agenda de l'intranet, et les documents que publient les plugins, comme la grille du plugin push ou le planning du plugin calendrier.
`"system"`, par défaut, prend celui de la locale du poste (`LC_TIME`), et le lundi pour la locale `C` ou `POSIX`, celle d'un service lancé sans locale ; `"monday"` ou `"sunday"` l'imposent. Une autre valeur est refusée (code 2).
L'interface le règle aussi, **Fichier → Paramètres du service…**, page **Préférences locales**, qui l'écrit dans la section `[grid]` : l'interface le prend aussitôt, Machin player et Machin webserver à leur prochain démarrage.
Les semaines paires et impaires du plugin des émissions en alternance restent celles de la norme ISO 8601, qui commencent le lundi, quel que soit ce réglage : il ne déplace aucun passage.

```toml
[grid]
first_day = "sunday"
```

`grid.day_start` ([#787](https://github.com/dascritch/machincast/issues/787)) dit à quelle heure commence un jour du calendrier affiché, dans l'interface et la page `/calendar` de l'intranet : `0` (minuit, par défaut), `2`, `4` ou `6` ; une autre valeur est refusée (code 2).
Un jour va alors de cette heure à la même heure le lendemain : une nuit de programmation se lit d'un seul tenant, avec la soirée qui la précède.
Ce n'est qu'un réglage d'affichage : une émission calée le lundi à 2 h, quand un jour commence à 4 h, commence bien le lundi à 2 h, et se dessine dans la colonne du dimanche. La grille, la diffusion, l'API et les documents des plugins n'en dépendent pas.
L'interface le règle aussi, page **Préférences locales** des paramètres du service, sous le premier jour de la semaine : elle le prend aussitôt, Machin webserver à son prochain démarrage.

```toml
[grid]
day_start = 4
```

## Langue des services

`service.language` ([#855](https://github.com/dascritch/machincast/issues/855)) dit dans quelle langue parlent `Machin player` et `Machin webserver` : leurs journaux, leurs messages et le nom que leurs flux portent dans PipeWire.
Un service tourne sous un compte dont la session n'est pas toujours dans la langue de la radio ; cette clé évite de la changer.
`"system"`, par défaut, garde la langue de la session qui lance le service ; `"en"` ou `"fr"` l'imposent, sans toucher à la langue du poste ni à celle de l'interface.
Une autre valeur est refusée (code 2).
Le service la prend à son prochain démarrage : il se relance une fois de lui-même dans cette langue.
L'interface la règle aussi, **Fichier → Paramètres du service…**, page **Préférences locales**, qui l'écrit dans la section `[service]` et redémarre la diffusion.

```toml
[service]
language = "fr"
```

## Droits de chaque programme dans la base

Chaque programme agit dans la base avec ses propres droits : le compte qui le lance n'a accès à rien par lui-même, et le programme endosse son rôle PostgreSQL dès la connexion. Un programme ne peut donc pas faire plus que ce qui suit, même lancé par un compte qui a tous les rôles.

| Programme | Rôle PostgreSQL | Ce qu'il peut faire |
| --- | --- | --- |
| `Machin player` | `machincast_player` | Lire la programmation, séquences comprises, les migrations appliquées, et les paramètres des plugins, et y relire, à son démarrage, ceux de `machincast.toml` ; passer un sonore `programmé` à `actif`, et un sonore `actif` à `expiré` ; ajouter des lignes à l'airplay et au log, sans jamais les modifier ni les supprimer. |
| `Machin cast` | `machincast_cast` | Lire les sonores, les banques, les séquences, les événements, les sessions sautées, l'airplay, les migrations appliquées et les paramètres des plugins ; tenir dans les paramètres l'état de ses envois, sans rien en supprimer ; ajouter des lignes au log, sans le lire. Il ne change rien à la programmation, à l'airplay ni à l'état d'un sonore. |
| `Machin indexer` | `machincast_indexer` | Lire les banques et leurs répertoires ; ajouter et mettre à jour des sonores, les ranger dans les banques, et en retirer ceux qui sortent de leurs durées ; noter la fin du parcours de chaque répertoire. Il ne supprime aucun sonore, et n'ajoute au log que ses démarrages et ses fins ([Démarrages et fins dans le log](commandes.md#démarrages-et-fins-dans-le-log)). |
| `Machin interface` | `machincast_interface` | Tout modifier dans les sonores, les banques, les séquences et les événements ; lire l'airplay et le log, sans les modifier ; gérer les comptes de l'intranet ([#537](https://github.com/dascritch/machincast/issues/537)), leur application d'authentification, et oublier leurs navigateurs connus ([#601](https://github.com/dascritch/machincast/issues/601)) ; régler les paramètres des plugins ([#123](https://github.com/dascritch/machincast/issues/123)). |
| Serveur intranet | `machincast_webserver` | Lire les comptes de l'intranet, sans les modifier ([#537](https://github.com/dascritch/machincast/issues/537)) ; ouvrir, valider et fermer leurs sessions ([#539](https://github.com/dascritch/machincast/issues/539)) ; retenir leurs navigateurs connus, sans les oublier ([#601](https://github.com/dascritch/machincast/issues/601)) ; lire la programmation, l'airplay et le log pour l'API, sans rien en écrire ([#540](https://github.com/dascritch/machincast/issues/540)). |

`Machin maintenance-db`, `Machin backup-db`, `Machin restore-db` et `Machin purge` n'endossent aucun rôle : ils agissent en propriétaire de la base, ce qu'est le compte de MachinCast. Seule la purge efface des lignes de l'airplay et du log.

Le détail, table par table, est dans la [spécification, § 3.2](../spec/3-base-de-donnees.md#32-rôles-et-droits). Ajouter un autre compte est décrit dans [INSTALL.md](../../../INSTALL.fr.md#ajouter-un-autre-compte).

## Comptes de l'intranet

L'intranet et son API ([#524](https://github.com/dascritch/machincast/issues/524)) ne laissent entrer que les comptes créés dans l'onglet **API** de l'interface, qu'ouvre **Affichage → Ouvrir l'onglet API** ([#537](https://github.com/dascritch/machincast/issues/537)).
L'[aide de l'onglet](../utilisateur/aide/api.md) décrit chacun de ses éléments.

- **➕ Nouveau compte…** demande un nom, un mot de passe, sa confirmation et un rôle.
	Le nom se tape dans l'adresse de l'intranet, `https://nom@adresse` : lettres sans accent, chiffres, point, tiret et souligné.
	Le mot de passe a au moins 12 caractères.
- **Rôle** : `consulter` donne l'intranet et l'API en lecture ; `actions API` donne la même chose, et les actions des plugins, comme les boutons du [cartouchier](../../../plugins/cartwall/doc/cartouchier.md).
- **Changer le mot de passe…**, **Désactiver** (puis **Réactiver**) et **❌ Supprimer…** agissent sur le compte choisi.
	Un compte désactivé ou supprimé ne se connecte plus.
- Il n'y a pas de récupération de mot de passe : un mot de passe oublié se change ici.
- MachinCast ne garde jamais un mot de passe, seulement son empreinte scrypt salée : même la base ne permet pas de le retrouver.
- Les comptes ne servent qu'une fois le serveur intranet allumé ([#538](https://github.com/dascritch/machincast/issues/538)) et le plugin « API » activé ([#999](https://github.com/dascritch/machincast/issues/999)) : voir [Serveur intranet](commandes.md#serveur-intranet--machin-webserver).
