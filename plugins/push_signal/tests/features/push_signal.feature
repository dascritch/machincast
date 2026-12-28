# language: fr
Fonctionnalité: Envoyer les documents de Push par Signal (https://github.com/dascritch/machincast/issues/686)
	En tant que directeur d'antenne,
	je veux que « push » envoie ses documents par un message Signal,
	afin que l'équipe sache ce qui se passe à l'antenne.

	Contexte:
		Étant donné une passerelle Signal en mémoire, au numéro « +33639980000 »

	Scénario: Un changement de l'antenne fait un message, le démarrage n'en fait pas
		Étant donné la destination « équipe », de « +33 6 39 98 00 00 » à « +33 6 39 98 00 11 »
		Et la publication « annonce », vers « équipe », avec le document « message.txt » : « {{ event(0).name }} commence »
		Quand l'événement « La matinale » passe à l'antenne
		Alors aucun message n'est parti
		Quand l'événement « Le journal » passe à l'antenne
		Alors la passerelle envoie bientôt « Le journal commence » à « +33639980011 »

	Scénario: Chaque destinataire, un numéro ou un groupe, a son message
		Étant donné la destination « équipe », de « +33639980000 » à « +33639980011, group.QUJD, »
		Quand la destination envoie « Bonjour »
		Alors l'envoi réussit, en disant « parti à 2 destinataire(s) »
		Et les destinataires servis sont « +33639980011 » et « group.QUJD »

	Scénario: Une image et un calendrier partent en pièces jointes, avec leur nom
		Étant donné la destination « équipe », de « +33639980000 » à « +33639980011 »
		Quand la destination envoie « Bonjour », avec l'image « affiche.jpg » et le calendrier « grille.ics »
		Alors les pièces jointes sont :
			| nom         | type          | contenu         |
			| affiche.jpg | image/jpeg    | image           |
			| grille.ics  | text/calendar | BEGIN:VCALENDAR |

	Scénario: Un destinataire refusé n'est pas un échec : les autres recevraient le message deux fois
		Étant donné la destination « équipe », de « +33639980000 » à « +33639980011, +33639980099 »
		Et le numéro « +33639980099 » n'est pas sur Signal
		Quand la destination envoie « Bonjour »
		Alors l'envoi réussit, en disant « parti à 1 destinataire(s); +33639980099: HTTP 400, Failed to send Unregistered user »

	Scénario: Aucun destinataire servi est un échec
		Étant donné la destination « équipe », de « +33639980000 » à « +33639980099 »
		Et le numéro « +33639980099 » n'est pas sur Signal
		Quand la destination envoie « Bonjour »
		Alors l'envoi échoue, en disant « +33639980099: HTTP 400, Failed to send Unregistered user »

	Scénario: Sans destinataire, rien ne part
		Étant donné la destination « équipe », de « +33639980000 » à « , »
		Quand la destination envoie « Bonjour »
		Alors l'envoi échoue, en disant « aucun destinataire »

	Scénario: Le premier message dit à qui demander de ne plus en recevoir, puis un seul par mois le rappelle
		https://github.com/dascritch/machincast/issues/1192

		Étant donné la destination « équipe », de « +33639980000 » à « +33639980011 »
		Quand la destination envoie « un »
		Alors le contact pour se désinscrire est rappelé à « +33639980011 »
		Quand 29 jours passent
		Et la destination envoie « deux »
		Alors « +33639980011 » ne reçoit que « deux »
		Quand 1 jours passent
		Et la destination envoie « trois »
		Alors le contact pour se désinscrire est rappelé à « +33639980011 »
		Quand la destination envoie « quatre »
		Alors « +33639980011 » ne reçoit que « quatre »

	Scénario: Une personne ajoutée, ou un contact changé : le message suivant le dit
		https://github.com/dascritch/machincast/issues/1192

		Étant donné la destination « équipe », de « +33639980000 » à « +33639980011 »
		Quand la destination envoie « un »
		Et ses destinataires deviennent « +33639980011, +33639980022 »
		Et la destination envoie « deux »
		Alors « +33639980011 » ne reçoit que « deux »
		Et le contact pour se désinscrire est rappelé à « +33639980022 »
		Quand son contact pour se désinscrire est « Paul, 06 39 98 00 33 »
		Et la destination envoie « trois »
		Alors le contact pour se désinscrire est rappelé à « +33639980011 »

	Scénario: Un message qui n'est pas arrivé n'a rien rappelé
		https://github.com/dascritch/machincast/issues/1192

		Étant donné la destination « équipe », de « +33639980000 » à « +33639980099 »
		Et le numéro « +33639980099 » n'est pas sur Signal
		Quand la destination envoie « un »
		Et le numéro « +33639980099 » arrive sur Signal
		Et la destination envoie « deux »
		Alors le contact pour se désinscrire est rappelé à « +33639980099 »

	Plan du scénario: Sans personne à joindre pour se désinscrire, aucun message ne part
		https://github.com/dascritch/machincast/issues/1192

		Étant donné la destination « équipe », de « +33639980000 » à « +33639980011 »
		Et son contact pour se désinscrire est « <contact> »
		Quand la destination envoie « Bonjour »
		Alors l'envoi échoue, en disant « donner le contact qui désinscrit une personne, avec une adresse ou un numéro »
		Et aucun message n'est parti

		Exemples:
			| contact       |
			|               |
			| Claire Martin |

	Scénario: La fenêtre règle la passerelle, et l'essai part vraiment, par Machin cast
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « équipe »
		Et je règle la destination :
			| champ                       | valeur                 |
			| Mode d'envoi                | Signal                 |
			| Numéro qui envoie           | +33639980000           |
			| Destinataires               | +33639980011           |
			| Contact pour se désinscrire | Claire, 06 39 98 00 22 |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Numéro qui envoie, Destinataires, Contact pour se désinscrire, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “équipe”: Envoyé : parti à 1 destinataire(s) »
