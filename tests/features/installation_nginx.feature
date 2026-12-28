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
		l'administrateur du poste : install.sh n'y touche pas. Un poste de développement n'en a pas besoin : les scénarios
		qui lancent un vrai nginx y sont ignorés.
		Étant donné un poste <nginx>
		Quand install.sh installe les paquets, <mode>, en simulation
		Alors il <installe> nginx
		Et il <empêche> le nginx par défaut de démarrer

		Exemples:
			| nginx                  | mode            | installe    | empêche       |
			| sans nginx             | avec le service | installe    | empêche       |
			| où nginx est déjà là   | avec le service | installe    | n'empêche pas |
			| sans nginx             | sans le service | n'installe pas | n'empêche pas |
			| sans nginx             | avec --dev      | n'installe pas | n'empêche pas |

	# ─── Le nginx du poste, au choix ───────────────────────

	Scénario: Le nginx du poste lit le site de l'intranet, s'il y en a un, par un fichier de MachinCast
		Ce fichier est le seul de MachinCast dans /etc/nginx. Il n'a d'effet que si ce nginx est choisi : changer d'avis,
		dans les paramètres du service, n'y écrit rien.
		Quand je lance « python -m machincast.installation nginx-include »
		Alors il n'inclut que « /run/machincast-nginx/site*.conf »
		Et install.sh l'installe en « /etc/nginx/conf.d/machincast.conf » si nginx est là, et le retire avec le service

	Plan du scénario: Au premier service, install.sh propose le nginx du poste, s'il tourne déjà
		Étant donné un poste <nginx>, et <service>
		Quand install.sh choisit le nginx de l'intranet, <options>, la réponse étant « <réponse> »
		Alors il <pose> la question, et choisit <choix>

		Exemples:
			| nginx             | service                      | options             | réponse | pose        | choix               |
			| où nginx tourne   | un premier service           | sans option         | oui     | pose        | le nginx du poste   |
			| où nginx tourne   | un premier service           | sans option         | non     | pose        | son propre nginx    |
			| sans nginx        | un premier service           | sans option         | oui     | ne pose pas | rien                |
			| sans nginx        | un premier service           | avec --system-nginx | non     | ne pose pas | le nginx du poste   |
			| où nginx tourne   | un service déjà installé     | sans option         | oui     | ne pose pas | rien                |
			| où nginx tourne   | un service déjà installé     | avec --system-nginx | non     | ne pose pas | le nginx du poste   |
			| où nginx tourne   | un service déjà installé     | avec --own-nginx    | oui     | ne pose pas | son propre nginx    |

	Plan du scénario: Le choix s'écrit dans machincast.toml, le reste du fichier gardé
		Étant donné un fichier de configuration dont l'intranet a : <avant>
		Quand je lance l'action « <action> » de l'installation
		Alors l'intranet de ce fichier passe par <nginx>
		Et ses commentaires et ses autres réglages sont gardés

		Exemples:
			| avant                               | action       | nginx             |
			| port = 9443                         | system-nginx | le nginx du poste |
			| port = 9443, system_nginx = true    | own-nginx    | son propre nginx  |
			| port = 9443                         | own-nginx    | son propre nginx  |
