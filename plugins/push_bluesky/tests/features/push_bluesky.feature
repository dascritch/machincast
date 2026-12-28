# language: fr
Fonctionnalité: Publier les documents de Push sur Bluesky (https://github.com/dascritch/machincast/issues/684)
	En tant que chargé de communication,
	je veux que « push » publie un message sur Bluesky,
	afin que nos auditeurs sachent ce qui passe à l'antenne.

	Contexte:
		Étant donné Bluesky en mémoire, le 2026-12-27 à 20:30, au compte « radio.bsky.social » de mot de passe « abcd-efgh »
		Et la clé des secrets « clé »

	Scénario: Une émission qui commence fait un message, le démarrage n'en fait pas
		Étant donné la destination « bluesky », au plus un message par 0 minutes
		Et la publication « annonce », vers « bluesky », avec le document « message.txt » : « 📻 {{ event(0).name }} »
		Quand l'événement « La matinale » passe à l'antenne
		Alors rien n'est publié
		Quand l'événement « Le journal » passe à l'antenne
		Alors Bluesky publie bientôt « 📻 Le journal », daté du « 2026-12-27T19:30:00Z »

	Scénario: Un lien et un mot-dièse sont actifs, à leur place en octets
		Quand la destination publie « 📻 Été : écoutez https://radio.example/été?a=1. #Radio #202612 #jazz_fm »
		Alors les liens sont :
			| texte                        | genre | valeur                       |
			| https://radio.example/été?a=1 | link | https://radio.example/été?a=1 |
			| #Radio                       | tag   | Radio                        |
			| #jazz_fm                     | tag   | jazz_fm                      |

	Scénario: Un message trop long est coupé après un mot
		Quand la destination publie 100 fois « matin »
		Alors le message publié a au plus 300 caractères, et finit par « matin… »

	Scénario: Une image part avec sa description
		Quand la destination publie « La matinale », avec l'image « affiche.jpg » décrite par « Deux micros »
		Alors l'image publiée est de type « image/jpeg », décrite par « Deux micros »

	Scénario: Une image trop lourde se dit, et rien n'est publié
		Quand la destination publie « La matinale », avec une image de 2000001 octets
		Alors l'envoi échoue, en disant « affiche.jpg est trop lourde pour Bluesky : 2 Mo au plus »
		Et rien n'est publié

	Scénario: Un mauvais mot de passe se dit, avec les mots de Bluesky
		Étant donné le mot de passe enregistré « faux »
		Quand la destination publie « La matinale »
		Alors l'envoi échoue, en disant « HTTP 401, Invalid identifier or password »

	Scénario: Un compte d'un autre serveur s'y adresse
		Étant donné la destination à l'adresse « https://pds.radio.example/ »
		Quand la destination publie « La matinale »
		Alors toutes les demandes vont à « https://pds.radio.example/xrpc/ »

	Scénario: La fenêtre règle le compte, et l'essai le vérifie sans rien publier
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « bluesky »
		Et je règle la destination :
			| champ                       | valeur             |
			| Mode d'envoi                | Bluesky            |
			| Compte                      | @radio.bsky.social |
			| Mot de passe d'application  | abcd-efgh          |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Compte, Mot de passe d'application, Au plus un message par, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “bluesky”: Envoyé : compte @radio.bsky.social ; un essai ne publie rien »
		Et rien n'est publié
		Quand j'enregistre la destination
		Alors « abcd-efgh » n'est enregistré que dans les secrets de « bluesky »
