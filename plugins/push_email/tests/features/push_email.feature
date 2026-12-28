# language: fr
Fonctionnalité: Envoyer les documents de Push par e-mail (https://github.com/dascritch/machincast/issues/683)
	En tant que directeur d'antenne,
	je veux que « push » envoie ses documents par e-mail,
	afin que nos informations d'antenne arrivent là où nos partenaires les attendent.

	# ─── Le mode d'envoi, sur un serveur en mémoire ────────────

	Contexte:
		Étant donné un serveur d'envoi en mémoire
		Et la clé des secrets « clé »

	Scénario: Un changement de l'antenne fait un e-mail, le démarrage n'en fait pas
		Étant donné la destination « presse », de « Radio <antenne@radio.example> » à « a@presse.example »
		Et la publication « emission », vers « presse », avec les documents :
			| fichier     | template                      |
			| subject.txt | À l'antenne : {{ event(0).name }} |
			| corps.txt   | {{ event(0).name }} commence. |
		Quand l'événement « La matinale » passe à l'antenne
		Alors aucun e-mail n'est parti
		Quand l'événement « Le journal » passe à l'antenne
		Alors un e-mail part bientôt à « a@presse.example »
		Et son objet est « À l'antenne : Le journal »
		Et son texte est « Le journal commence. »

	Scénario: Les documents font le texte, sa version en HTML et les pièces jointes
		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example »
		Quand la destination reçoit les documents :
			| fichier      | type                     | contenu          |
			| corps.txt    | text/plain               | La grille        |
			| grille.html  | text/html; charset=utf-8 | <b>La grille</b> |
			| grille.ics   | text/calendar            | BEGIN:VCALENDAR  |
			| affiche.jpg  | image/jpeg               | image            |
		Alors l'envoi réussit, en disant « parti à 1 destinataire(s) »
		Et son texte est « La grille »
		Et sa version en HTML commence par « <b>La grille</b> »
		Et ses pièces jointes sont :
			| fichier     | type          | contenu         |
			| affiche.jpg | image/jpeg    | image           |
			| grille.ics  | text/calendar | BEGIN:VCALENDAR |

	Scénario: Sans document de texte, l'e-mail dit ce qui est joint, sous l'objet de la destination
		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example », d'objet « La grille de la semaine »
		Quand la destination reçoit les documents :
			| fichier    | type          | contenu         |
			| grille.ics | text/calendar | BEGIN:VCALENDAR |
		Alors son objet est « La grille de la semaine »
		Et son texte est « Voir les pièces jointes, ou la version en HTML. »

	Scénario: Une image est jointe avec sa description
		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example »
		Quand la destination reçoit les documents :
			| fichier     | type       | contenu                 |
			| affiche.jpg | image/jpeg | image                   |
			| affiche.txt | text/plain | Deux micros, un piano à queue |
		Alors son texte est « Voir les pièces jointes, ou la version en HTML. »
		Et la pièce jointe « affiche.jpg » est décrite par « Deux micros, un piano à queue »

	Scénario: Plusieurs destinataires ne se voient pas
		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example ; b@presse.example, »
		Quand la destination reçoit les documents :
			| fichier   | type       | contenu |
			| corps.txt | text/plain | Bonjour |
		Alors un e-mail part bientôt à « a@presse.example, b@presse.example »
		Et aucun des deux n'est nommé dans le message

	Scénario: Un destinataire refusé n'est pas un échec : les autres recevraient l'e-mail deux fois
		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example, inconnu@presse.example »
		Et le serveur ne connaît pas « inconnu@presse.example »
		Quand la destination reçoit les documents :
			| fichier   | type       | contenu |
			| corps.txt | text/plain | Bonjour |
		Alors l'envoi réussit, en disant « parti à 1 destinataire(s); inconnu@presse.example: 550 inconnu »

	Plan du scénario: Un envoi sans adresse se dit
		Étant donné la destination « presse », de « <expéditeur> » à « <destinataires> »
		Quand la destination reçoit les documents :
			| fichier   | type       | contenu |
			| corps.txt | text/plain | Bonjour |
		Alors l'envoi échoue, en disant « <raison> »

		Exemples:
			| expéditeur            | destinataires    | raison                           |
			| Radio                 | a@presse.example | donner l'adresse de l'expéditeur |
			| antenne@radio.example | ,                | aucun destinataire               |

	Scénario: Un e-mail finit par la personne à qui demander de ne plus le recevoir, dans ses deux versions
		https://github.com/dascritch/machincast/issues/1192

		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example »
		Et son contact pour se désinscrire est « Claire <Martin>, claire@radio.example »
		Quand la destination reçoit les documents :
			| fichier     | type       | contenu       |
			| corps.txt   | text/plain | La grille     |
			| grille.html | text/html  | <p>Grille</p> |
		Alors son texte finit par « Pour ne plus recevoir ces messages, s'adresser à Claire <Martin>, claire@radio.example. »
		Et sa version en HTML finit par « <p>Pour ne plus recevoir ces messages, s&#x27;adresser à Claire &lt;Martin&gt;, claire@radio.example.</p> »

	Plan du scénario: Sans personne à joindre pour se désinscrire, aucun e-mail ne part
		https://github.com/dascritch/machincast/issues/1192

		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example »
		Et son contact pour se désinscrire est « <contact> »
		Quand la destination reçoit les documents :
			| fichier   | type       | contenu |
			| corps.txt | text/plain | Bonjour |
		Alors l'envoi échoue, en disant « donner le contact qui désinscrit une personne, avec une adresse ou un numéro »
		Et aucun e-mail n'est parti

		Exemples:
			| contact       |
			|               |
			| Claire Martin |

	Scénario: Un objet sur plusieurs lignes ne change pas les en-têtes de l'e-mail
		Étant donné la destination « presse », de « antenne@radio.example » à « a@presse.example »
		Quand la destination reçoit un objet qui essaie d'ajouter un destinataire
		Alors un e-mail part bientôt à « a@presse.example »
		Et son objet est « Bonjour Bcc: espion@ailleurs.example »

	Scénario: La fenêtre règle l'e-mail, et l'essai part vraiment, par Machin cast
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « presse »
		Et je règle la destination :
			| champ                       | valeur                |
			| Mode d'envoi                | E-mail                |
			| Serveur d'envoi (SMTP)      | smtp.radio.example    |
			| Port                        | 465                   |
			| Chiffrement                 | TLS                   |
			| Identifiant                 | antenne               |
			| Mot de passe                | secret                |
			| Expéditeur                  | antenne@radio.example |
			| Destinataires               | a@presse.example      |
			| Contact pour se désinscrire | Claire, 06 39 98 00 22 |
		Alors la destination montre les champs « Mode d'envoi, Serveur d'envoi (SMTP), Port, Chiffrement, Identifiant, Mot de passe, Expéditeur, Destinataires, Contact pour se désinscrire, Objet, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “presse”: Envoyé : parti à 1 destinataire(s) »
		Et il est passé par « smtp.radio.example », port 465, en « tls », au compte « antenne » de mot de passe « secret »
		Quand j'enregistre la destination
		Alors « secret » n'est enregistré que dans les secrets de « presse »

	# ─── Le client SMTP, sur un serveur de ce poste ────────────

	Scénario: Un e-mail arrive tel qu'il a été écrit
		Étant donné un vrai serveur d'envoi, sur ce poste
		Quand j'envoie « Été à l'antenne » à « a@presse.example, inconnu@presse.example »
		Alors le serveur a reçu « Été à l'antenne », pour « a@presse.example »
		Et « inconnu@presse.example » est refusé : « 550 inconnu »

	Scénario: Le refus de tous les destinataires se dit pour chacun
		Étant donné un vrai serveur d'envoi, sur ce poste
		Quand j'envoie « Bonjour » à « inconnu@presse.example »
		Alors « inconnu@presse.example » est refusé : « 550 inconnu »

	Plan du scénario: Ce qui empêche un envoi se dit
		Étant donné un vrai serveur d'envoi, sur ce poste
		Et <empêchement>
		Quand j'envoie « Bonjour » à « a@presse.example »
		Alors l'e-mail est refusé, en disant « <raison> »

		Exemples:
			| empêchement                         | raison                                  |
			| un mauvais mot de passe             | le serveur refuse le compte « antenne » |
			| un chiffrement qu'il ne connaît pas | STARTTLS extension not supported        |
			| un serveur arrêté                   | Connection refused                      |
