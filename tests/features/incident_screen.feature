# language: fr
Fonctionnalité: Écran des incidents, sans base de données
	En tant que technicien d'antenne,
	je veux filtrer les incidents, montrer les informations et voir arriver les nouvelles entrées sans perdre ma place,
	afin de suivre une panne pendant que je la lis.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit la base par un port,
	machincast.interface.incidents_repository : ces scénarios lui en donnent la doublure. Ses liens vers les fiches et son
	onglet, dans la fenêtre de l'interface et sur la base de test, sont dans incidents.feature.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et le log en mémoire :
			| logged_at           | level    | kind                | message                            |
			| 2026-10-19 20:10:00 | info     | démarrage           | Machin player démarre              |
			| 2026-10-19 20:20:00 | warning  | fichier modifié     | taille changée depuis l'indexation |
			| 2026-10-19 20:30:00 | incident | fichier introuvable | /srv/pubs/spot.flac                |
			| 2026-10-19 20:40:00 | warning  | blanc               | rien à diffuser                    |

	Scénario: Les informations se montrent sur demande
		Quand l'écran des incidents s'affiche
		Et je coche « Montrer aussi les informations »
		Alors la liste des incidents montre les natures « blanc », « fichier introuvable », « fichier modifié », « démarrage »
		Et le compte des incidents est « 4 entrées »
		Quand je décoche « Montrer aussi les informations »
		Alors la liste des incidents montre les natures « blanc », « fichier introuvable », « fichier modifié »

	Scénario: Le filtre garde les entrées dont une colonne contient le texte, sans tenir compte des accents
		Quand l'écran des incidents s'affiche
		Et je tape « fichier modifie » dans le filtre des incidents
		Alors la liste des incidents montre les natures « fichier modifié »
		Et le compte des incidents est « 1 entrée sur 3 »

	Scénario: Un nouvel incident respecte le filtre et les informations masquées
		Quand l'écran des incidents s'affiche
		Et je tape « flux » dans le filtre des incidents
		Et Machin player note l'information « démarrage » à « 2026-10-19 20:49:00 »
		Et Machin player note l'incident « blanc » à « 2026-10-19 20:50:00 »
		Et Machin player note l'incident « flux tombé » à « 2026-10-19 20:51:00 »
		Alors la liste des incidents montre bientôt les natures « flux tombé »
		Et le compte des incidents est « 1 entrée sur 5 »

	Scénario: Un nouvel incident ne déplace ni la ligne choisie, ni l'endroit où je lis
		Étant donné 100 alertes « élément sauté » dans le log en mémoire, une par minute depuis « 2026-10-18 08:00:00 »
		Quand l'écran des incidents s'affiche
		Et je descends dans la liste des incidents, et j'y choisis une ligne
		Et Machin player note l'incident « flux tombé » à « 2026-10-19 20:50:00 »
		Alors la liste des incidents commence bientôt par la nature « flux tombé »
		Et la même ligne est choisie, et les mêmes lignes sont à l'écran

	Scénario: Une base qui ne répond plus laisse la liste, sans remplir le journal
		Quand l'écran des incidents s'affiche
		Et la base ne répond plus à l'écran des incidents
		Alors le compte des incidents est « 3 entrées »
		Et le journal n'a aucune erreur

	Scénario: Sans alerte ni incident, l'écran le dit
		Étant donné le log en mémoire est vide
		Quand l'écran des incidents s'affiche
		Alors le compte des incidents est « aucune entrée »

	Scénario: Seules les 500 entrées les plus récentes sont montrées
		Étant donné 501 alertes « élément sauté » dans le log en mémoire, une par minute depuis « 2026-10-18 08:00:00 »
		Quand l'écran des incidents s'affiche
		Alors le compte des incidents est « 500 entrées, les plus récentes »
		Et la liste des incidents commence par la nature « blanc »

	Scénario: Relu, l'écran garde ses entrées si la base ne répond pas, et le journal le dit
		Quand l'écran des incidents s'affiche
		Et la base ne répond plus à l'écran des incidents
		Et l'écran des incidents se relit
		Alors le compte des incidents est « 3 entrées »
		Et le journal a l'erreur « écran des incidents illisible : connexion perdue »
