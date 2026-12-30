# language: fr
Fonctionnalité: nginx devant l'intranet : HTTPS seulement, même sur une simple adresse IP, et son certificat
	En tant que responsable de l'antenne,
	je veux qu'un vrai serveur web, et lui seul, réponde au réseau de la radio,
	afin que l'application de l'intranet n'ait ni port ouvert, ni la clé du certificat.

	https://github.com/dascritch/machincast/issues/1183. Le service lance machincast.webserver.nginx sous son propre
	compte, machincast-nginx : il écrit la configuration de nginx d'après machincast.toml, choisit le certificat, puis
	laisse sa place à nginx. Sans certificat donné, il en génère un auto-signé, par openssl, au nom du poste et de chacune
	de ses adresses IP ; il le refait quand il ne couvre plus une adresse du poste.

	# ─── Certificat ────────────────────────────────────────

	Scénario: Sans certificat, nginx en reçoit un, généré, au nom du poste et de chacune de ses adresses
		Quand le certificat de l'intranet est assuré pour les noms « studio », « studio.radio.lan » et les adresses « 10.0.0.12 », « 127.0.0.1 »
		Alors un certificat a été généré
		Et le certificat nomme « DNS:studio », « DNS:studio.radio.lan », « IP Address:10.0.0.12 » et « IP Address:127.0.0.1 »
		Et le certificat est un certificat de serveur, auto-signé, valable 825 jours
		Et seule le compte peut lire la clé du certificat

	Scénario: Un certificat qui couvre encore le poste est gardé
		Quand le certificat de l'intranet est assuré pour les noms « studio » et les adresses « 10.0.0.12 », « 127.0.0.1 »
		Et le certificat de l'intranet est assuré pour les noms « studio » et les adresses « 10.0.0.12 », « 127.0.0.1 »
		Alors un seul certificat a été généré

	Scénario: Une nouvelle adresse du poste, en DHCP, fait refaire le certificat
		Quand le certificat de l'intranet est assuré pour les noms « studio » et les adresses « 10.0.0.12 », « 127.0.0.1 »
		Et le certificat de l'intranet est assuré pour les noms « studio » et les adresses « 10.0.0.31 », « 127.0.0.1 »
		Alors deux certificats ont été générés
		Et le certificat nomme « IP Address:10.0.0.31 »

	Scénario: Un certificat donné dans la configuration n'est jamais touché
		Étant donné un certificat donné dans la configuration de l'intranet
		Quand le certificat de nginx est choisi
		Alors il prend le certificat donné, sans en générer

	Scénario: L'adresse à donner est celle d'écoute, ou, sur toutes les adresses, le nom de domaine interne et chaque adresse du poste
		Étant donné le poste « studio.radio.lan », aux adresses « 10.0.0.12 » et « fd00::12 »
		Alors les adresses à donner pour « 0.0.0.0 », port 8443, sont « https://studio.radio.lan:8443/ », « https://10.0.0.12:8443/ » et « https://[fd00::12]:8443/ »
		Et les adresses à donner pour « 10.0.0.12 », port 9443, sont « https://10.0.0.12:9443/ »

	Scénario: Sans nom de domaine interne, même en DHCP, l'intranet se joint par l'adresse IP de sous-réseau
		Étant donné le poste « studio », aux adresses « 10.0.0.12 »
		Alors les adresses à donner pour « 0.0.0.0 », port 8443, sont « https://10.0.0.12:8443/ »

	# ─── Configuration de nginx ────────────────────────────

	Plan du scénario: nginx écoute l'adresse et le port réglés, en HTTPS seulement, et rien d'autre
		Quand la configuration de nginx est écrite pour l'adresse « <adresse> », port <port>
		Alors nginx n'écoute que « <écoute> »
		Et il passe tout à la socket de Machin webserver

		Exemples:
			| adresse   | port | écoute               |
			| 0.0.0.0   | 8443 | 0.0.0.0:8443 ssl     |
			| 10.0.0.12 | 9443 | 10.0.0.12:9443 ssl   |
			| fd00::12  | 8443 | [fd00::12]:8443 ssl  |

	Scénario: Éteint, l'intranet n'a pas de nginx
		Quand je lance nginx pour l'intranet éteint
		Alors le lancement de nginx s'arrête avec le code 4, et dit « l'intranet est éteint »

	Scénario: Allumé sans le plugin « api », l'intranet n'a pas de nginx
		https://github.com/dascritch/machincast/issues/999 : Machin webserver ne démarre pas non plus. Le port ne reste pas
		ouvert, sans rien derrière.
		Quand je lance nginx pour l'intranet allumé, sans aucun plugin
		Alors le lancement de nginx s'arrête avec le code 4, et dit « l'intranet ne démarre pas sans le plugin « api » »

	Scénario: Un certificat illisible est nommé
		Quand je lance nginx avec un certificat donné qui n'existe pas
		Alors le lancement de nginx s'arrête avec le code 1, et dit « absent.pem »

	Scénario: Le compte de nginx, qui ne traverse pas le répertoire des logs, se lance quand même
		Étant donné un répertoire des logs que le compte ne traverse pas
		Quand nginx prépare son journal
		Alors il n'a que ses sorties, sans fichier

	Scénario: Sans nginx sur le poste, son lancement le dit
		Quand je lance nginx sur un poste qui n'a pas nginx
		Alors le lancement de nginx s'arrête avec le code 127, et dit « ./install.sh --service »

	# ─── nginx et Machin webserver ensemble ────────────────

	Scénario: Le réseau n'a l'intranet qu'en HTTPS, par nginx
		Étant donné l'outil « nginx » du poste
		Quand le service lance Machin webserver, et nginx devant lui
		Alors une requête HTTPS « GET /login » reçoit 200, une page « Machin webserver »
		Et la réponse demande de rester en HTTPS, une seule fois
		Et la réponse ne dit pas la version de nginx
		Et une requête en HTTP clair ne reçoit aucune réponse HTTP
		Et le lancement de nginx a donné l'adresse à donner et l'empreinte du certificat

	Scénario: L'adresse et l'hôte d'une requête sont ceux que voit nginx, quoi que dise le client
		Le journal des connexions et l'attente après cinq échecs dépendent de l'adresse ; le refus d'un formulaire d'un
		autre site, de l'hôte.
		Étant donné l'outil « nginx » du poste
		Quand nginx passe la requête d'un client qui se dit à l'adresse « 203.0.113.6 », pour l'hôte « pirate.example »
		Alors Machin webserver la reçoit en HTTPS de « 127.0.0.1 », pour l'hôte « 127.0.0.1 »

	Scénario: Un formulaire d'un autre site est refusé, même s'il se dit envoyé pour ce site
		Étant donné l'outil « nginx » du poste
		Quand le service lance Machin webserver, et nginx devant lui
		Alors un formulaire de « pirate.example », qui se dit envoyé pour « pirate.example », reçoit 403

	Scénario: nginx refuse un corps trop gros, avant Machin webserver
		Étant donné l'outil « nginx » du poste
		Quand le service lance Machin webserver, et nginx devant lui
		Alors un formulaire de 70000 octets reçoit 413

	Scénario: nginx s'arrête proprement à SIGTERM, comme le demande systemd
		Étant donné l'outil « nginx » du poste
		Quand le service lance Machin webserver, et nginx devant lui
		Et nginx reçoit SIGTERM
		Alors nginx s'arrête avec le code 0

	# ─── Le nginx du poste, à la place de celui de MachinCast ──

	Plan du scénario: Par défaut, l'intranet a son propre nginx ; celui du poste se choisit
		Quand je charge la configuration de l'intranet, avec : <valeurs>
		Alors l'intranet passe par <nginx>

		Exemples:
			| valeurs                               | nginx               |
			| enabled = true                        | son propre nginx    |
			| enabled = true, system_nginx = true   | le nginx du poste   |
			| enabled = true, system_nginx = false  | son propre nginx    |

	Scénario: Le nginx du poste sert l'intranet, avec le même port et le même certificat, à côté de ses autres sites
		Étant donné l'outil « nginx » du poste
		Et un nginx du poste, qui sert déjà un autre site
		Quand le service lance Machin webserver, et l'intranet par le nginx du poste
		Alors une requête HTTPS « GET /login » reçoit 200, une page « Machin webserver »
		Et la réponse demande de rester en HTTPS, une seule fois
		Et une requête en HTTP clair ne reçoit aucune réponse HTTP
		Et l'autre site du poste répond toujours

	Scénario: Éteint, l'intranet quitte le nginx du poste, qui garde ses autres sites
		Étant donné l'outil « nginx » du poste
		Et un nginx du poste, qui sert déjà un autre site
		Quand le service lance Machin webserver, et l'intranet par le nginx du poste
		Et nginx reçoit SIGTERM
		Alors nginx s'arrête avec le code 0
		Et rien ne répond plus sur le port de l'intranet
		Et l'autre site du poste répond toujours

	Scénario: Un port déjà pris est dit, et le nginx du poste retrouve ses seuls sites
		nginx, qui relit sa configuration, ne dit pas qu'un port lui a manqué : seul le certificat que donne ce port le
		prouve.
		Étant donné l'outil « nginx » du poste
		Et un nginx du poste, qui sert déjà un autre site
		Et un autre programme sur le port de l'intranet
		Quand le service lance l'intranet par le nginx du poste
		Alors le lancement de nginx s'arrête avec le code 3, et dit « journalctl -u nginx »
		Et son site n'est plus proposé au nginx du poste
		Et l'autre site du poste répond toujours

	Scénario: Un nginx du poste à l'arrêt est dit, et n'est pas démarré
		Étant donné un nginx du poste à l'arrêt
		Quand le service lance l'intranet par le nginx du poste
		Alors le lancement de nginx s'arrête avec le code 3, et dit « nginx.service is not active »
		Et son site n'est plus proposé au nginx du poste

	Plan du scénario: Machin webserver n'ouvre sa socket qu'au nginx choisi
		Les processus du nginx du poste tournent sous www-data, comme souvent les autres sites du poste : ils n'ont rien
		tant qu'il n'est pas choisi (installation.feature dit les droits des deux répertoires).
		Quand le service lance Machin webserver, <choix> le nginx du poste
		Alors sa socket n'est que dans le répertoire « <répertoire> »

		Exemples:
			| choix | répertoire |
			| avec  | web-system |
			| sans  | web        |
