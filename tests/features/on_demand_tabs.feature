# language: fr
Fonctionnalité: Onglets ouverts à la demande
	En tant que programmateur de l'antenne,
	je veux que les onglets « Sonores » et « Feeds » ne s'ouvrent que quand je les demande,
	afin que la fenêtre ne montre au lancement que ce dont j'ai besoin chaque jour.

	https://github.com/dascritch/machincast/issues/180. Le menu « Affichage » ouvre chacun de ces onglets, ou le ramène
	au premier plan. « Sonores » et « Feeds » s'ouvrent directement à droite de l'onglet ouvert, comme tout onglet
	(https://github.com/dascritch/machincast/issues/405). Le calendrier, nommé « Grille horaire » dans le menu, est un onglet fixe depuis
	https://github.com/dascritch/machincast/issues/307 : le menu le ramène au premier plan.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et les événements :
			| name        | public_name | priority               | starts_at | ends_at | days |
			| Fil de jour |             | background_programming |           |         |      |
		Et les sonores :
			| artist      | title         | type | state  | duration | location                      |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/jingles/hiver/cafe.flac  |
			| Aube        | Matin clair   | file | active | 200      | /srv/jingles/hiver/matin.flac |
		Et la grille a un événement borné

	Scénario: Au lancement, ni les sonores ni les feeds ne sont ouverts
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Et aucun onglet n'a de bouton de fermeture
		Et le menu « Affichage » a les entrées :
			| entrée                         | état     | raccourci    | infobulle |
			| Rechercher…                    | active   | Ctrl+F       |           |
			| Ouvrir l'onglet Sonores        | active   |              |           |
			| Ouvrir l'onglet Feeds          | active   |              |           |
			| Ouvrir l'onglet Grille horaire | active   |              |           |
			| Ouvrir l'onglet Simulation     | active   |              |           |
			| Ouvrir l'onglet Airplay        | active   |              |           |
			| Ouvrir l'onglet API            | active   |              |           |
			| Pré-écoute…                    | active   |              |           |
			| —                              |          |              |           |
			| Rouvrir l'onglet fermé         | inactive | Ctrl+Shift+T |           |
			| Onglets fermés récemment       | inactive |              |           |

	Scénario: Les onglets demandés s'ouvrent à droite de l'onglet ouvert, et se ferment
		https://github.com/dascritch/machincast/issues/405

		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Feeds » dans le menu « Affichage »
		Alors l'onglet ouvert est « Feeds »
		Quand je choisis « Ouvrir l'onglet Grille horaire » dans le menu « Affichage »
		Alors l'onglet ouvert est « Calendrier »
		Quand je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Alors l'onglet ouvert est « Sonores »
		Et la fenêtre a les onglets « Antenne », « Feeds », « Calendrier », « Sonores », « Événements », « Séquences », « Banques », « Incidents »
		Et seuls les onglets « Feeds », « Sonores » ont un bouton de fermeture
		Quand je ferme l'onglet « Sonores »
		Et je ferme l'onglet « Feeds »
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Un onglet déjà ouvert revient au premier plan, sans second onglet
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et j'ouvre l'onglet « Antenne »
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Alors l'onglet ouvert est « Sonores »
		Et la fenêtre a les onglets « Antenne », « Sonores », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Une liste fermée puis rouverte garde son filtre et se relit
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et je tape « Matin » dans le filtre de la liste
		Et je ferme l'onglet « Sonores »
		Et le sonore « Nuit claire » est ajouté en base
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Alors la liste montre les titres « Matin clair »
		Quand j'efface le filtre de la liste
		Alors la liste montre les titres « Matin clair », « Café à minuit », « Nuit claire »

	Scénario: Fermer un onglet ramène au précédent, sans lire la liste de l'onglet voisin
		https://github.com/dascritch/machincast/issues/1009 : cet onglet passait au premier plan, et se lisait pour rien.

		Étant donné la séquence « Habillage », sans nom public, avec rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Sonores », « Séquences », « Banques », « Incidents »
		Quand je ferme l'onglet « Sonores »
		Alors l'onglet ouvert est « Événements »
		Et la liste de l'onglet « Séquences » n'a pas été lue

	Scénario: Les raccourcis suivent les onglets ouverts
		https://github.com/dascritch/machincast/issues/192

		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Shift+F6 »
		Alors l'onglet ouvert est « Incidents »
		Quand j'appuie sur « Shift+F5 »
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et j'appuie sur « Shift+F7 »
		Alors l'onglet ouvert est « Incidents »

	Scénario: Libérée, la fenêtre emporte ses listes à la demande, qu'elles aient été ouvertes ou non
		https://github.com/dascritch/machincast/issues/262 : « Sonores » et « Feeds » sont créées dès le lancement,
		sans onglet ; elles appartiennent à la fenêtre, et ne lui survivent pas.

		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et je ferme l'onglet « Sonores »
		Et la fenêtre de l'interface se ferme, et se libère
		Alors aucune liste de la fenêtre ne lui survit
