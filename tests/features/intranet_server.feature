# language: fr
Fonctionnalité: Serveur intranet, éteint par défaut, derrière nginx avec le service, sur le poste seul sans lui
	En tant que responsable de l'antenne,
	je veux allumer, depuis les paramètres du service, un serveur intranet qui n'écoute jamais lui-même le réseau,
	afin d'ouvrir l'accès à distance à la demande, sans l'exposer.

	https://github.com/dascritch/machincast/issues/538, ticket enfant de
	https://github.com/dascritch/machincast/issues/524. Machin webserver (machincast.webserver) sert une application
	ASGI par Hypercorn. Lancé par son service, il ne répond qu'à nginx, par une socket Unix (intranet_nginx.feature).
	Lancé autrement, il ne répond qu'au poste lui-même, en HTTP (https://github.com/dascritch/machincast/issues/1183).

	# ─── Configuration ─────────────────────────────────────

	Scénario: Sans section [intranet], le serveur est éteint, sur le port 8443, avec 30 minutes pour valider une connexion
		Quand je charge la configuration de test, sans section [intranet]
		Alors l'intranet est éteint, écoute « 0.0.0.0 » sur le port 8443, et laisse 30 minutes pour valider une connexion
		Et l'intranet n'a pas de certificat donné
		Et la première connexion se valide « au pupitre, avec un code »
		Et le second facteur est « aucun »

	Plan du scénario: Une section [intranet] incohérente est refusée, en nommant la clé
		Quand je charge la configuration de test, avec dans [intranet] : <valeurs>
		Alors la configuration est refusée en nommant « <clé> »

		Exemples:
			| valeurs                                    | clé                  |
			| port = 80                                  | intranet.port        |
			| port = 70000                               | intranet.port        |
			| port = "8443"                              | intranet.port        |
			| validation = 0                             | intranet.validation  |
			| validation = 2000                          | intranet.validation  |
			| address = "studio"                         | intranet.address     |
			| enabled = "oui"                            | intranet.enabled     |
			| certificate = "certificat.pem"             | intranet.certificate |
			| first_login = "personne"                   | intranet.first_login |
			| first_login = 1                            | intranet.first_login |
			| second_factor = "sms"                      | intranet.second_factor |
			| system_nginx = "oui"                       | intranet.system_nginx |
			| sans_https = true                          | sans_https           |

	Plan du scénario: La sécurité de la première connexion se règle
		https://github.com/dascritch/machincast/issues/600 : aucune, au pupitre, ou au pupitre avec un code.
		Quand je charge la configuration de test, avec dans [intranet] : first_login = "<valeur>"
		Alors la première connexion se valide « <validation> »

		Exemples:
			| valeur    | validation                  |
			| none      | sans validation             |
			| desk      | au pupitre                  |
			| desk_code | au pupitre, avec un code    |

	Plan du scénario: Le second facteur se règle
		https://github.com/dascritch/machincast/issues/601 : aucun, l'application d'authentification de chaque compte, ou le
		pupitre, à chaque connexion.
		Quand je charge la configuration de test, avec dans [intranet] : second_factor = "<valeur>"
		Alors le second facteur est « <facteur> »

		Exemples:
			| valeur | facteur                          |
			| none   | aucun                            |
			| totp   | application d'authentification   |
			| desk   | au pupitre                       |

	Plan du scénario: En production, aucune validation n'est pas possible : Machin webserver demande le pupitre et son code
		https://github.com/dascritch/machincast/issues/600 : la production, c'est le serveur intranet installé en service.
		Quand je charge la configuration de test, avec dans [intranet] : first_login = "<valeur>"
		Et Machin webserver prend ses réglages, <installation>
		Alors la première connexion se valide « <validation> »
		Et son journal <dit>

		Exemples:
			| valeur | installation           | validation               | dit                                                                                                                      |
			| none   | installé en service     | au pupitre, avec un code | dit « la première connexion sans validation est impossible en production : elle se valide au pupitre, avec un code »     |
			| none   | sans le service         | sans validation          | ne dit rien                                                                                                              |
			| desk   | installé en service     | au pupitre               | ne dit rien                                                                                                              |

	Scénario: Un certificat se donne avec sa clé, chemins relatifs au fichier de configuration
		Quand je charge la configuration de test, avec dans [intranet] : enabled = true, certificate = "tls/cert.pem", key = "tls/cle.pem"
		Alors l'intranet est allumé, avec le certificat « tls/cert.pem » et la clé « tls/cle.pem », à côté du fichier de configuration

	# ─── Le PID de Machin webserver (https://github.com/dascritch/machincast/issues/550) ───

	Plan du scénario: Machin webserver se reconnaît à ses arguments, élément par élément, jamais par sous-chaîne
		Alors des arguments « <arguments> » <verdict> ceux de Machin webserver

		Exemples:
			| arguments                                                                   | verdict     |
			| /opt/machincast/.venv/bin/python /opt/machincast/.venv/bin/Machin_webserver  | sont        |
			| /usr/bin/python3 -m machincast.webserver --config machincast.toml            | sont        |
			| vim src/machincast/webserver/app.py                                          | ne sont pas |
			| /usr/bin/python3 -m machincast.webserver.process                             | ne sont pas |
			| less /var/log/Machin_webserver.log                                           | ne sont pas |
			| grep -r intranet .                                                          | ne sont pas |

	Scénario: Un Machin webserver d'un autre compte ne compte pas
		Étant donné un Machin webserver qui tourne, son PID noté
		Quand l'interface le cherche sous un autre compte
		Alors elle ne le trouve pas

	# ─── Mode test, sans le service (https://github.com/dascritch/machincast/issues/549) ───

	Scénario: En mode test, Machin player et Machin webserver, sous le même compte, s'accordent sur la socket de l'intranet
		Sans le service, Machin webserver tourne sous le compte qui le lance, et lit la socket que lui ouvre le Machin
		player de ce compte, à côté de sa socket d'état, privée au compte.
		Étant donné un poste sans le service de diffusion, le répertoire d'exécution du compte dans un répertoire temporaire
		Quand je charge la configuration de test, sans section [player]
		Alors la socket de l'intranet est « intranet.sock », à côté de la socket d'état « lecture.sock »
		Et un Machin player qui diffuse sur ces sockets donne son état à Machin webserver, par la socket de l'intranet

	# ─── Serveur ───────────────────────────────────────────

	Scénario: Éteint, Machin webserver refuse de démarrer, et le dit
		Quand je lance Machin webserver avec l'intranet éteint
		Alors Machin webserver s'arrête avec le code 4
		Et son journal dit « l'intranet est éteint : intranet.enabled, ou la page « Intranet » des paramètres du service »

	Plan du scénario: Allumé sans le plugin « api », Machin webserver refuse de démarrer, et dit quels plugins activer
		https://github.com/dascritch/machincast/issues/999 : la connexion et l'API s'ouvraient sans lui. « web_space » le
		demande : seul, il est écarté.
		Quand je lance Machin webserver avec l'intranet allumé, et les plugins <plugins>
		Alors Machin webserver s'arrête avec le code 4
		Et son journal dit « l'intranet ne démarre pas sans le plugin « api », et n'a pas de pages sans le plugin « web_space » : plugins.enabled, ou la page « Plugins » des paramètres du service »
		Et son PID n'est plus noté

		Exemples:
			| plugins       |
			| aucun         |
			| « web_space » |
			| « feed »      |

	Scénario: Allumé avec le plugin « api » seul, Machin webserver ouvre la connexion et l'API, sans aucune page
		https://github.com/dascritch/machincast/issues/999
		Quand je lance Machin webserver avec l'intranet allumé, et les plugins « api »
		Alors une requête HTTP « GET /login » reçoit 200, une page « Machin webserver »
		Et une requête HTTP « GET /api/v1/live » reçoit 401
		Et une requête HTTP « GET / » reçoit 404
		Et une requête HTTP « GET /calendar » reçoit 404

	Scénario: Une page qui plante répond 500, et le journal donne le traceback de son erreur
		https://github.com/dascritch/machincast/issues/574 : le journal ne disait que « intranet: request … failed ».
		Étant donné une page « /panne » de l'intranet qui plante sur « base injoignable »
		Quand je demande la page « /panne », le journal de Machin webserver configuré
		Alors la réponse est 500, « Erreur interne. »
		Et la sortie d'erreur dit « intranet : la requête /panne a échoué », puis le traceback de « RuntimeError: base injoignable »

	Scénario: Lancé par son service, Machin webserver n'ouvre aucun port : il ne répond qu'à nginx, par une socket Unix
		https://github.com/dascritch/machincast/issues/1183 : nginx (machincast.webserver.nginx) a le réseau, le HTTPS et le
		certificat.
		Quand le service lance Machin webserver avec l'intranet allumé
		Alors Machin webserver n'écoute aucun port
		Et sa socket ne s'ouvre qu'à son compte et à son groupe
		Et une requête de nginx « GET /login » reçoit 200, une page « Machin webserver »
		Et la réponse a les en-têtes :
			| en-tête                   | valeur                                                          |
			| strict-transport-security | max-age=31536000                                                |
			| x-content-type-options    | nosniff                                                         |
			| x-frame-options           | DENY                                                            |
			| referrer-policy           | same-origin                                                     |
			| content-security-policy   | default-src 'self'; frame-ancestors 'none'; form-action 'self' |
			| cache-control             | no-store                                                        |
		Et la réponse ne nomme pas son serveur
		Et une requête de nginx « GET /introuvable » reçoit 404
		Et une requête de nginx « POST / » reçoit 405
		Et aucun certificat n'a été généré

	Scénario: Lancé sans le service, Machin webserver répond en HTTP, au poste seulement, sans certificat
		https://github.com/dascritch/machincast/issues/1183 : la configuration de l'essai écoute « 0.0.0.0 », ce qui ne
		vaut que pour le service.
		Quand je lance Machin webserver avec l'intranet allumé
		Alors une requête HTTP « GET /login » reçoit 200, une page « Machin webserver »
		Et la réponse n'a pas l'en-tête « strict-transport-security »
		Et une requête HTTP « GET /login » pour l'hôte « 10.0.0.12 » reçoit 403
		Et une requête HTTP « GET /login » pour l'hôte « 10.0.0.12 », qui se dit venue de nginx en HTTPS, reçoit 403
		Et Machin webserver n'écoute aucune autre adresse
		Et aucun certificat n'a été généré
		Et son journal dit que l'intranet est sur « http://localhost », pour ce poste seulement

	Plan du scénario: En clair, l'intranet ne répond qu'à un nom du poste lui-même
		https://github.com/dascritch/machincast/issues/1183 : un site dont le nom mène à 127.0.0.1 lirait sinon
		l'intranet par le navigateur du poste.
		Quand une requête en clair vient pour l'hôte « <hôte> »
		Alors l'intranet répond <statut>

		Exemples:
			| hôte                       | statut |
			| localhost:8443             | 200    |
			| LocalHost                  | 200    |
			| 127.0.0.1:8443             | 200    |
			| [::1]:8443                 | 200    |
			| 10.0.0.12:8443             | 403    |
			| pirate.example:8443        | 403    |
			| localhost.pirate.example   | 403    |
			| 127.0.0.1.pirate.example   | 403    |
			| aucun                      | 403    |

	Scénario: Machin webserver s'arrête proprement à SIGTERM, son PID noté le temps qu'il sert
		https://github.com/dascritch/machincast/issues/544 : l'interface le retrouve par ce PID pour l'arrêter.
		Quand je lance Machin webserver avec l'intranet allumé
		Alors son PID est noté dans son répertoire d'état
		Quand Machin webserver reçoit SIGTERM
		Alors Machin webserver s'arrête avec le code 0
		Et son PID n'est plus noté
