# language: fr
Fonctionnalité: Bandeau des connexions à distance, sans base de données
	En tant que membre de l'équipe au studio,
	je veux que le bandeau dise de chaque connexion ce que j'ai à faire,
	afin d'accepter, de donner le code ou de refuser sans me tromper.

	https://github.com/dascritch/machincast/issues/1159. Le bandeau lit la base par un port,
	machincast.interface.remote_connections_repository : ces scénarios lui en donnent la doublure. Le chemin entier, de la
	demande de connexion à la session, est dans remote_validation.feature.

	Contexte:
		Étant donné le poste à l'heure de Paris

	Plan du scénario: Le bandeau dit où en est chaque connexion
		Étant donné une connexion de « regie » en attente, <code>, <état>, avec <faux> codes faux
		Quand le bandeau s'ouvre
		Alors il dit « <texte> »
		Et il propose <gestes>

		Exemples:
			| code            | état         | faux | texte                                                     | gestes                   |
			| code « 042917 » | pas acceptée | 0    | Acceptez-la avant d'en donner le code.                    | d'accepter et de refuser |
			| code « 042917 » | acceptée     | 0    | Code à donner : 042 917                                   | de refuser               |
			| code « 042917 » | acceptée     | 2    | Code à donner : 042 917 — 2 codes faux déjà saisis        | de refuser               |
			| sans code       | pas acceptée | 0    | Acceptez-la pour la laisser entrer.                       | d'accepter et de refuser |
			| sans code       | acceptée     | 0    | Acceptée : elle entre d'elle-même dans quelques secondes. | de refuser               |

	Scénario: Refuser la dernière connexion ferme le bandeau
		Étant donné une connexion de « regie » en attente, code « 042917 », pas acceptée, avec 0 codes faux
		Quand le bandeau s'ouvre
		Et je refuse la connexion du bandeau
		Alors le bandeau est caché
		Et il annonce « Connexion à distance de regie refusée. »

	Scénario: Une base qui ne répond plus laisse le bandeau tel quel
		Étant donné une connexion de « regie » en attente, code « 042917 », pas acceptée, avec 0 codes faux
		Quand le bandeau s'ouvre
		Et la base ne répond plus au bandeau, qui se relit
		Alors il dit « Acceptez-la avant d'en donner le code. »
