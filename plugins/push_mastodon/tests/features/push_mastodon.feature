# language: fr
Fonctionnalité: Publier les documents de Push sur Mastodon (https://github.com/dascritch/machincast/issues/685)
	En tant que chargé de communication,
	je veux que « push » publie un message sur Mastodon,
	afin que nos auditeurs sachent ce qui passe à l'antenne.

	Contexte:
		Étant donné le serveur « https://social.example » en mémoire, au compte « radio » de jeton « jeton-secret »
		Et la clé des secrets « clé »

	Scénario: Une émission qui commence fait un message, le démarrage n'en fait pas
		Étant donné la destination « mastodon » est enregistrée
		Et la publication « annonce », vers « mastodon », avec le document « message.txt » : « 📻 {{ event(0).name }} »
		Quand l'événement « La matinale » passe à l'antenne
		Alors rien n'est publié
		Quand l'événement « Le journal » passe à l'antenne
		Alors Mastodon publie bientôt « 📻 Le journal », de visibilité « public »

	Plan du scénario: La longueur d'un message est celle du serveur
		Étant donné un serveur qui <limite>
		Quand la destination publie 1000 caractères
		Alors le message publié a <longueur> caractères

		Exemples:
			| limite                      | longueur |
			| accepte 800 caractères      | 800      |
			| ne dit pas sa limite        | 500      |

	Scénario: La limite du serveur ne se demande qu'une fois
		Quand la destination publie « un »
		Et la destination publie « deux »
		Alors la limite du serveur a été demandée 1 fois

	Scénario: La visibilité est celle de la destination
		Étant donné la visibilité « unlisted »
		Quand la destination publie « La matinale »
		Alors Mastodon publie bientôt « La matinale », de visibilité « unlisted »

	Scénario: Une image part avec sa description
		Quand la destination publie « La matinale », avec l'image « affiche.jpg » décrite par « Deux micros, été »
		Alors l'image publiée est « affiche.jpg », décrite par « Deux micros, été »
		Et le message publié porte cette image

	Scénario: Un message dont la réponse s'est perdue ne se publie pas deux fois
		Mastodon reconnaît pendant une heure un message qui porte la même clé.
		Quand la destination publie « La matinale »
		Et la destination publie « La matinale »
		Et la destination publie « Le journal »
		Alors les deux premières demandes portent la même clé, et la troisième une autre

	Scénario: Un jeton refusé se dit, avec les mots de Mastodon
		Étant donné le jeton enregistré « faux »
		Quand la destination publie « La matinale »
		Alors l'envoi échoue, en disant « HTTP 401, The access token is invalid »

	Scénario: La fenêtre règle le compte, et l'essai le vérifie sans rien publier
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « mastodon »
		Et je règle la destination :
			| champ         | valeur                  |
			| Mode d'envoi  | Mastodon                |
			| Adresse       | https://social.example/ |
			| Jeton d'accès | jeton-secret            |
			| Visibilité    | Abonnés seulement       |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Jeton d'accès, Visibilité, Au plus un message par, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “mastodon”: Envoyé : compte @radio, sur https://social.example ; un essai ne publie rien »
		Et rien n'est publié
		Quand j'enregistre la destination
		Alors « jeton-secret » n'est enregistré que dans les secrets de « mastodon »
