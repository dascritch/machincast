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
			| Jingle    | {"command": "insert", "bank": 1, "blank": "after"}   |
			| Jazz      | {"command": "insert", "bank": 2}                     |
			| Chronique | {"command": "insert", "sequence": 1}                 |
			| Couper    | {"command": "cut_by_fallback", "event": 1}           |
			| Studio    | {"command": "cut_by_feed", "feed": 1}                |
			| Suivant   | {"command": "interrupt", "item": "sound"}            |
			| Après     | {"command": "interrupt", "item": "sequence"}         |
			| Fil       | {"command": "interrupt", "item": "event"}            |
			| Reprendre | {"command": "interrupt", "item": "restart_sound"}    |
			| Avancer   | {"command": "advance", "event": 12}                  |

	Scénario: Une action refusée par Machin player le dit, avec sa raison
		Étant donné Machin player, qui refuse les demandes parce que « no sequence on air »
		Quand « regie » appuie sur « Chronique »
		Alors c'est refusé, 409, parce que « aucune séquence à l'antenne »

	Scénario: Sans événement suivant, avancer ne demande rien
		Étant donné Machin player, qui ne publie pas d'événement suivant
		Quand « regie » appuie sur « Avancer »
		Alors c'est refusé, 409, parce que « aucun événement suivant »
		Et Machin player n'a reçu aucune demande

	Scénario: Un compte n'appuie que sur ses propres boutons
		Quand « regie » appuie sur « Suivant » de « invite »
		Alors c'est une erreur, 404 : « Bouton inconnu. »
		Et Machin player n'a reçu aucune demande

	Plan du Scénario: Une demande sans bouton lisible est refusée
		Quand « regie » envoie « <corps> »
		Alors c'est une erreur, 400 : « Un bouton est demandé : {"button": <identifiant>}. »

		Exemples:
			| corps            |
			| pas du JSON      |
			| []               |
			| {"button": "1"}  |
			| {"button": true} |
