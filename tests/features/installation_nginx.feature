# language: fr
Fonctionnalité: install.sh --service installe nginx devant l'intranet, sans toucher au serveur web du poste
	En tant que responsable de l'antenne,
	je veux que l'installation du service mette en place le serveur web de l'intranet,
	afin de n'avoir ni à le configurer, ni à craindre pour les autres sites du poste.

	https://github.com/dascritch/machincast/issues/1183. L'unité et sa configuration : installation.feature et
	intranet_nginx.feature.

	Scénario: nginx a son propre compte, sans groupe ni rôle dans la base, retiré avec le service
		Étant donné un poste sans nginx
		Quand install.sh crée les comptes de l'intranet, en simulation
		Alors il crée les comptes « machincast-webserver » et « machincast-nginx », sans mot de passe, ni shell, ni autre groupe
		Et install.sh installe l'unité de nginx, et la retire avec son compte et le service

	Scénario: Le certificat déjà accepté par les navigateurs suit la clé vers le compte de nginx
		https://github.com/dascritch/machincast/issues/1183 : la clé quitte le répertoire que lit Machin webserver.
		Étant donné un certificat et sa clé dans le répertoire d'état du serveur intranet
		Quand install.sh confie le certificat à nginx, en simulation
		Alors il les déplace dans le répertoire d'état de nginx, à son compte
		Mais il ne remplace pas un certificat que nginx a déjà

	Plan du scénario: Le nginx par défaut d'Ubuntu ne démarre jamais, sauf s'il était déjà là
		https://github.com/dascritch/machincast/issues/1183 : le paquet nginx lance aussitôt son propre serveur, sur le
		port 80, et ne s'installe pas s'il ne démarre pas, comme sur un poste sans IPv6. Un nginx déjà là est celui de
		l'administrateur du poste : install.sh n'y touche pas.
		Étant donné un poste <nginx>
		Quand install.sh installe les paquets, <mode>, en simulation
		Alors il <installe> nginx
		Et il <empêche> le nginx par défaut de démarrer

		Exemples:
			| nginx                  | mode            | installe    | empêche       |
			| sans nginx             | avec le service | installe    | empêche       |
			| où nginx est déjà là   | avec le service | installe    | n'empêche pas |
			| sans nginx             | sans le service | n'installe pas | n'empêche pas |
