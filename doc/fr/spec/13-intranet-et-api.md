# 13. Intranet et API

MachinCast fonctionne hors ligne ; un serveur intranet et son API s'ouvrent à la demande ([#524](https://github.com/dascritch/machincast/issues/524)), découpé en tickets enfants.

## 13.1 Serveur HTTPS

`Machin_webserver` ([#538](https://github.com/dascritch/machincast/issues/538), `machincast.webserver`) sert une application ASGI, sans framework (`machincast.webserver.app`), par Hypercorn, dépendance d'exécution.

- **Éteint par défaut**, pour d'évidentes raisons de sécurité : tant que `intranet.enabled` n'est pas vrai, il refuse de démarrer, code 4 (`DISABLED_CODE`), qui n'est pas celui d'une configuration invalide, 2.
- **Fermé sans ses plugins** ([#999](https://github.com/dascritch/machincast/issues/999)) : même allumé, il refuse de démarrer, code 4 aussi, si aucun plugin n'active la fonction « api », et son journal dit quels plugins activer.
	nginx, devant lui, refuse de même (`webserver.process.refusal`) : le port ne reste pas ouvert sans rien derrière.
	Avec « api » seul, il ouvre la connexion, ses fichiers statiques et l'API ; « web_space » y ajoute les pages ([§ 14.21](14-plugins/14.21-api.md), [§ 14.22](14-plugins/14.22-web-space.md)).
	Un plugin de Machin webserver coché ou décoché, l'intranet allumé, relance le serveur (`preferences.intranet_changed`) : il ne charge ses plugins qu'à son démarrage, et un plugin décoché y resterait ouvert.
	Avec le code 4, que ses réglages lui font rendre, l'alerte de l'interface ne promet pas qu'il démarrera avec le poste.
- **Sur le réseau, nginx seulement** ([#1183](https://github.com/dascritch/machincast/issues/1183)) : lancé par son service, `Machin webserver --service`, il n'ouvre aucun port, et ne répond qu'à nginx, par la socket Unix `/run/machincast-web/webserver.sock` (`service.WEB_RUNTIME`), que tmpfiles.d prépare en `2750`, au compte `machincast-webserver` et au groupe `machincast-nginx` ; la socket est en `0770`.
	L'adresse du client, l'hôte et le protocole sont ceux que nginx donne (`ProxyFixMiddleware` d'Hypercorn), jamais ceux que le client dit de lui-même ; sans le service, ces en-têtes ne comptent pas.
- **nginx** (`machincast.webserver.nginx`) : l'unité `machincast-nginx.service` lance ce module, sous le compte `machincast-nginx`, qui choisit le certificat, écrit la configuration de nginx d'après la section `[intranet]` dans son répertoire d'exécution, `/run/machincast-nginx`, puis laisse sa place à `/usr/sbin/nginx`, dans le même processus.
	**HTTPS seulement**, même par une simple adresse IP de sous-réseau : une connexion en clair n'obtient aucune réponse HTTP (444), et aucune redirection.
	TLS 1.2 et 1.3, un corps de 64 Kio au plus (413), 10 secondes pour envoyer ses en-têtes ou son corps, 502 tant que Machin webserver ne répond pas.
	Ses codes de sortie : 4, l'intranet éteint ; 3, le nginx du poste, choisi, ne le sert pas ; 1, un certificat illisible ou un port déjà pris ; 127, nginx absent.
	C'est un nginx à part : un nginx ou un Apache du poste continue à côté.
- **Le nginx du poste** (`machincast.webserver.system_nginx`, `intranet.system_nginx`), au choix : la même unité écrit alors, au lieu d'une configuration entière, le seul site de l'intranet, le même (`nginx.server`), dans `/run/machincast-nginx/site.conf`.
	`/etc/nginx/conf.d/machincast.conf`, le seul fichier de MachinCast dans la configuration de ce nginx, qu'installe `install.sh --service`, inclut `/run/machincast-nginx/site*.conf` : rien, tant qu'il n'est pas choisi.
	L'unité lui fait relire sa configuration (`systemctl reload nginx.service`), seule action que la règle polkit permette au compte `machincast-nginx`, sans mot de passe ; elle ne le démarre, ne l'arrête ni ne le redémarre jamais.
	nginx ne dit qu'à son journal qu'un port lui a manqué : l'unité s'assure donc, pendant quelques secondes, que le port donne bien le certificat de l'intranet.
	Sinon, ou s'il refuse la configuration, elle retire le site, le lui fait relire, et s'arrête au code 3, sans que systemd la relance.
	Elle reste en marche tant que l'intranet est servi ; arrêtée, elle retire le site.
	Machin webserver ouvre alors sa socket dans `/run/machincast-web-system`, que tmpfiles.d prépare au groupe `www-data`, celui de ce nginx ; sinon, ce répertoire reste vide.
- **Sans le service, HTTP, pour le poste seulement** ([#1183](https://github.com/dascritch/machincast/issues/1183)) : lancé à la main, par l'interface ou par `Machin demo`, Machin webserver n'écoute que `127.0.0.1`, et `::1` sur un poste qui a l'IPv6 (`network.loopbacks`), sur `intranet.port` ; ni `intranet.address`, ni le certificat ne servent.
	Son journal donne l'adresse, `intranet sur http://localhost:8443/, pour ce poste seulement`.
	Un script de test s'y connecte ainsi sans certificat ; les cookies gardent `Secure`, que les navigateurs acceptent en clair d'une adresse du poste lui-même.
- **En clair, seul le poste est servi** (`app.Request.allowed`) : une requête qui n'est pas en HTTPS et dont l'hôte n'est ni `localhost`, ni `127.0.0.1`, ni `[::1]`, est refusée, 403.
	Un site dont le nom mène à `127.0.0.1` ne lit donc pas l'intranet par le navigateur du poste.
- **En-têtes** : chaque réponse en HTTPS porte `Strict-Transport-Security`.
	Chaque réponse porte `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` (pas `no-referrer`, sous lequel le navigateur envoie « Origin: null » même vers l'intranet lui-même, [#571](https://github.com/dascritch/machincast/issues/571)), une `Content-Security-Policy` qui n'accepte que l'intranet lui-même, et `Cache-Control: no-store` ; l'en-tête `Server` ne dit que `nginx`, sans version, et rien sans le service.
	Un autre chemin donne 404, une autre méthode que GET et HEAD 405.
- **Certificat** (`machincast.webserver.certificate`), pour le réseau : un certificat donné, `intranet.certificate` et `intranet.key`, n'est jamais touché.
	Sans lui, le lancement de nginx en génère un auto-signé, par la commande `openssl` du système : clé EC P-256, lisible du seul compte, valable 825 jours, certificat de serveur (`CA:FALSE`, `serverAuth`), au nom du poste, de son nom de domaine interne s'il en a un, de `localhost`, et de chacune de ses adresses IP (`machincast.webserver.network`, par `ip -json address`, ou devinées sans iproute2).
	Il le refait quand il ne couvre plus une adresse du poste, après un changement d'adresse en DHCP, ou à moins de 30 jours de son expiration.
	Il le garde, avec sa clé, dans son répertoire d'état, `/var/lib/machincast-nginx`, que Machin webserver ne lit pas ; `install.sh --service` y déplace celui que `/var/lib/machincast-webserver` avait déjà (`confier_le_certificat_a_nginx`), que les navigateurs ont accepté.
	Son journal donne, au démarrage, l'adresse à donner et l'empreinte SHA-256 du certificat, à comparer à celle qu'affiche le navigateur à la première connexion.
- **Adresse à donner** (`network.to_give`), avec le service : celle d'écoute ; sur toutes les adresses, `0.0.0.0`, le nom de domaine interne du poste, s'il en a un, puis chacune de ses adresses IP, `https://10.0.0.12:8443/` par exemple.
- **Service** : `install.sh --service` installe et active l'unité `machincast-webserver.service` (`installation.intranet_unit`), sous son propre compte, `machincast-webserver`, hors du groupe du service de diffusion, qui n'endosse que le rôle `machincast_webserver` ([#549](https://github.com/dascritch/machincast/issues/549)) ; elle démarre avec le poste et s'arrête aussitôt tant que l'intranet est éteint, sans que systemd la relance (`SuccessExitStatus` et `RestartPreventExitStatus` 4).
	La règle polkit permet au compte de MachinCast de la démarrer, l'arrêter et la redémarrer, avec le mot de passe d'un administrateur, comme le service de diffusion ; `install.sh --remove-service` la retire.
- **Paramètres du service** ([#603](https://github.com/dascritch/machincast/issues/603)) : `install.sh --service` installe aussi la politique polkit de l'action `org.machincast.service-settings`, `/usr/share/polkit-1/actions/org.machincast.service-settings.policy` (`machincast.installation policy`), le seul répertoire où polkit lit les actions, sans toucher aux droits de l'arborescence : `auth_admin_keep` pour toute session ; la règle la donne au compte de MachinCast comme ses services, `auth_self_keep` pour un administrateur.
- **Révéler un secret** ([#797](https://github.com/dascritch/machincast/issues/797)) : la même politique déclare l'action `org.machincast.reveal-secret`, `auth_self` pour toute session, à chaque fois : l'œil du mot de passe d'une destination de stream, dans sa fiche (plugin `streaming`), la vérifie par `pkcheck` (`machincast.interface.administrator`), après une fenêtre qui explique que c'est le mot de passe de la session, pas celui du stream ; sans le service installé, le mot de passe se révèle sans rien demander.
	`install.sh --remove-service` la retire.
	Les deux unités sont durcies (`installation.CONFINED`) : tout le système en lecture seule (`ProtectSystem=strict`), le dépôt et `machincast.toml` compris, sauf leur répertoire d'état ; aucun répertoire personnel (`ProtectHome`) ; dans `/proc`, seuls leurs processus (`ProtectProc=invisible`, `ProcSubset=pid`, [#556](https://github.com/dascritch/machincast/issues/556)) ; aucune capacité ; les appels système d'un service (`SystemCallFilter=@system-service`), sans les appels privilégiés ni le réglage des ressources, sans mémoire à la fois écrite et exécutée.
	Celle de Machin webserver n'a aucun réseau, pas même celui du poste (`PrivateNetwork=yes`, seules les sockets Unix) : un plugin ne peut donc pas appeler un site depuis une page de l'intranet.
	Celle de nginx a les sockets Unix, IP et netlink (`ip address`, pour les adresses du poste que nomme le certificat), et `capset`, que `ip` appelle pour lâcher ses capacités ([#556](https://github.com/dascritch/machincast/issues/556)).
	Elle suit celle de Machin webserver, qui la demande (`Wants=`, `PartOf=`) : elle démarre, redémarre et s'arrête avec elle, et la règle polkit ne permet que la première.
	Ses messages vont dans le journal du système, `journalctl -u machincast-webserver`, et dans `/var/log/machincast/Machin_webserver.log` ([#578](https://github.com/dascritch/machincast/issues/578), `installation.INTRANET_LOG`), pour un analyseur de journal.
	tmpfiles.d le prépare, au compte `machincast-webserver` et au groupe `machincast`, en `0660`, et ne donne au compte que de traverser `/var/log/machincast` (ACL `u:machincast-webserver:--x`), sans le lister ni lire les autres journaux ; l'unité n'ouvre en écriture que ce fichier (`ReadWritePaths=-…`, et démarre sans lui) ; logrotate le fait tourner avec les autres.
	Un fichier de log déjà là, qui s'écrit, sert même dans un répertoire que l'exécutable ne peut pas écrire (`log._writable`).
- **Journal des connexions** (`machincast.webserver.portal`, [#578](https://github.com/dascritch/machincast/issues/578)) : chaque connexion, acceptée ou refusée, et chaque code de validation laissent une ligne, l'adresse du client entre crochets en tête du message, puis le nom saisi, jamais le mot de passe ni le code ; un refus en `WARNING`, le reste en `INFO`.
	`2026-11-21T18:52:01+01:00 WARNING [10.0.0.31] connexion à l'intranet refusée, compte « regie » : nom inconnu, compte désactivé ou mot de passe faux`.
	L'adresse vient avant tout ce que saisit le client, et chaque traduction la garde en tête : un analyseur la trouve à la même place dans toutes les langues.
	Le nom saisi est coupé à 64 caractères, et ses caractères de contrôle, sauts de ligne compris, remplacés par `�` (`portal.shown`) : il ne peut pas contrefaire une ligne.
	Elle lit l'état de Machin player sur la socket qu'il lui réserve ([§ 5.4](5-binaire-lecture.md#54-socket-détat)) ; sans le service, Machin webserver lit celle de son Machin player, à côté de sa socket d'état.
	Sans le service, `Machin webserver` se lance à la main, ou par la page « Intranet » ci-dessous ([#544](https://github.com/dascritch/machincast/issues/544)).
- **PID** (`machincast.webserver.process`) : tant qu'il sert, Machin webserver note son PID dans son répertoire d'état, `machincast-webserver.pid`, et l'efface en s'arrêtant.
	Un PID resté d'un arrêt brutal, ou repris par un programme qui n'est pas Machin webserver, ne compte pas ([#550](https://github.com/dascritch/machincast/issues/550)) : seul compte un processus du même compte, dont un argument est l'exécutable `Machin_webserver`, ou `-m machincast.webserver`, élément par élément de `/proc/<pid>/cmdline` et jamais par sous-chaîne, et qui a démarré avant l'écriture du fichier (`starttime` de `/proc/<pid>/stat`, à 2 secondes près).
- **`--keep-open`** : un arrêt sur une erreur garde le terminal ouvert sur sa raison, jusqu'à sa fermeture ; pour la fenêtre qu'ouvre l'interface.
- **Paramètres du service**, page « Intranet » (`preferences.ui`, `PreferencesWindow._show_intranet`) : « Allumer le serveur intranet », le port et le délai de validation, grisés serveur éteint, et les adresses à donner aux autres postes, pour l'intranet et son API : une liste à puces, chacune en lien, qui s'ouvre dans le navigateur (`preferences.address_list`, [#604](https://github.com/dascritch/machincast/issues/604)).
	Sans le service, elle ne donne que `http://localhost:<port>/`, « pour ce poste seulement » (`intranet_switch.reachable_at`, [#1183](https://github.com/dascritch/machincast/issues/1183)).
	« Passer par le nginx du poste, au lieu d'un nginx à lui » n'est montrée qu'avec le service ([#1183](https://github.com/dascritch/machincast/issues/1183)).
	« OK » écrit `enabled`, `port`, `validation` et `system_nginx` (`preferences._write_intranet` ; une section absente ne reçoit pas les valeurs par défaut) ; l'adresse d'écoute et le certificat restent ceux du fichier.
	Un réglage changé redémarre l'unité, ou l'arrête, l'intranet éteint (`machincast.interface.intranet_switch`) ; la barre d'état et une alerte (`dialogs.warn_intranet`) disent la réponse de systemctl s'il refuse, avec ce que devient le réglage enregistré : le serveur démarrera, ou non, avec le poste ([#558](https://github.com/dascritch/machincast/issues/558)).
	L'authentification se demande comme pour le service de diffusion ([§ 8.11](8-interface-graphique/8.11-menu.md)) : systemctl dans sa propre session, sinon dans une fenêtre de terminal, sinon une alerte donne la commande `sudo systemctl …` à lancer.
	Sous la case, la page dit l'état réel du serveur, « Serveur intranet : en marche. » ou « arrêté. » (`intranet_switch.running` : l'unité avec le service, le PID noté sans lui), quel que soit le réglage.
	systemctl réussit dès que Machin webserver est lancé : l'unité est suivie quelques secondes, comme celle de Machin player ([§ 8.11](8-interface-graphique/8.11-menu.md)), et celle de nginx avec elle (`intranet_switch.startup`) ; « Serveur intranet allumé » ne s'annonce, avec l'adresse, que si les deux tournent encore ; sinon, le nom de celle qui s'est arrêtée, son code de sortie, ce qu'il veut dire, et la fin de son journal ([#544](https://github.com/dascritch/machincast/issues/544)), dans la barre d'état et dans une alerte.
	Sans le service, un réglage changé arrête le Machin webserver qui tourne, par SIGTERM comme <kbd>Ctrl</kbd>+<kbd>C</kbd>, retrouvé par son PID ; puis, l'intranet allumé, le relance dans un terminal, comme la diffusion d'essai : `bin/Machin --config <configuration de l'interface> webserver --keep-open`.
	La barre d'état dit l'adresse à donner, ou qu'aucun terminal n'est trouvé, ou que Machin webserver tourne encore après 10 secondes.

## 13.2 Connexion validée au pupitre

([#539](https://github.com/dascritch/machincast/issues/539), `machincast.webserver.portal`, `machincast.webserver.sessions`, `machincast.webserver.sessions_repository`)

1. **Mire** (`GET /login`) : nom d'utilisateur et mot de passe, sans récupération de mot de passe.
	`POST /login` vérifie un compte actif ; un nom inconnu, un compte désactivé ou un mot de passe faux donnent la même réponse, 401, dans le même temps (une empreinte leurre est vérifiée pour un nom inconnu).
	Cinq échecs d'une même adresse en un quart d'heure la font attendre un quart d'heure, 429 (`portal.Throttle`, en mémoire).
	Cinq codes faux d'une même adresse, ou d'un même compte, font aussi attendre un quart d'heure, avant même que le mot de passe soit lu : la réponse ne dit pas s'il était bon ([#547](https://github.com/dascritch/machincast/issues/547), `Portal.codes`).
	Une connexion réussie efface les mots de passe refusés de l'adresse, mais pas ses codes faux : seule une session validée au pupitre les efface.
- **Navigateur connu** ([#601](https://github.com/dascritch/machincast/issues/601)) : une session devenue valide fait retenir son navigateur pour son compte, par le cookie `machincast_browser` (`Secure`, `HttpOnly`, `SameSite=Strict`, 400 jours), dont `api_browsers` ne garde que l'empreinte ; le cookie d'un autre compte ne compte pas.
	La première connexion, ci-dessous, ne vaut que pour un navigateur inconnu du compte ; un navigateur connu ne passe que le second facteur.
- **Second facteur** (`intranet.second_factor`, [#601](https://github.com/dascritch/machincast/issues/601)), réglé dans la page « Intranet », « Second facteur », pour chaque connexion, même d'un navigateur connu :
	`none`, par défaut, « Aucun » : un navigateur connu entre avec le mot de passe seul, et le journal le dit en `INFO` ;
	`desk`, « Validation au pupitre » : la session attend l'acceptation au pupitre, sans code, comme la première connexion `desk` ;
	`totp`, « Application d'authentification » : la session attend le code à 6 chiffres de l'application d'authentification du compte (`machincast.shared.totp`, RFC 6238 : HMAC-SHA1, pas de 30 secondes, un pas d'avance ou de retard accepté), après le pupitre pour une première connexion ; un code accepté ne sert pas deux fois au même compte (`Portal.used`) ; un code faux compte comme celui du pupitre ; un compte sans application d'authentification ne se connecte pas, 403.
	La clé se règle dans l'onglet « API » ([§ 8.15](8-interface-graphique/8.15-onglet-api.md)), montrée une seule fois avec son adresse `otpauth://totp/MachinCast <radio>:<compte>?secret=…&issuer=…`.
	Elle est chiffrée en base par `parameters.key` ([#1156](https://github.com/dascritch/machincast/issues/1156), `machincast.shared.sealed`) ; l'intranet ne la déchiffre que pour vérifier un code saisi (`sessions_postgres._totp_key`), et ne lit ailleurs que sa présence.
	Une clé `parameters.key` qui ne la déchiffre pas ne laisse entrer personne : chaque code est faux, et le journal dit pourquoi.
- **Sécurité de la première connexion** (`intranet.first_login`, [#600](https://github.com/dascritch/machincast/issues/600)), réglée dans la page « Intranet » des paramètres du service, « Première connexion » :
	`desk_code`, par défaut, « Validation au pupitre, avec un code », les étapes ci-dessous ;
	`desk`, « Validation au pupitre », la session à valider n'a pas de code : « Accepter », au pupitre, suffit, et la page `/validation`, qui se relit toutes les 5 secondes (`<meta http-equiv="refresh">`, la Content-Security-Policy n'acceptant aucun script dans la page), la rend valide et mène à l'accueil ; un code envoyé n'est pas lu ;
	`none`, « Aucune validation », des identifiants valides ouvrent aussitôt une session valide, et le journal le dit en `WARNING` (`SessionRepository.open_valid`).
	En production, le serveur intranet installé en service (`service.INTRANET_UNIT_FILE`), `none` est impossible : la page « Intranet » la grise, avec son infobulle, et Machin webserver, lancé ainsi, demande `desk_code`, et le dit à son journal (`__main__.guarded`).
	Changer ce réglage fait rallumer le serveur intranet.
2. **Session à valider** : des identifiants valides ouvrent une session `pending`, si le compte n'en a pas déjà deux (`sessions.MAXIMUM_PENDING`, 429 sinon ; se reconnecter du même navigateur remplace sa session d'avant), un jeton aléatoire de 32 octets dans le cookie `machincast_session` (`Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`), dont la base ne garde que l'empreinte SHA-256, et un code à 6 chiffres ; la réponse mène à `/validation`, qui dit qu'une action doit être faite au pupitre.
3. **Au pupitre** : l'interface relit toutes les 3 secondes les connexions à valider (`machincast.interface.remote_connections`) ; un bandeau orange, au-dessus des onglets, nomme le compte, l'adresse IP source, le navigateur et l'heure limite.
	« Accepter » montre le code à donner, en deux groupes de trois chiffres ([#547](https://github.com/dascritch/machincast/issues/547), `api_users.accept`) : le studio décide qui il laisse entrer avant de donner un code.
	« Refuser » rend la session invalide, acceptée ou non.
	Une session qui a déjà reçu des codes faux le dit, « 3 codes faux déjà saisis » : peut-être quelqu'un qui essaie de deviner.
	Le délai est `intranet.validation` minutes, 30 par défaut.
4. **Code** (`POST /validation`) : avant que le pupitre accepte la connexion, aucun code n'est essayé, pas même le bon, ni compté, 409 ; ensuite, le code exact, espaces ignorées, rend la session valide pour `intranet.session` heures, 12 par défaut, et mène à l'accueil ; un code faux le redemande, 400 ; au cinquième (`sessions.ATTEMPTS`), comme le délai passé, la session est invalide, 401, et il faut se reconnecter.
	Une adresse ou un compte qui a saisi cinq codes faux en un quart d'heure n'essaie plus aucun code, pas même le bon, avant un quart d'heure, 429 : un mot de passe volé ne suffit pas à forcer le code, qui demanderait des années à ce rythme.
5. **Session valide** : le même jeton sert l'intranet et l'API, en cookie ou en `Authorization: Bearer` (`portal.bearer`) ; un compte désactivé, ou dont le mot de passe change, perd toutes ses sessions, que sa réactivation ne fait pas revivre ([#548](https://github.com/dascritch/machincast/issues/548)).
	`POST /logout` rend la session invalide et efface le cookie.
- Un formulaire envoyé d'une autre origine est refusé, 403 (`Request.same_origin`, [#571](https://github.com/dascritch/machincast/issues/571)) : d'abord d'après `Sec-Fetch-Site`, que le navigateur pose et qu'aucun script ne peut falsifier, seul `same-origin` accepté ; sans lui, d'après `Origin`, d'un autre hôte ou `null` ; un corps de plus de 64 Kio, 413.
- Un en-tête répété se joint, par « , » (RFC 9110 § 5.3), et les en-têtes `Cookie` par « ; » : en HTTP/2, un client peut envoyer chaque cookie dans son propre en-tête, et un autre service du même poste partage les cookies de l'hôte ([#551](https://github.com/dascritch/machincast/issues/551)).
- Les heures sont celles de la base (`clock_timestamp()`) ; un délai passé se juge à la lecture, sans rien écrire : seules la connexion, la validation et le pupitre écrivent les sessions ([#553](https://github.com/dascritch/machincast/issues/553)).
- Le serveur lit la base de production au rôle `machincast_webserver`, une connexion par opération, hors de la boucle du serveur (`asyncio.to_thread`), par les ports `SessionRepository` (`machincast.webserver.sessions_repository`), `CatalogueRepository` (`machincast.webserver.catalogue_repository`) et `AntennaRepository` (`machincast.webserver.antenna_repository`, passages et incidents de l'antenne passée, proche d'`AirplayRepository`) ([#1177](https://github.com/dascritch/machincast/issues/1177)) ; `GridRepository` et le dépôt de chaque plugin restent distincts.

## 13.3 API REST v1

([#540](https://github.com/dascritch/machincast/issues/540), `machincast.webserver.api`)

Sous `/api/v1`, en GET seulement, pour une session valide, quel que soit le rôle du compte : son jeton en cookie, ou en `Authorization: Bearer`.
Sans session valide, 401, avec `WWW-Authenticate: Bearer` ; une autre méthode, 405 ; un chemin ou un élément inconnu, 404.
Les réponses sont en JSON, en UTF-8 (`api.dumps`) : dates en ISO 8601, durées en secondes, une erreur `{"error": "…"}`.

| Chemin | Réponse |
| --- | --- |
| `/api/v1/live` | L'antenne (`machincast.webserver.live`) : `time` ; `state` (`playing`, `dead_air` ou `stopped`) ; `public_text` ; `current`, le sonore en cours, et sa `position` ; `next`, les 5 suivants, prochain compris ; `previous`, les 5 derniers passages terminés, le plus récent en tête ; `events`, l'événement `previous`, `current` et `next`, avec `id`, `name`, `priority`, `start` et `end`, avec leur décalage horaire. |
| `/api/v1/calendar` | Le calendrier des jours `?from=<date>&to=<date>`, `to` exclu, la semaine en cours par défaut, 62 jours au plus ([§ 13.5](#135-calendrier-et-documentation)) : `from`, `to`, et `events`, les occurrences dans l'ordre de leur début. Avec `?format=html`, en HTML hCalendar. |
| `/api/v1/incidents` | `incidents` : les 100 derniers incidents du log, niveau `incident` seulement, avec le sonore, la banque et l'événement concernés, lus par `AntennaRepository.incidents` ([#1177](https://github.com/dascritch/machincast/issues/1177)). |
| `/api/v1/openapi.json` | Le schéma OpenAPI 3.1 de l'API, `MachinCast API`, de la version installée ([#602](https://github.com/dascritch/machincast/issues/602), `machincast.webserver.openapi`) : chaque chemin ci-dessous, ses paramètres et ses réponses ; puis les routes des plugins activés, chacune avec son plugin en étiquette (`tags`), le rôle qu'elle demande (`description` et `x-machincast-role`), et le résumé que le plugin lui donne (`Endpoint.summary`) ; le jeton en `Authorization: Bearer` ou dans le cookie de la session. La page « Documentation » de l'intranet y mène. |
| `/api/v1/events`, `/sequences`, `/banks`, `/sounds` | Une page de la liste, sans les éléments supprimés, par identifiant : `?after=<id>&limit=<n>` (100 par défaut, 1000 au plus) ; `next`, l'identifiant à passer en `after` pour la page suivante, ou `null` ; les éléments typés viennent de `CatalogueRepository` ([#1177](https://github.com/dascritch/machincast/issues/1177)). |
| `/api/v1/<liste>/<id>` | La fiche d'un élément, même supprimé, `deleted_at` renseigné ; ses `items` (événement, séquence) ou ses sonores (`items` d'une banque, et ses `directories`). |

- La liste et la fiche des sonores passent par des DTO propres à l'API (`machincast.webserver.api_dto`, [#1176](https://github.com/dascritch/machincast/issues/1176)) : `SoundSummaryDTO` pour la liste, `SoundCardDTO` pour la fiche, construits champ par champ depuis les objets du port catalogue.
- `location` reste dans les deux DTO : le chemin du fichier sur le poste de diffusion.
- La fiche d'un sonore laisse `properties` et les champs techniques d'indexation et d'audit (`indexed_at`, `checked_at`, `file_modified_at`, `file_size`, `detected_start`, `detected_end`, `silence_detection`, `audit_requested`, `audited_at`, `audit_threshold`).
- La liste et la fiche des banques, des séquences et des événements passent par leurs DTO (`BankSummaryDTO` et `BankCardDTO`, `SequenceSummaryDTO` et `SequenceCardDTO`, `EventSummaryDTO` et `EventCardDTO`), construits champ par champ depuis les objets du port catalogue.
- Les fiches de banque, de séquence et d'événement laissent `properties`.
- Une fiche de banque garde ses sonores (`items`) et ses répertoires (`directories`) ; une fiche de séquence ou d'événement garde ses `items` ; la fiche d'un événement garde `end_fallback_event_id` et `stream_fallback_event_id`, les identifiants de ses événements de secours.
- Les incidents passent par `IncidentDTO`, construit champ par champ depuis les objets du port de l'antenne passée ([#1176](https://github.com/dascritch/machincast/issues/1176)).
- L'antenne en direct passe par `LiveDTO` : le sonore en cours (`PlayingSoundDTO`), les suivants (`PlannedSoundDTO`), les derniers passages (`PastPlayDTO`) et les événements autour (`LiveEventDTO`) gardent chacun leurs champs, `location` compris.
- Le calendrier JSON passe par `CalendarEntryDTO` (avec `OnAirDTO` pour ses moments à l'antenne) : le HTML hCalendar de `/api/v1/calendar?format=html` garde le dict de `calendar.entries` pour ses gabarits.
- Le schéma OpenAPI se déduit des mêmes DTO (`schema_of`), clos par `additionalProperties: false` ; seuls les objets libres par nature (`music_metadata`, les `paths` du document lui-même) déclarent `additionalProperties: {}`.
- Un test compare le schéma servi au contrat v1 figé (`tests/intranet/api_v1_openapi.json`) et refuse toute évolution incompatible : chemin, opération, paramètre ou réponse retiré, champ retiré, type ou format changé, champ devenu requis, objet rouvert.
- Une évolution compatible (un champ ou un chemin ajouté) passe le test sans relever de `/api/v2`.
- Une route d'API de plugin déclare le schéma de chacune de ses réponses (`Endpoint.responses`, déduit d'un DTO du plugin par `machincast.webserver.extensions.dto_schema`, [#1176](https://github.com/dascritch/machincast/issues/1176)) : le cartouchier déclare ainsi ses réponses 200, 400, 404, 409 et 504.
- Une route de plugin sans schéma déclaré garde un schéma vide : le contrat figé de v1 ne couvre que les chemins du cœur, les plugins gardant la main sur leurs réponses.
- Les sonores en cours et à venir viennent de la socket d'état de Machin player ([§ 5.4](5-binaire-lecture.md#54-socket-détat)), que le compte de MachinCast lit ; sans Machin player, `state` vaut `stopped`, sans sonore.
- Les événements viennent de la grille (`shared.grid.plan`), sur la semaine d'avant et la semaine d'après : un événement avancé ou terminé à la main, que seul Machin player connaît, ne l'est pas ici ; une heure hors de cette période vaut `null`.
- Les sessions de rôle `consult` et `actions` lisent toutes l'API ; les actions viendront dans une version suivante.
- Un nouveau chemin de `/api/v1` garde les autres tels quels ; un changement de sens ou de forme ouvre `/api/v2`.

## 13.4 Gabarit « Machin webserver » et accueil en direct

([#541](https://github.com/dascritch/machincast/issues/541), `machincast.webserver.template`, `machincast.webserver.home`)

Chaque page de l'intranet, une fois connecté, a le même gabarit minimaliste : un bandeau avec le nom de la radio (`metadata.public_text`), « Machin webserver », l'état de la diffusion, les liens vers les pages de l'intranet, la page en cours marquée, le compte connecté et **Se déconnecter**.
Ses feuilles de style et son script sont servis par l'intranet lui-même, sous `/static/` : la Content-Security-Policy n'accepte aucune ressource d'ailleurs, ni style ou script dans la page.
Sous `/static/`, seuls les fichiers de `template.STATIC` sont servis ; tout autre chemin répond 404.
L'icône de l'intranet, `GET /favicon`, sans session, est celle de l'application, choisie dans l'interface (`interface.icon`), ou celle de MachinCast sans elle, ou si elle ne se lit pas ([#598](https://github.com/dascritch/machincast/issues/598)) ; chaque page la déclare.
Les décomptes des sonores, le temps restant du sonore en cours et l'attente du prochain, s'écrivent aussi grand que l'heure.

**Style** ([#727](https://github.com/dascritch/machincast/issues/727)) : les pages, la connexion et sa validation comprises, ressemblent à l'interface sous KDE : la navigation en onglets, un titre suivi d'un trait pour chaque partie, et les couleurs de Breeze, claires ou sombres selon le thème de l'appareil qui les montre.
- La structure des boutons, des champs, des menus et des tableaux vient de [Pure](https://github.com/pure-css/pure) 3.1.0, un framework CSS sous licence BSD : le fichier `pure-min.css` du paquet npm `purecss`, livré sans aucune modification avec sa licence, `PURE-LICENSE.txt`.
- `intranet.css` charge Pure dans une couche CSS à part (`@import … layer(pure)`) : une règle de MachinCast l'emporte toujours sur les siennes, quel que soit leur sélecteur.
	La feuille lui ajoute ce qu'il n'a pas : le thème sombre, un contour visible sur l'élément qui a le focus, et des boutons plus hauts sur un écran tactile.
- Les couleurs sont des variables, au début d'`intranet.css` : une page ou un plugin n'en écrit pas d'autre, sauf celle que l'utilisateur choisit, comme celle d'un bouton du cartouchier.
	Chaque couleur de texte a un contraste d'au moins 4,5 sur les fonds où elle s'écrit, dans les deux thèmes.
- La grille horaire a sa feuille, `grille.css`, que toutes les pages chargent, et que reprend un document autonome ([§ 13.5](#135-calendrier-et-documentation)).

**Gabarits** ([#597](https://github.com/dascritch/machincast/issues/597), `machincast.webserver.rendering`) : chaque page vient d'un gabarit Jinja2 de `machincast/webserver/templates/` : `page.html.jinja`, la page HTML ; `layout.html.jinja`, qui l'étend du bandeau (`banner.html.jinja`) ; puis `home.html.jinja` et l'antenne en direct (`live.html.jinja`), `calendar.html.jinja`, `documentation.html.jinja`, `login.html.jinja`, `validation.html.jinja`, `forbidden.html.jinja`.
- Un plugin chargé par Machin webserver surcharge un gabarit en fournissant, dans son `templates/`, un fichier du même nom ; le premier plugin, dans l'ordre de `[plugins] enabled`, l'emporte ; l'original reste joignable sous `machincast/<nom>`, pour l'étendre.
- L'échappement HTML est automatique ; une variable absente est une erreur (`StrictUndefined`).
- Les textes passent par `_()`, celui de MachinCast : `machincast.catalog` relève les `_("…")` des gabarits, comme ceux du code.
- La page et ses routes d'un plugin rendent ses gabarits, ou ceux de l'intranet, par `Tools.render`.
- La grille horaire du calendrier et sa liste hCalendar en viennent aussi ([#736](https://github.com/dascritch/machincast/issues/736)) : `hour_grid.html.jinja`, `hour_grid_document.html.jinja`, `hcalendar.html.jinja`, `vcalendar.html.jinja` et `metadata.html.jinja`.
- Les documents autonomes de MachinCast, hors de l'intranet, viennent de `machincast/templates/`, réglés de même (`machincast.templating`) : la page publique de la diffusion, la simulation, l'audit de l'indexation et l'export de l'onglet Airplay, qui étendent tous `document.html.jinja`.

L'accueil, `GET /`, titré « MachinCast - » et le nom de la radio, et non « Accueil » ([#598](https://github.com/dascritch/machincast/issues/598)), montre l'antenne en direct, dans cet ordre :

1. l'heure ;
2. le texte public en cours, à droite de l'heure, sur la même ligne, à la ligne sur un écran étroit ;
3. l'événement en cours : son nom, son début, sa fin et le temps restant ;
4. l'événement suivant : son nom, son début et sa fin ;
5. le sonore en cours : son nom, sa durée et le temps restant ;
6. le sonore suivant : son nom, sa durée et le temps avant son début ;
7. les derniers sonores diffusés, avec leur heure de début.

- L'événement en cours et le suivant sont côte à côte, le sonore en cours et le suivant aussi ; sur un écran étroit, l'un passe sous l'autre ([#579](https://github.com/dascritch/machincast/issues/579)).
- Durées et décomptes s'écrivent `HH:MM:SS`, sans les fractions de seconde, les heures au-delà de 24 comprises ; un décompte écoulé reste à `00:00:00`.
- L'heure et les décomptes s'écrivent dans la police des horloges, DSEG7 Classic en italique et en gras ([#732](https://github.com/dascritch/machincast/issues/732), `machincast.counter_font`), qu'une feuille à part, `/static/compteurs.css`, charge de `/static/DSEG7Classic-Italic.woff2` et `/static/DSEG7Classic-BoldItalic.woff2` ; un document exporté par un plugin, qui reprend `grille.css`, ne la cherche pas.
- Le serveur écrit la page telle qu'est l'antenne à son chargement, d'après les mêmes sources que `/api/v1/live` ; sans JavaScript, elle reste lisible.
- Le script relit `/api/v1/live` toutes les 5 secondes, et tient les décomptes, à la seconde, à l'heure du serveur ; une session devenue invalide le ramène à la mire.
- Les heures sont celles du poste de diffusion ; l'API les donne avec leur décalage horaire.
- Sans session, l'accueil mène à la mire ; une session à valider, à la page de validation.

## 13.5 Calendrier et documentation

([#542](https://github.com/dascritch/machincast/issues/542), `machincast.webserver.calendar`, `machincast.webserver.pages`)

Le calendrier vient de la grille (`shared.grid.plan`), comme celui de l'interface ([§ 8.2](8-interface-graphique/8.2-recherche-et-navigation.md)) : les occurrences des événements d'une période, passées comme à venir, même celles d'un événement supprimé d'avant sa suppression.
Il donne aussi les occurrences qu'un événement de priorité plus haute couvre, comme une émission sous un spécial.

- Chaque occurrence a `id`, `name`, `priority`, `start` et `end`, ses heures dessinées, et `on_air`, les moments où elle serait à l'antenne.
- `covered` : couverte entièrement par d'autres, `on_air` vide ; `skipped` : une session sautée, qui ne joue rien ; `deleted` : d'un événement supprimé ; `defined` : à l'horaire défini, ni un fil musical permanent, ni une occurrence sans fin, ni un secours ([#599](https://github.com/dascritch/machincast/issues/599)).
- `colour` : la couleur qu'un plugin donne à l'événement ou à sa priorité (`grid.event_colour`, [#635](https://github.com/dascritch/machincast/issues/635)), `#rrggbb`, ou `null` ; la grille la dessine par les attributs de ses blocs.
- En HTML hCalendar, chaque occurrence est un `vevent` (et `h-event`) : son nom en `summary`, ses heures en `dtstart` et `dtend`, sa priorité en `category`.
- La page `/calendar` montre une semaine en grille horaire, comme le calendrier de l'interface ([#580](https://github.com/dascritch/machincast/issues/580), `machincast.webserver.hour_grid`) : une colonne par jour, du premier jour de la semaine au dernier, lundi ou dimanche selon `grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762)), de 0 h à 24 h, ou de `grid.day_start` à la même heure le lendemain ([#787](https://github.com/dascritch/machincast/issues/787), `entries(…, day_start)`, `hour_grid.week(…, day_start)`), les heures à gauche, depuis ce début ; aujourd'hui en gras, l'heure actuelle d'un trait rouge, et la semaine d'aujourd'hui, ceux du jour du calendrier : à 2 h 30 un lundi, quand un jour commence à 4 h, c'est encore le dimanche.
	Un bloc garde ses heures, en hCalendar comme dans son infobulle ; l'API garde des jours de minuit à minuit.
  La grille montre 12 heures dans sa hauteur, défile, et s'ouvre à 07:00 ; le nom des jours reste en haut.
  Chaque jour est une section à lui, un seul `<svg>` de blocs placés en pourcentages de sa colonne ([#758](https://github.com/dascritch/machincast/issues/758)) : la feuille de style `grille.css`, sans script ni attribut style, les range côte à côte, et n'en montre qu'un sous 40 rem, aujourd'hui, ou le premier jour d'une semaine où il n'est pas.
  Une ancre de l'adresse, `#jour-3`, montre ce seul jour à toute largeur, avec ses liens « Jour précédent » et « Jour suivant » (l'ancre d'un autre jour, ou la semaine voisine au bord de la semaine, avec `#jour-7` ou `#jour-1`), et « Toute la semaine » ramène aux colonnes : tout cela se règle dans le navigateur, sans nouvelle requête.
  Chaque heure de chaque jour a son ancre, `#jour-3-heure-07`, qui montre ce jour et y fait défiler la grille ([#887](https://github.com/dascritch/machincast/issues/887)) ; chaque jour a sa frise des heures, que la feuille de style n'en montre qu'une quand les jours sont côte à côte.
  Sous 40 rem, deux liens au-dessus de la grille, « Aujourd'hui » (« Premier jour » dans une semaine sans aujourd'hui) et « Toute la semaine », ce dernier, `#semaine`, empilant les sept jours, chacun avec sa frise, son nom (lien vers son ancre) et sa bande de la journée entière, la page défilant.
  Les documents autonomes des plugins `calendar` et `push` gardent la semaine entière à l'impression ; à l'écran, ils ont le même `viewport` que l'intranet et basculent comme lui, un téléphone sans lui les dessinant à 980 px ([#889](https://github.com/dascritch/machincast/issues/889)).
  Dans la frise des heures, le milieu de chaque heure est sur sa ligne ; « 00:00 », au bord du haut, pend sous la sienne ([#717](https://github.com/dascritch/machincast/issues/717)).
  `?week=<un jour de la semaine>` choisit la semaine ; la page mène à la précédente, à celle d'aujourd'hui et à la suivante.
  Un bloc ne dit que son nom, ses mentions et ses détails ; `?details=1` y ajoute ses heures et sa priorité, que l'infobulle donne toujours, et la page mène de l'une à l'autre vue, « Montrer les heures et les priorités » ou « Cacher les heures et les priorités », les liens des semaines gardant ce choix ([#717](https://github.com/dascritch/machincast/issues/717)).
- La page montre l'**agenda** ([#599](https://github.com/dascritch/machincast/issues/599), `machincast.webserver.agenda`) : une seule couche, ce qui passera à l'antenne ; l'API, elle, garde le calendrier entier.
  Seules les occurrences à l'horaire défini (`defined`) y sont, sans session sautée ni événement supprimé, et seulement aux moments où elles sont à l'antenne : une émission qu'une spéciale remplace n'apparaît pas ; celle qu'une spéciale coupe apparaît avant et après elle, en deux blocs.
  Seul ce qui finit après maintenant y est : l'en cours et l'à venir.
  Chaque morceau est un bloc à ses heures, de la couleur de sa priorité, comme dans l'interface ; les morceaux ne se chevauchent jamais.
- L'agenda est un élément réutilisable : `agenda.items` et `agenda.week` donnent ses morceaux, `agenda.render` son HTML (`agenda.html.jinja`, une `<section class="agenda">` en grille horaire), que la page inclut ; un plugin le reprend à un autre usage, un export en PDF par exemple, par `Tools.agenda`.
  Le survol d'un bloc donne son nom, sa priorité, ses heures et ce qui en joue.
- La grille horaire se reprend hors de l'intranet, dans un document autonome ([#715](https://github.com/dascritch/machincast/issues/715), `hour_grid.document`) : le planning exporté du plugin « calendrier » ([§ 14.16](14-plugins/14.16-calendrier.md)) et la grille que pousse le plugin « push » ([§ 14.14](14-plugins/14.14-push.md)).
  Chaque session y est une `hour_grid.Exported` (son événement, son nom avec ses mentions, sa priorité, ses heures, sa couleur, annulée hachurée, et ses détails, les métadonnées, en HTML sous son nom, `hour_grid.metadata_html`, et l'adresse de sa page, `link`, dont son bloc entier est le lien, `<a class="lien" aria-label="<nom>">`, son cadre épaissi au survol et au focus, une valeur qui n'est pas une adresse `http://` ou `https://` ignorée, `hour_grid.web_address`, [#761](https://github.com/dascritch/machincast/issues/761)) ; `hour_grid.weeks` en fait les semaines, du premier jour de la semaine au dernier, sans jour en gras ni trait de l'heure actuelle, les jours commençant à `grid.day_start` ([#817](https://github.com/dascritch/machincast/issues/817)) ; `hour_grid.typical_week` en fait une semaine type, sans dates.
  Le document est sans script, sa feuille de style incluse (`hour_grid.stylesheet`) : celle de la grille, `grille.css`, puis `document.css`, qui n'est jamais servie, avec ses propres couleurs, neutres, pour un site ou pour le papier ; la journée entière, sans défilement ; à l'impression, une semaine par page, A4 à l'italienne.
- Un bloc coloré par un plugin écrit son nom en blanc (`texte-clair`) sur une couleur trop sombre : celle de l'antenne quand il y est en haut du bloc, sinon son fond estompé ([#715](https://github.com/dascritch/machincast/issues/715)).
- La grille est en SVG, sans script ni attribut `style`, que la Content-Security-Policy refuse : chaque bloc se place par les attributs de son SVG, et son texte reste en hCalendar.
  Le script ne fait que l'ouvrir à 07:00 ; sans lui, elle s'ouvre à 0 h.
- La page `/documentation` mène au guide de l'antenne et à cette spécification de l'intranet, à la version installée : celle du tag de la release, ou `main` (`interface.version.documentation`).
