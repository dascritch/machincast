# Sécurité du service et comptes applicatifs

[Guide d'administration](README.md) › Sécurité

*[English version](../../en/administration/securite.md)*

- [Principe : un compte par usage](#principe--un-compte-par-usage)
- [Les comptes du poste](#les-comptes-du-poste)
- [Les rôles dans la base](#les-rôles-dans-la-base)
- [Les sockets de Machin player](#les-sockets-de-machin-player)
- [Réservé au réseau de la radio, jamais à Internet](#réservé-au-réseau-de-la-radio-jamais-à-internet)
- [HTTPS seulement sur le réseau, même par une simple adresse IP](#https-seulement-sur-le-réseau-même-par-une-simple-adresse-ip)
- [Le serveur intranet, exposé au réseau](#le-serveur-intranet-exposé-au-réseau)
- [Ce qui demande un administrateur](#ce-qui-demande-un-administrateur)
- [Secrets des plugins](#secrets-des-plugins)
- [Les fichiers sonores](#les-fichiers-sonores)
- [Mode test, sans le service](#mode-test-sans-le-service)
- [Limites connues](#limites-connues)

## Principe : un compte par usage

MachinCast ne fait tourner aucun programme avec plus de droits qu'il ne lui en faut. Chaque programme a son compte système, et chaque compte n'endosse dans la base que le rôle de son programme. Une erreur ou une faille dans un programme ne donne donc que ce que ce programme peut déjà faire.

C'est ce que met en place `./install.sh --service`, sur un poste dédié à l'antenne ([#381](https://github.com/dascritch/machincast/issues/381), [#549](https://github.com/dascritch/machincast/issues/549)). Sans le service, sur un poste d'essai, tout tourne sous le compte qui lance les programmes : voir [Mode test](#mode-test-sans-le-service).

## Les comptes du poste

| Compte | Ce qu'il fait tourner | Ses groupes | Il lit | Il écrit |
| --- | --- | --- | --- | --- |
| **Le compte de MachinCast**, celui qui l'installe | L'interface, Machin indexer, les tâches régulières (purge, indexation, audit), la maintenance de la base | `machincast`, `systemd-journal` | Le dépôt, les banques, les logs du service | Ses fichiers de configuration, les sauvegardes ; il est propriétaire des bases de production et de test |
| **`machincast`**, le service de diffusion | Machin player, son PipeWire et son WirePlumber | `machincast` | Le dépôt, `/home/machincast`, les banques dont `Machin grant-read` lui a donné la lecture | `/run/machincast`, `/var/log/machincast`, `/var/lib/machincast` |
| **`machincast-webserver`**, le serveur intranet | Machin webserver | `machincast-webserver` seulement | Le dépôt et `machincast.toml`, la base au rôle `machincast_webserver`, sa socket de Machin player | `/var/lib/machincast-webserver`, son journal, la socket que joint nginx, et rien d'autre |
| **`machincast-nginx`**, devant le serveur intranet | nginx, qui répond seul au réseau, ou ce qui confie l'intranet au nginx du poste | `machincast-nginx` seulement | Le dépôt et `machincast.toml`, la socket de Machin webserver ; rien dans la base | `/var/lib/machincast-nginx`, le certificat et sa clé, et rien d'autre |

- `machincast`, `machincast-webserver` et `machincast-nginx` sont des comptes système, sans mot de passe ni shell : personne ne s'y connecte.
- Le compte de MachinCast rejoint le groupe `machincast`, pour lire les logs du service, pré-écouter l'antenne et piloter Machin player depuis l'interface. Il rejoint aussi `systemd-journal`, pour lire le journal du service.
- **`machincast-webserver` n'est pas dans le groupe `machincast`.** Ce groupe donne le PipeWire du service, avec lequel on pourrait jouer du son à l'antenne sans passer par Machin player, ainsi que les logs, les rapports de crash et les sonores de `/home/machincast`. Le serveur intranet n'a besoin de rien de tout cela.
- **`machincast-nginx` a seul la clé du certificat** ([#1183](https://github.com/dascritch/machincast/issues/1183)) : un défaut de Machin webserver ne la donne pas. Il n'a aucun rôle dans la base, et n'atteint pas les sockets de Machin player.
- `./install.sh --remove-service` retire ces trois comptes système et leurs rôles dans la base.

## Les rôles dans la base

MachinCast ne se connecte à PostgreSQL que par la socket Unix, en authentification **peer** : le compte système est le rôle de connexion, sans mot de passe.

- Cinq **rôles de groupe**, sans connexion, un par programme : `machincast_player`, `machincast_cast`, `machincast_indexer`, `machincast_interface` et `machincast_webserver`. Leurs droits, table par table, sont dans [Droits de chaque programme dans la base](configuration.md#droits-de-chaque-programme-dans-la-base).
- Chaque compte peut **endosser** les rôles de ses programmes, **sans en hériter les droits** (`WITH INHERIT FALSE, SET TRUE`). Connecté, il n'a accès à rien ; chaque programme endosse son rôle dès la connexion.

| Compte | Rôles qu'il peut endosser |
| --- | --- |
| Le compte de MachinCast | Les quatre, et il est propriétaire des bases |
| `machincast` | `machincast_player` et `machincast_cast` seulement |
| `machincast-webserver` | `machincast_webserver` seulement |

**Pourquoi des comptes séparés, et pas seulement des rôles.** Endosser un rôle borne les requêtes d'un programme qui se comporte bien. Mais un programme détourné, qui exécuterait du code arbitraire, pourrait quitter ce rôle et retrouver tous les droits de son compte. Le compte de MachinCast, propriétaire des bases, ne fait donc jamais tourner le serveur exposé au réseau.

Le rôle `machincast_webserver` ne fait que lire, sauf les sessions de l'intranet, dont il ne modifie que les colonnes de la validation. Il ne peut pas accepter une connexion à la place du pupitre : seule l'interface le peut ([#547](https://github.com/dascritch/machincast/issues/547)).

## Les sockets de Machin player

Machin player publie son état et reçoit des demandes (couper l'antenne, interrompre, insérer, avancer l'événement suivant…) par deux sockets Unix, au même protocole.

| Socket | Répertoire, droits | Qui s'y connecte | Les demandes |
| --- | --- | --- | --- |
| `/run/machincast/lecture.sock`, la socket d'état | `2770`, groupe `machincast` ; la socket en `0660` | Machin player, l'interface du compte de MachinCast | Sans compte : une demande qui nomme un compte de l'API est ignorée |
| `/run/machincast-webserver/intranet.sock`, la socket de l'intranet | `2750`, au compte `machincast` et au groupe `machincast-webserver` ; la socket en `0660` | Le seul serveur intranet | Chaque demande nomme le compte de l'API qui la fait, obligatoire |

- Une socket ne sépare pas la lecture de l'écriture : qui peut s'y connecter peut aussi envoyer des demandes. C'est pourquoi le serveur intranet a sa socket à lui, plutôt qu'une place dans le groupe `machincast`.
- Machin player ne croit le compte d'une demande que sur la socket de l'intranet, où personne d'autre ne se connecte. Le serveur intranet le tient de la session de la personne connectée.
- Le log de la base dit, pour chaque action d'antenne demandée, d'où elle vient (`interface` ou `intranet`) et quel compte de l'API l'a faite. Le nom du compte reste, même une fois le compte supprimé.
- Le journal de Machin webserver note chaque demande identifiée au player : le compte, l'identifiant, la commande et l'issue (`done`, `refused` ou `unknown`), sans donnée sensible ([#1173](https://github.com/dascritch/machincast/issues/1173), [#1174](https://github.com/dascritch/machincast/issues/1174)). Machin player garde en mémoire la réponse par `(compte, identifiant)` pendant une minute : renvoyer la même demande d'ici là ne la rejoue pas.

## Réservé au réseau de la radio, jamais à Internet

**MachinCast ne doit jamais être joignable directement depuis Internet.** Le poste de diffusion fait l'antenne : il se protège comme une régie, pas comme un serveur web.

- **Aucune redirection de port** vers le poste depuis la box ou le routeur de la radio, ni vers le port de l'intranet (8443 par défaut), ni vers un autre.
- **Pour travailler à distance, passer par le VPN de la radio** : on rejoint d'abord son réseau, puis l'intranet, comme depuis un poste de la radio.
- **Limiter l'écoute au réseau de la radio** : nginx, devant Machin webserver, écoute par défaut sur toutes les adresses du poste (`intranet.address`, `0.0.0.0`). Sur un poste qui a plusieurs cartes réseau, ou une adresse publique, `intranet.address` se règle sur l'adresse du réseau de la radio. Un pare-feu du poste peut aussi n'accepter le port de l'intranet que de ce réseau, par exemple `sudo ufw allow from 192.168.1.0/24 to any port 8443 proto tcp`.
- **PostgreSQL n'écoute pas pour MachinCast** : tous ses programmes s'y connectent par la socket Unix du poste. Rien n'oblige la base à écouter le réseau.

**Le nombre d'utilisateurs est limité, par conception.** L'intranet et son API servent l'équipe de la radio, pas un public :

- chaque compte se crée à la main, dans l'onglet **API** de l'interface, au pupitre ; il n'y a ni inscription, ni récupération de mot de passe ;
- chaque connexion s'accepte à la main, au pupitre, et un compte n'a que deux connexions en attente à la fois ;
- chaque action d'antenne demandée depuis l'intranet est consignée avec le compte qui l'a faite.

Il se gère donc comme les clés du studio : quelques comptes nominatifs, un par personne, jamais partagés, désactivés quand la personne quitte l'équipe. Pour un public, une page de la radio publie le titre en cours (la sortie HTML et `.pls` de Machin player) ; elle ne passe pas par l'intranet.

## HTTPS seulement sur le réseau, même par une simple adresse IP

**Tout ce que l'intranet envoie ou reçoit sur le réseau est chiffré, en HTTPS, sans exception** ([#538](https://github.com/dascritch/machincast/issues/538)) : les pages, l'API, la connexion, ses cookies et ses jetons.

- **Aucun port en clair sur le réseau.** Lancé par son service, Machin webserver n'ouvre aucun port : nginx répond pour lui, et n'écoute qu'en TLS ([#1183](https://github.com/dascritch/machincast/issues/1183)) ; une requête en HTTP clair sur ce port ne reçoit aucune réponse HTTP. Il n'y a pas non plus de redirection du clair vers le chiffré, qui laisserait passer la première requête en clair.
- **En clair, pour le poste seulement.** Lancé sans son service, pour un essai, Machin webserver répond en HTTP ([#1183](https://github.com/dascritch/machincast/issues/1183)), mais seulement à `localhost`, `127.0.0.1` et `[::1]` : rien ne sort du poste, et aucun autre poste ne peut s'y connecter. Il refuse aussi, 403, une requête qui nomme un autre hôte : un site malveillant dont le nom mènerait à `127.0.0.1` ne lit pas l'intranet par le navigateur du poste.
- **Même par une simple adresse IP.** Un réseau de radio n'a souvent ni nom de domaine interne ni autorité de certification. Sans certificat donné, MachinCast en génère un, au nom du poste et de **chacune de ses adresses IP** : `https://10.0.0.12:8443/` est chiffré comme le serait un nom.
- **Le premier contact se vérifie.** Ce certificat est auto-signé : le navigateur avertit à la première connexion. On compare alors l'empreinte qu'il affiche à celle que donne `journalctl -u machincast-nginx` au démarrage (`intranet sur https://10.0.0.12:8443/, certificat 9B:21:…`), puis on l'accepte. Un certificat de l'autorité de certification de la radio, donné par `intranet.certificate` et `intranet.key`, évite cet avertissement ; le compte `machincast-nginx` doit pouvoir lire les deux fichiers.
- **Le navigateur ne revient jamais en clair.** Chaque réponse le lui demande (`Strict-Transport-Security`), et le cookie de session ne part que sur une connexion chiffrée (`Secure`).
- **Pour un script qui appelle l'API**, on lui donne le certificat à croire (par exemple `curl --cacert cert.pem`), plutôt que de désactiver la vérification (`curl -k`), qui l'exposerait à une interception.

Pourquoi même sur le réseau de la radio : un Wi-Fi de locaux associatifs, un poste invité ou un appareil compromis suffisent à lire ce qui passe en clair. Le mot de passe, le code donné au pupitre et le jeton de session ne passent donc jamais en clair, quel que soit le réseau.

## Le serveur intranet, exposé au réseau

L'intranet est la seule partie de MachinCast qui réponde au réseau. Il est **éteint par défaut**, et s'allume dans **Fichier → Paramètres du service…**, page **Intranet** ([Serveur intranet](commandes.md#serveur-intranet--machin-webserver)).

**Les plugins** ([#999](https://github.com/dascritch/machincast/issues/999)) : allumé, il ne démarre pas sans le plugin **API**, à cocher dans la page **Plugins** des mêmes paramètres, et n'ouvre alors que la connexion et l'API ; ses pages demandent aussi le plugin **Espace web**. Rien d'autre ne les ouvre, ni un compte existant, ni une connexion passée. Décocher un de ces plugins relance le serveur, qui ferme aussitôt ce qu'il ouvrait.

**Un vrai serveur web devant** ([#1183](https://github.com/dascritch/machincast/issues/1183)) : nginx, `machincast-nginx.service`, reçoit chaque requête, et la passe à Machin webserver par une socket Unix, `/run/machincast-web/webserver.sock`, que seuls leurs deux comptes ouvrent. Il ferme une connexion trop lente, refuse un corps de plus de 64 Kio, et donne à Machin webserver l'adresse, l'hôte et le protocole qu'il a vus, jamais ce que le client dit de lui-même. L'unité de Machin webserver, elle, n'a plus aucun réseau, pas même celui du poste. C'est un nginx à part : sa configuration s'écrit à chaque démarrage d'après `machincast.toml`, et un nginx ou un Apache du poste continue à côté, sur d'autres ports.

**Ou le nginx du poste**, au choix, s'il sert déjà d'autres sites ([Quel nginx répond](commandes.md#quel-nginx-répond)). L'intranet garde son port, son certificat et ses protections, mais deux choses changent : la clé du certificat est lue par ce nginx, et la socket de Machin webserver s'ouvre à tous les programmes du poste qui tournent sous `www-data`, souvent ceux des autres sites. Un site du poste détourné pourrait donc joindre l'intranet en se disant venu d'une autre adresse ; il lui faudrait encore un compte, et la validation au pupitre. Ne le choisir que si les autres sites du poste sont de confiance.

**Le transport** : HTTPS seulement ([ci-dessus](#https-seulement-sur-le-réseau-même-par-une-simple-adresse-ip)). Chaque réponse interdit aussi au navigateur d'afficher la page dans un cadre, de charger une ressource d'ailleurs ou de garder la page en cache, et un formulaire envoyé d'un autre site est refusé : l'intranet se fie d'abord à ce que le navigateur dit de la provenance du formulaire, qu'une page ne peut pas falsifier ([#571](https://github.com/dascritch/machincast/issues/571)).

**Les connexions**

- Seuls les comptes de l'onglet **API** se connectent. Les mots de passe ont au moins 12 caractères, et la base n'en garde que l'empreinte scrypt salée.
- Un nom inconnu, un compte désactivé ou un mot de passe faux reçoivent la même réponse, dans le même temps.
- **Chaque connexion se décide au pupitre** : le bandeau orange de l'interface dit qui demande à se connecter, d'où et avec quel navigateur. **Accepter** montre un code à 6 chiffres, à donner à la personne ; **Refuser** ferme la porte. Avant l'acceptation, aucun code n'est même essayé ([#547](https://github.com/dascritch/machincast/issues/547)).
- **Les paramètres du service demandent un administrateur** ([#603](https://github.com/dascritch/machincast/issues/603)) : avec le service installé, **Fichier → Paramètres du service…** demande, par polkit, le mot de passe d'un administrateur, celui du compte s'il l'est ; sans lui, la fenêtre s'ouvre en consultation. Le niveau sonore de l'antenne, la carte son ou l'intranet ne se changent donc pas par mégarde au studio.
- **Un navigateur validé est retenu** ([#601](https://github.com/dascritch/machincast/issues/601)) : la première connexion ne vaut qu'une fois par navigateur et par compte. L'onglet **API** compte les navigateurs connus de chaque compte et les oublie ; changer le mot de passe d'un compte, ou le désactiver, les oublie aussi.
- **Le second facteur se règle** ([#601](https://github.com/dascritch/machincast/issues/601)), page **Intranet**, **Second facteur**, pour chaque connexion, même d'un navigateur connu : **Aucun**, par défaut, le mot de passe suffit ; **Application d'authentification**, le code à 6 chiffres d'une application comme FreeOTP, Aegis ou Google Authenticator, dont la clé se règle dans l'onglet **API**, et n'est en base que chiffrée, par `parameters.key` de `machincast.toml` ([#1156](https://github.com/dascritch/machincast/issues/1156)) ; **Validation au pupitre**, à chaque connexion.
- **La première connexion se règle** ([#600](https://github.com/dascritch/machincast/issues/600)), page **Intranet** des paramètres du service, **Première connexion** : **Validation au pupitre, avec un code**, par défaut, la plus sûre ; **Validation au pupitre**, sans code, quand le studio reconnaît à coup sûr qui se connecte ; **Aucune validation**, pour un poste d'essai seulement. En production, le serveur intranet installé en service, **Aucune validation** est grisée, et Machin webserver demande de toute façon le pupitre et son code.
- Cinq codes faux d'une même adresse ou d'un même compte font attendre un quart d'heure, et un compte n'a que deux connexions en attente à la fois : un mot de passe volé ne suffit pas à forcer le code.
- Une session dure 12 heures par défaut. Changer le mot de passe d'un compte, ou le désactiver, met fin à toutes ses sessions, que sa réactivation ne fait pas revivre ([#548](https://github.com/dascritch/machincast/issues/548)).
- Le cookie de session n'est jamais envoyé en clair, ni lu par un script de la page, ni envoyé depuis un autre site ; la base n'en garde que l'empreinte.

**Le cloisonnement de l'unité** (`machincast-webserver.service`)

- Tout le système est en lecture seule, le dépôt et `machincast.toml` compris ; seuls son répertoire d'état, `/var/lib/machincast-webserver`, et son journal, `/var/log/machincast/Machin_webserver.log`, s'écrivent.
- Aucun répertoire personnel n'est visible, aucun périphérique, aucune capacité du noyau ; dans `/proc`, seuls ses propres processus, sans les réglages ni l'état du noyau ([#556](https://github.com/dascritch/machincast/issues/556)).
- Seules les sockets Unix, IP et netlink sont permises (netlink pour lire les adresses du poste), et seuls les appels système d'un service ordinaire, sans les appels privilégiés ; `capset` reste permis, que `ip` appelle pour lâcher ses capacités, même sans en avoir ([#556](https://github.com/dascritch/machincast/issues/556)) : il ne peut qu'en retirer.
- `systemd-analyze security machincast-webserver` mesure ce cloisonnement.

**Le journal** ([#578](https://github.com/dascritch/machincast/issues/578))

Ses messages vont dans le journal du système, `journalctl -u machincast-webserver`, et dans `/var/log/machincast/Machin_webserver.log`, qu'un analyseur de journal peut suivre.
`install.sh --service` prépare ce fichier au compte du serveur intranet et au groupe `machincast`, qui le lit ; logrotate le fait tourner avec les autres journaux.
Le compte du serveur intranet ne fait que traverser `/var/log/machincast` : il ne peut ni le lister, ni lire les journaux de Machin player et des autres programmes.

Chaque connexion, acceptée ou refusée, et chaque code de validation laissent une ligne, l'adresse du poste distant entre crochets en tête du message ; un refus est un `WARNING`.
Le mot de passe et le code n'y sont jamais ; le nom saisi y est coupé à 64 caractères, sans saut de ligne, et vient après l'adresse : il ne peut pas en faire passer une autre pour fautive.

```text
2026-11-21T18:52:01+01:00 WARNING [10.0.0.31] connexion à l'intranet refusée, compte « regie » : nom inconnu, compte désactivé ou mot de passe faux
2026-11-21T18:52:02+01:00 INFO [10.0.0.31] connexion à l'intranet de « regie », à valider au pupitre
2026-11-21T18:52:40+01:00 WARNING [10.0.0.31] code de validation faux, compte « regie »
2026-11-21T18:53:05+01:00 INFO [10.0.0.31] connexion à l'intranet de « regie » validée au pupitre
```

Par exemple, pour que **fail2ban** bloque une adresse après cinq refus en un quart d'heure, comme l'intranet lui-même, mais pour une heure et sur tous les ports, un filtre `/etc/fail2ban/filter.d/machincast-webserver.conf` :

```ini
[Definition]
failregex = ^\s*WARNING \[<HOST>\]
ignoreregex =
```

et une prison `/etc/fail2ban/jail.d/machincast-webserver.conf`, le port étant celui de `intranet.port` :

```ini
[machincast-webserver]
enabled  = true
port     = 8443
logpath  = /var/log/machincast/Machin_webserver.log
maxretry = 5
findtime = 15m
bantime  = 1h
```

`fail2ban-regex /var/log/machincast/Machin_webserver.log /etc/fail2ban/filter.d/machincast-webserver.conf` vérifie le filtre sur le journal.
L'adresse est en tête du message dans toutes les langues de MachinCast : le filtre ne dépend pas de celle du poste.
Après `install.sh --remove-service`, les journaux restent ; le droit de traverser `/var/log/machincast` qu'avait le compte du serveur intranet part avec `sudo rm -r /var/log/machincast`.

## Ce qui demande un administrateur

- **Installer ou retirer le service**, `./install.sh --service` ou `--remove-service`, demande `sudo` : comptes, unités, règles et fragments du système. install.sh se lance avec son propre compte, et ne demande `sudo` que pour ces étapes.
- **Démarrer, arrêter ou redémarrer** le service de diffusion ou le serveur intranet depuis l'interface : la règle polkit le permet au seul compte de MachinCast, avec le mot de passe d'un administrateur. Elle ne permet rien d'autre, ni sur une autre unité.
	Un compte administrateur (groupe `sudo`) donne son propre mot de passe, gardé quelques minutes ; un autre compte, celui d'un administrateur ([#558](https://github.com/dascritch/machincast/issues/558)).
	Sans fenêtre de mot de passe sur le bureau, par exemple dans une session `ssh -X`, il se demande dans une fenêtre de terminal qu'ouvre l'interface ; sans terminal, l'interface donne la commande `sudo systemctl …` à lancer.
- **Éteindre, redémarrer ou mettre en veille le poste** demande le mot de passe d'un administrateur, à tout compte ; les touches d'alimentation, le capot et Ctrl+Alt+Suppr en console sont ignorés ([#448](https://github.com/dascritch/machincast/issues/448)).

## Secrets des plugins

([#123](https://github.com/dascritch/machincast/issues/123))

Les réglages des plugins qui parlent à d'autres services, comme les destinations du plugin « push », sont dans la table `parameters` de la base : leurs réglages en clair, et leurs secrets (mot de passe, jeton, clé d'API) chiffrés par pgcrypto, en AES-256 (`pgp_sym_encrypt`).

- **La clé est dans `machincast.toml`**, `parameters.key`, jamais en base : une sauvegarde de la base (`Machin backup-db`, `pg_dump`) ne donne pas les secrets sans elle. `./install.sh` en écrit une au hasard, de 64 caractères, quand elle manque.
	La garder avec la configuration, à part de la sauvegarde de la base, et ne jamais la partager : sans elle, les secrets en base ne se lisent plus, et sont à saisir de nouveau.
- **La clé passe à PostgreSQL** avec chaque lecture ou écriture d'un secret, par la socket Unix du poste. Ne pas activer la journalisation des requêtes et de leurs paramètres (`log_statement = 'all'`, `log_parameter_max_length`) sur le serveur PostgreSQL : la clé y apparaîtrait.
- **Seuls Machin player, Machin cast et Machin interface lisent la table** (rôles `machincast_player`, `machincast_cast` et `machincast_interface`) ; l'interface l'écrit, et Machin player n'y écrit, à son démarrage, que les paramètres de `machincast.toml`, sans en supprimer ; Machin cast n'y tient que l'état de ses envois. Le serveur intranet et l'indexation n'y ont pas accès.
- **L'interface ne réaffiche pas un secret** : un champ laissé vide garde le secret enregistré. Seul l'œil du mot de passe d'un feed, ou d'une destination du plugin « streaming », le montre, après le mot de passe de la session du poste ; il n'est déchiffré qu'à ce moment.
- **Les secrets des envois de « push » ne se déchiffrent que dans Machin cast**, au moment d'un envoi ou d'un essai, et pour la seule destination concernée ([#1153](https://github.com/dascritch/machincast/issues/1153)). L'interface sait qu'un secret est enregistré, sans en recevoir la valeur.
- **Les mots de passe des relais de « streaming »** servent à Machin cast, pour la diffusion et pour les tests que commande l'interface ([#1157](https://github.com/dascritch/machincast/issues/1157)).
- **L'adresse d'une destination est en clair en base**, avec tous ses réglages : un mot de passe n'y est pas accepté. L'adresse d'un webhook qui contient une clé (`https://service.example/hook/…`) reste lisible dans une sauvegarde de la base : préférer un jeton, quand le service le permet.
- **L'implant PHP** du plugin « php_implant », un mode d'envoi de « push » ([#665](https://github.com/dascritch/machincast/issues/665)), posé sur un site, n'accepte que les envois signés de la clé privée Ed25519 de sa destination, gardée chiffrée en base, avec son jeton, à moins de 5 minutes de son horloge, et n'écrit que dans son répertoire, des fichiers aux noms `\w{4,16}` et aux extensions `xml`, `json`, `html`, `svg`, `csv`, `jpg` et `ics`. Un envoi intercepté peut être rejoué pendant ces 5 minutes : il ne redépose que le même document. Servir le site en HTTPS, pour que le jeton ne passe pas en clair.
- **Les autres modes d'envoi** de « push » ([#1152](https://github.com/dascritch/machincast/issues/1152)) gardent leurs mots de passe, clés et jetons chiffrés en base, avec les secrets de leur destination. En SFTP, rien n'est envoyé à un serveur dont l'empreinte n'est pas enregistrée ; par e-mail, à un serveur dont le certificat n'est pas valide. Pour les réseaux sociaux, donner un mot de passe d'application ou un jeton, jamais le mot de passe du compte : il se retire sans toucher au compte. La passerelle de Signal ne demande aucun mot de passe : la garder sur `127.0.0.1`.
- **Déploiement par Ansible** : le rôle Ansible écrit `machincast.toml` avec les secrets, dans les sous-sections `[parameters.<portée>.<nom>.secret]`, puis lance `./install.sh`. L'étape « Paramètres » les chiffre en base, puis les retire du fichier, chacun remplacé par un commentaire daté (`# password : enregistré chiffré en base le 2026-12-01, retiré de ce fichier`).
	Un nouvel import, à l'installation ou au démarrage de Machin player et de Machin interface, reprend un paramètre du fichier modifié après sa ligne en base, et garde les secrets déjà en base ; pour changer un secret, le rôle Ansible le réécrit dans le fichier, et relance `./install.sh`, ou redémarre le service.
	Le service de diffusion, sous le compte `machincast`, ne peut pas toujours réécrire le fichier : il chiffre alors les secrets en base sans les en retirer, et son journal dit de lancer `./install.sh`.
	Ansible qui compare le fichier à son modèle le verra changer après chaque installation : lui faire ignorer ces sous-sections, ou ne pas rejouer la tâche une fois les secrets importés.

## Les fichiers sonores

- **MachinCast n'écrit, ne renomme, ne déplace, ne remplace ni ne supprime jamais un fichier sonore**, ni un répertoire de banque : supprimer un sonore ou une banque ne retire que son entrée en base ([#96](https://github.com/dascritch/machincast/issues/96)). Voir [Les fichiers sonores ne sont jamais modifiés](configuration.md#les-fichiers-sonores-ne-sont-jamais-modifiés).
- La seule exception est le déplacement des sonores hors d'un répertoire personnel, accepté explicitement à `./install.sh --service`.
- `Machin grant-read` donne au seul compte `machincast` la lecture des banques, par des ACL, sans changer le propriétaire ni les droits du groupe. Il refuse de toucher aux droits d'un répertoire personnel ou d'une arborescence du système (`/etc`, `/usr`, `/media`, `/mnt`…) ([#381](https://github.com/dascritch/machincast/issues/381)).
- Le serveur intranet ne lit aucun fichier sonore : son API ne donne que ce qui est en base.

## Mode test, sans le service

Sans `./install.sh --service`, sur un poste d'essai, tous les programmes tournent sous le compte qui les lance. La page **Intranet** des paramètres le rappelle.

| | Avec le service | En mode test |
| --- | --- | --- |
| Machin player | Sous `machincast`, avec son PipeWire | Sous ton compte, dans un terminal |
| Machin webserver | Sous `machincast-webserver`, unité cloisonnée | Sous ton compte, dans un terminal, sans cloisonnement |
| L'intranet répond | Au réseau de la radio, en HTTPS seulement | À ce poste seulement, en HTTP |
| Rôles dans la base | Un par compte | Ton compte endosse chacun d'eux, mais il est aussi propriétaire des bases |
| Sockets de Machin player | Dans `/run/machincast` et `/run/machincast-webserver`, à leurs groupes | Dans `$XDG_RUNTIME_DIR/machincast`, privées à ton compte |
| Messages | Journal du système, et `/var/log/machincast` pour Machin player et Machin webserver | Le terminal, et `/var/log/machincast` si ton compte peut y écrire |

Le protocole des sockets est le même : le compte de l'API reste obligatoire sur la socket de l'intranet, et le log dit d'où vient chaque action. Le mode test sert à essayer MachinCast et l'intranet : **il n'ouvre pas le poste au réseau de la radio**.

## Limites connues

- Le certificat auto-signé se refait quand une adresse du poste change, en DHCP : chaque navigateur doit alors l'accepter de nouveau, en comparant son empreinte. Un certificat donné par l'autorité de certification de la radio (`intranet.certificate` et `intranet.key`) l'évite.
- Les constats de la relecture de sécurité qui restent à corriger sont suivis dans [#546](https://github.com/dascritch/machincast/issues/546).
