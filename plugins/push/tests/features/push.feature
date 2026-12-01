# language: fr
Fonctionnalité: Le plugin « push » : les informations de l'antenne, poussées vers les partenaires
	En tant que directeur d'antenne,
	je veux avoir les informations identifiant nos programmes sur le RDS en FM et en DAB+,
	afin que nos auditeurs sachent ce qu'ils viennent d'écouter.

	https://github.com/dascritch/machincast/issues/123. Chaque canal est un paramètre de la portée « push », dans la
	table parameters : son adresse, sa méthode, son type de contenu, son encodage, son authentification, ses tentatives
	et son template Jinja2 en clair ; son mot de passe, son jeton et la valeur de ses en-têtes, chiffrés. À chaque
	changement d'événement ou de titre, Machin player rend le template de chaque canal actif, et l'envoie, sauf s'il
	donne le même texte que son dernier envoi. Les envois ne bloquent jamais l'antenne : chacun part dans le fil de
	son canal, avec ses tentatives ; un canal qui échoue le note au log, une fois par heure au plus.

	Contexte:
		Étant donné une base de test vide
		Et la clé des secrets « une-cle-de-chiffrement-de-32-caracteres »
		Et un serveur HTTP qui reçoit les envois

	# ─── Templates ──────────────────────────────────────────

	Scénario: Un template donne les événements et les titres, précédents, en cours et suivants
		Étant donné l'antenne :
			| quoi     | rang | nom          | début            | fin              |
			| event    | 1    | Fil de nuit  | 2026-12-01 06:00 | 2026-12-01 07:00 |
			| event    | 0    | La matinale  | 2026-12-01 07:00 | 2026-12-01 09:00 |
			| event    | -1   | Le journal   | 2026-12-01 09:00 | 2026-12-01 09:15 |
			| title    | 1    | Radio – Jingle |                |                  |
			| title    | 0    | Les Gaufres – Café à minuit | 2026-12-01 07:58 | 2026-12-01 08:02 |
			| title    | -1   | Le journal   |                  |                  |
		Quand le template est rendu :
			"""
			{{ event(1).name }} / {{ event(0).name }} de {{ event(0).start | hour }} à {{ event(0).end | hour }} / {{ event(-1).name }}
			{{ title(1).name }} / {{ title(0).name }} jusqu'à {{ title(0).end | hour }} / {{ title(-1).name }} / [{{ title(-2).name }}]
			"""
		Alors le document est :
			"""
			Fil de nuit / La matinale de 07:00 à 09:00 / Le journal
			Radio – Jingle / Les Gaufres – Café à minuit jusqu'à 08:02 / Le journal / []
			"""

	Scénario: Les filtres échappent le texte en XML ou en JSON, et le transcodent vers un autre jeu de caractères
		Étant donné l'antenne :
			| quoi  | rang | nom                         | début | fin |
			| title | 0    | Tom & Jerry <“Noël”> à 5 €  |       |     |
		Quand le template est rendu :
			"""
			<title>{{ title(0).name | xml }}</title>
			{"title": {{ title(0).name | json }}}
			{{ title(0).name | charset("iso-8859-15") }}
			"""
		Alors le document est :
			"""
			<title>Tom &amp; Jerry &lt;“Noël”&gt; à 5 €</title>
			{"title": "Tom & Jerry <“Noël”> à 5 €"}
			Tom & Jerry <?Noël?> à 5 €
			"""

	Plan du scénario: Un template fautif est refusé, avec sa ligne
		Quand le template est rendu :
			"""
			<?xml version="1.0"?>
			<template>
			<texte><faute></texte>
			"""
		Alors le rendu échoue à la ligne <ligne>, en disant « <raison> »

		Exemples:
			| faute                    | ligne | raison                    |
			| {{ title(0).name }       | 3     | unexpected '}'            |
			| {{ inconnu.name }}       | 3     | 'inconnu' is undefined    |
			| {{ ''.__class__ }}       | 3     | unsafe                    |

	# ─── Envoi ─────────────────────────────────────────────

	Plan du scénario: Un envoi HTTP donne le document, son type, son encodage et son authentification
		Étant donné le canal « rds_fm » :
			| réglage          | valeur              |
			| method           | <méthode>           |
			| content_type     | application/xml     |
			| encoding         | <encodage>          |
			| authentication   | <authentification>  |
			| username         | radio               |
			| headers          | X-Api-Key           |
		Et les secrets du canal « rds_fm » :
			| secret           | valeur    |
			| password         | secret    |
			| token            | jeton     |
			| X-Api-Key        | clef      |
		Quand le canal « rds_fm » envoie « <titre>Café</titre> »
		Alors le serveur a reçu un <méthode>, de type « application/xml », en <encodage>, avec l'en-tête « <en-tête> » valant « <valeur> »

		Exemples:
			| méthode | encodage    | authentification | en-tête       | valeur                    |
			| POST    | utf-8       | basic            | Authorization | Basic cmFkaW86c2VjcmV0    |
			| PUT     | iso-8859-15 | bearer           | Authorization | Bearer jeton              |
			| POST    | utf-8       | headers          | X-Api-Key     | clef                      |

	Scénario: Un envoi qui échoue est retenté, puis abandonné et noté au log, une seule fois par heure et par canal
		Étant donné le canal « rds_fm », 3 tentatives, à 0 seconde l'une de l'autre
		Et le serveur répond 503 à toutes les demandes
		Quand le canal « rds_fm » envoie « premier » à 08:00
		Alors le serveur a reçu 3 demandes
		Et le log a 1 incident « push failed » : « “rds_fm”: HTTP 503 »
		Quand le canal « rds_fm » envoie « deuxième » à 08:30
		Alors le log a 1 incident « push failed » : « “rds_fm”: HTTP 503 »
		Quand le canal « rds_fm » envoie « troisième » à 09:01
		Alors le log a 2 incidents « push failed » : « “rds_fm”: HTTP 503 »

	Scénario: Un envoi réussit à sa deuxième tentative, sans incident
		Étant donné le canal « rds_fm », 3 tentatives, à 0 seconde l'une de l'autre
		Et le serveur répond 503 à la première demande
		Quand le canal « rds_fm » envoie « premier » à 08:00
		Alors le serveur a reçu 2 demandes
		Et le log n'a aucun incident

	# ─── Machin player ──────────────────────────────────────

	Scénario: Un changement de titre envoie le template de chaque canal actif, sauf le même texte une deuxième fois
		Étant donné le canal « rds_fm », au template « {{ title(0).name }} »
		Et le canal « dab », au template « {{ event(0).name }} : {{ title(0).name }} »
		Et le canal « hors_service », désactivé, au template « {{ title(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
			| title | 0    | Café        |       |     |
		Quand Machin player annonce un nouveau titre
		Alors le serveur a reçu, du canal « rds_fm », « Café »
		Et le serveur a reçu, du canal « dab », « La matinale : Café »
		Et le serveur n'a rien reçu du canal « hors_service »
		Étant donné l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | Le journal  |       |     |
			| title | 0    | Café        |       |     |
		Quand Machin player annonce un nouvel événement
		Alors le serveur a reçu, du canal « dab », « Le journal : Café »
		Et le serveur a reçu 3 demandes

	Scénario: Machin player prend l'antenne de la base et de l'état qu'il publie, masquage appliqué
		Étant donné l'émission « Matinale », au nom public « La matinale », qui masque ses sonores, de 07:00 à 09:00
		Et l'émission « Journal », au nom public « Le journal », de 09:00 à 09:15
		Et le passage terminé de « Radio – Jingle » dans « Matinale »
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Et l'état publié : en cours « Les Gaufres – Café à minuit » dans « Matinale », puis « Rita – Tango » dans « Journal », événement suivant « Journal »
		Quand l'antenne est lue par Machin player
		Alors l'antenne est :
			| quoi  | rang | nom         |
			| event | 0    | La matinale |
			| event | -1   | Le journal  |
			| title | 1    | La matinale |
			| title | 0    | La matinale |
			| title | -1   | Rita – Tango |

	# ─── Fenêtre du plugin ──────────────────────────────────

	Scénario: La fenêtre crée un canal, ses secrets enregistrés chiffrés, jamais réaffichés
		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « rds_fm »
		Et je règle le canal :
			| champ            | valeur                     |
			| Adresse          | https://rds.example/push   |
			| Authentification | Identifiant et mot de passe |
			| Identifiant      | radio                      |
			| Mot de passe     | secret                     |
		Et j'enregistre le canal
		Alors le canal « rds_fm » est en base, à l'adresse « https://rds.example/push », avec le secret « password » = « secret »
		Quand la fenêtre du plugin s'ouvre
		Et je choisis le canal « rds_fm »
		Alors le champ « Mot de passe » est vide, et dit « enregistré, laisser vide pour le garder »

	Scénario: « Tester le fichier » montre le document rendu d'une antenne d'exemple, ou l'erreur du template
		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « rds_fm »
		Et je règle le template du canal : « <now>{{ event(0).name | xml }}</now> »
		Et je clique sur « Tester le fichier »
		Alors l'aperçu montre « <now>La matinale</now> »
		Quand je règle le template du canal : « {{ event(0).name »
		Et je clique sur « Tester le fichier »
		Alors l'aperçu dit « ligne 1 »

	Scénario: « Tester l'envoi » envoie le document d'exemple, et dit la réponse
		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « rds_fm »
		Et je règle l'adresse du canal sur le serveur HTTP
		Et je règle le template du canal : « {{ event(0).name }} »
		Et je clique sur « Tester l'envoi »
		Alors le résultat dit bientôt « Envoyé : HTTP 200 »
		Et le serveur a reçu « La matinale »

	Scénario: « Refaire l'envoi » envoie le document de l'antenne du moment
		Étant donné l'émission « Matinale », au nom public « La matinale », qui masque ses sonores, de 07:00 à 09:00
		Et le passage en cours de « Les Gaufres – Café à minuit » dans « Matinale »
		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « rds_fm »
		Et je règle l'adresse du canal sur le serveur HTTP
		Et je règle le template du canal : « {{ event(0).name }} – {{ title(0).name }} »
		Et je clique sur « Refaire l'envoi »
		Alors le résultat dit bientôt « Envoyé : HTTP 200 »
		Et le serveur a reçu « La matinale – La matinale »

	Scénario: Sans clé des secrets, la fenêtre refuse un mot de passe, et dit comment créer la clé
		Étant donné aucune clé des secrets
		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « rds_fm »
		Et je règle le canal :
			| champ            | valeur                      |
			| Authentification | Jeton                       |
			| Jeton            | jeton                       |
		Et j'enregistre le canal
		Alors le résultat dit « parameters.key »
		Et la portée « push » n'a aucun canal

	# ─── Implant PHP ────────────────────────────────────────

	Scénario: La fenêtre génère l'implant PHP, et garde sa clé privée et son jeton chiffrés
		https://github.com/dascritch/machincast/issues/665 : un script PHP d'un seul fichier, au nom
		implant_machincast_XXXX.php, qui embarque la clé publique du canal et son jeton.

		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « site »
		Et je génère l'implant PHP du canal dans un répertoire
		Alors le répertoire a un script « implant_machincast_XXXX.php », XXXX de 4 caractères \w
		Et le canal « site » est en base, envoyé par l'implant PHP, au fichier « onair.xml », avec sa clé publique et le nom du script
		Et le canal « site » a, chiffrés, une clé privée et un jeton de 8 caractères \w, que le script ne contient pas
		Et le script embarque la clé publique du canal et son jeton

	Scénario: L'implant reçoit le document signé, et le dépose à côté de lui
		Étant donné le canal « site » envoyé par un implant PHP, servi par PHP, au fichier « onair.xml »
		Quand le canal « site » envoie « <onair>Café</onair> »
		Alors l'implant a répondu « HTTP 200 »
		Et le répertoire de l'implant contient « onair.xml » : « <onair>Café</onair> »

	Plan du scénario: L'implant refuse ce qui ne vient pas de son canal, et n'écrit rien
		Étant donné le canal « site » envoyé par un implant PHP, servi par PHP, au fichier « onair.xml »
		Quand l'implant reçoit un envoi <écart>
		Alors l'implant répond <code>
		Et le répertoire de l'implant ne contient que son script

		Exemples:
			| écart                                  | code |
			| en GET                                 | 405  |
			| sans jeton                             | 403  |
			| avec un autre jeton                    | 403  |
			| avec un second argument                | 403  |
			| signé d'une autre clé                  | 403  |
			| signé il y a 10 minutes                | 403  |
			| au fichier « ../dehors.xml »           | 400  |
			| au fichier « implant.php »             | 400  |
			| au fichier « abc.xml »                 | 400  |
			| sans fichier                           | 400  |

	Scénario: La fenêtre refuse un fichier déposé au nom que l'implant refuserait
		Quand la fenêtre du plugin s'ouvre
		Et je crée le canal « site »
		Et je règle le canal :
			| champ          | valeur      |
			| Mode d'envoi   | Implant PHP |
			| Fichier déposé | a.php       |
		Et j'enregistre le canal
		Alors le résultat dit « a.php »
		Et la portée « push » n'a aucun canal
