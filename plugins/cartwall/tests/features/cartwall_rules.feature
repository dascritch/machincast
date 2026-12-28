# language: fr
Fonctionnalité: Les règles du cartouchier, sans base
	En tant que technicien radio,
	je veux piloter quelques commandes simples vers Machin player, depuis une page web,
	afin de faciliter la transition d'antenne avec les directs.

	https://github.com/dascritch/machincast/issues/912 : ce que répondent la page et l'API du plugin, sur des boutons en
	mémoire, Machin player imité par une socket. cartwall.feature les montre dans l'intranet, sur la base de test.

	Contexte:
		Étant donné les comptes « regie », « invite » du cartouchier
		Et la banque « Jingles », marquée « ne pas répéter »
		Et la banque « Musiques jazz »
		Et la séquence « Chronique info »
		Et l'événement de secours « Attente »
		Et le feed « Studio mobile »
		Et les boutons de « regie » :
			| intitulé   | couleur | action             | cible          | blanc |
			| Jingle     | #aa3300 | insert_bank        | Jingles        | after |
			| Jazz       | #aa3300 | insert_bank        | Musiques jazz  |       |
			| Chronique  | #336699 | insert_sequence    | Chronique info |       |
			| Couper     | #990000 | cut_by_fallback    | Attente        |       |
			| Studio     | #990000 | cut_by_feed        | Studio mobile  |       |
			| Suivant    | #3a6ea5 | skip_sound         |                |       |
			| Après      | #3a6ea5 | skip_sequence      |                |       |
			| Fil        | #3a6ea5 | cut_to_background  |                |       |
			| Reprendre  | #3a6ea5 | restart_sound      |                |       |
			| Avancer    | #3a6ea5 | advance            |                |       |
		Et les boutons de « invite » :
			| intitulé | couleur | action     | cible | blanc |
			| Suivant  | #3a6ea5 | skip_sound |       |       |
		Et Machin player, qui publie l'événement suivant « 12 » et fait les demandes

	# ─── Utilisable ou non ─────────────────────────────────

	Scénario: Une banque « ne pas répéter » qui a donné le sonore à l'antenne grise son bouton
		Étant donné le sonore à l'antenne vient de la banque « Jingles »
		Quand « regie » lit ses boutons
		Alors son bouton « Jingle » n'est pas utilisable, parce que « la banque « Jingles » ne se répète pas : elle a donné le sonore à l'antenne »
		Et son bouton « Chronique » est utilisable
		Quand « regie » appuie sur « Jingle »
		Alors c'est refusé, 409, parce que « la banque « Jingles » ne se répète pas : elle a donné le sonore à l'antenne »
		Et Machin player n'a reçu aucune demande

	Scénario: Une banque qui se répète garde son bouton utilisable
		Étant donné le sonore à l'antenne vient de la banque « Musiques jazz »
		Quand « regie » lit ses boutons
		Alors son bouton « Jazz » est utilisable
		Et son bouton « Jingle » est utilisable

	Scénario: Une cible supprimée grise son bouton
		Étant donné la séquence « Chronique info » supprimée
		Quand « regie » lit ses boutons
		Alors son bouton « Chronique » n'est pas utilisable, parce que « « Chronique info » est supprimé »

	# ─── Appuyer ───────────────────────────────────────────

	Plan du Scénario: Chaque bouton demande son action à Machin player, au nom du compte
		Quand « regie » appuie sur « <bouton> »
		Alors c'est fait
		Et Machin player a reçu, de « regie », la demande « <demande> »

		Exemples:
			| bouton    | demande                                              |
			| Jingle    | {"insert": {"bank_id": 1, "blank": "INSERTION_BLANK_AFTER"}}   |
			| Jazz      | {"insert": {"bank_id": 2}}                     |
			| Chronique | {"insert": {"sequence_id": 1}}                 |
			| Couper    | {"cut_by_fallback": {"event_id": 1}}           |
			| Studio    | {"cut_by_feed": {"feed_id": 1}}                |
			| Suivant   | {"interrupt": {"item": "INTERRUPTION_SOUND"}}            |
			| Après     | {"interrupt": {"item": "INTERRUPTION_SEQUENCE"}}         |
			| Fil       | {"interrupt": {"item": "INTERRUPTION_EVENT"}}            |
			| Reprendre | {"interrupt": {"item": "INTERRUPTION_RESTART_SOUND"}}    |
			| Avancer   | {"advance": {"event_id": 12}}                  |

	Scénario: Une action refusée par Machin player le dit, avec sa raison
		Étant donné Machin player, qui refuse les demandes parce que « no sequence on air »
		Quand « regie » appuie sur « Chronique »
		Alors c'est refusé, 409, parce que « aucune séquence à l'antenne »

	Scénario: Une demande sans réponse est annoncée d'issue inconnue, sans inviter à réappuyer
		Étant donné Machin player, qui ne répond pas
		Quand « regie » appuie sur « Jingle »
		Alors l'issue est inconnue, 504 : « Machin player n'a pas répondu : vérifiez l'antenne avant d'appuyer de nouveau. »
		Et Machin player a reçu, de « regie », d'identifiant « demande-1 », la demande « {"insert": {"bank_id": 1, "blank": "INSERTION_BLANK_AFTER"}} »

	Scénario: Sans événement suivant, avancer ne demande rien
		Étant donné Machin player, qui ne publie pas d'événement suivant
		Quand « regie » appuie sur « Avancer »
		Alors c'est refusé, 409, parce que « aucun événement suivant »
		Et Machin player n'a reçu aucune demande

	Scénario: Un compte n'appuie que sur ses propres boutons
		Quand « regie » appuie sur « Suivant » de « invite »
		Alors c'est une erreur, 404 : « Bouton inconnu. »
		Et Machin player n'a reçu aucune demande

	Plan du Scénario: Une demande sans bouton ou sans identifiant lisible est refusée
		Quand « regie » envoie « <corps> »
		Alors c'est une erreur, 400 : « Un bouton et son identifiant de demande sont demandés : {"button": <identifiant>, "request_id": "<identifiant>"}. »

		Exemples:
			| corps                                          |
			| pas du JSON                                    |
			| []                                              |
			| {"button": "1", "request_id": "demande-1"}    |
			| {"button": true, "request_id": "demande-1"}   |
			| {"button": 1}                                  |
			| {"button": 1, "request_id": "demande 1"}       |
