# language: fr
Fonctionnalité: Écran des incidents
	En tant que technicien d'antenne,
	je veux que les incidents du log s'affichent en table avec des liens vers les éléments concernés,
	afin de diagnostiquer rapidement un problème d'antenne.

	https://github.com/dascritch/machincast/issues/35, spec § 8.6. L'onglet « Incidents » montre les alertes et les
	incidents que Machin player a notés dans le log, du plus récent au plus ancien ; les informations, sur demande.
	Un double-clic sur le sonore, la banque ou l'événement d'une entrée ouvre sa fiche. Les heures sont celles du poste.
	Ce que l'écran fait de lui-même, filtre, informations et suivi du log, est dans incident_screen.feature.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et la base justifie de montrer les événements, les séquences et les banques
		Et l'horloge de l'interface au « 2026-10-19 21:00:00 »
		Et les sonores :
			| artist      | title | type | state  | duration | location            |
			| Les Gaufres | Spot  | file | active | 30       | /srv/pubs/spot.flac |
		Et la banque « Publicité », aléatoire, sans nom public, avec « Spot »
		Et les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Et le log :
			| logged_at           | level    | kind                | message                            | sound | bank      | event    |
			| 2026-10-19 20:10:00 | info     | démarrage           | Machin player démarre              |       |           |          |
			| 2026-10-19 20:20:00 | warning  | fichier modifié     | taille changée depuis l'indexation | Spot  | Publicité | Continue |
			| 2026-10-19 20:30:00 | incident | fichier introuvable | /srv/pubs/spot.flac                | Spot  |           | Continue |
			| 2026-10-19 20:40:00 | warning  | blanc               | rien à diffuser                    |       |           | Continue |

	Scénario: Les alertes et les incidents, du plus récent au plus ancien, avec ce qu'ils concernent
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Alors la liste des incidents montre :
			| Horaire             | Niveau   | Nature              | Message                            | Sonore             | Banque    | Événement |
			| 2026-10-19 20:40:00 | alerte   | blanc               | rien à diffuser                    |                    |           | Continue  |
			| 2026-10-19 20:30:00 | incident | fichier introuvable | /srv/pubs/spot.flac                | Les Gaufres – Spot |           | Continue  |
			| 2026-10-19 20:20:00 | alerte   | fichier modifié     | taille changée depuis l'indexation | Les Gaufres – Spot | Publicité | Continue  |
		Et le compte des incidents est « 3 entrées »

	Plan du scénario: Un double-clic sur ce qu'une entrée concerne ouvre sa fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Et j'ouvre la cellule « <cellule> » de l'entrée « fichier modifié »
		Alors l'onglet ouvert est « <onglet> »

		Exemples:
			| cellule            | onglet                |
			| Les Gaufres – Spot | Sonore : Spot         |
			| Publicité          | Banque : Publicité    |
			| Continue           | Événement : Continue   |

	Scénario: Un double-clic ailleurs dans une entrée n'ouvre rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Et j'ouvre la cellule « taille changée depuis l'indexation » de l'entrée « fichier modifié »
		Alors l'onglet ouvert est « Incidents »

	Scénario: Une entrée garde son message quand ce qu'elle concerne est supprimé
		Étant donné le sonore « Spot » est effacé de la base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Alors la liste des incidents montre :
			| Horaire             | Niveau   | Nature              | Message                            | Sonore | Banque    | Événement |
			| 2026-10-19 20:40:00 | alerte   | blanc               | rien à diffuser                    |        |           | Continue  |
			| 2026-10-19 20:30:00 | incident | fichier introuvable | /srv/pubs/spot.flac                |        |           | Continue  |
			| 2026-10-19 20:20:00 | alerte   | fichier modifié     | taille changée depuis l'indexation |        | Publicité | Continue  |
		Quand j'ouvre la cellule « /srv/pubs/spot.flac » de l'entrée « fichier introuvable »
		Alors l'onglet ouvert est « Incidents »

	Scénario: La liste se relit à chaque ouverture de son onglet
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Et Machin player note l'incident « flux tombé » à « 2026-10-19 20:50:00 »
		Et j'ouvre l'onglet « Antenne »
		Et j'ouvre l'onglet « Incidents »
		Alors la liste des incidents montre les natures « flux tombé », « blanc », « fichier introuvable », « fichier modifié »

	Scénario: Affiché, l'onglet montre seul un nouvel incident, le plus récent d'abord
		https://github.com/dascritch/machincast/issues/1142 : une panne se voit au moment où elle arrive.
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Et Machin player note l'incident « flux tombé » à « 2026-10-19 20:50:00 »
		Alors la liste des incidents montre bientôt les natures « flux tombé », « blanc », « fichier introuvable », « fichier modifié »
		Et le compte des incidents est « 4 entrées »

	Scénario: Caché, l'onglet n'interroge pas la base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Et j'ouvre l'onglet « Antenne »
		Et Machin player note l'incident « flux tombé » à « 2026-10-19 20:50:00 »
		Alors l'onglet des incidents, caché, garde 3 entrées

	# ─── Les filtres d'une colonne (https://github.com/dascritch/machincast/issues/827) ───

	Scénario: Le clic droit ne montre qu'un niveau, une nature, un message, une banque ou un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Alors le clic droit sur la cellule « rien à diffuser » du tableau propose « Seulement ce message », « Cacher ce message », « Exporter ce tableau… »
		Quand je choisis « Seulement le niveau « alerte » » au clic droit sur la cellule « alerte » du tableau
		Alors les filtres posés sur le tableau sont « Niveau : alerte »
		Et la liste des incidents montre les natures « blanc », « fichier modifié »
		Quand je choisis « Cacher la nature « blanc » » au clic droit sur la cellule « blanc » du tableau
		Alors les filtres posés sur le tableau sont « Niveau : alerte », « Sauf nature : blanc »
		Et la liste des incidents montre les natures « fichier modifié »
		Et le compte des incidents est « 1 entrée »

	Scénario: Un nouvel incident que cache un filtre ne se montre pas
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Incidents »
		Et je choisis « Cacher la nature « fichier introuvable » » au clic droit sur la cellule « fichier introuvable » du tableau
		Et Machin player note l'incident « fichier introuvable » à « 2026-10-19 20:50:00 »
		Et Machin player note l'incident « flux tombé » à « 2026-10-19 20:51:00 »
		Alors la liste des incidents montre bientôt les natures « flux tombé », « blanc », « fichier modifié »
