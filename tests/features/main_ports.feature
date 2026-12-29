# language: fr
Fonctionnalité: La fenêtre principale, sans base de données
	En tant que mainteneur de MachinCast,
	je veux que la fenêtre reçoive de quoi lire et écrire la base, sans la connaître,
	afin que la connexion ne se fasse, et ne se refasse, qu'à un seul endroit.

	https://github.com/dascritch/machincast/issues/1159. La fenêtre reçoit ses ports (machincast.interface.main_ports) :
	ces scénarios l'ouvrent sur leurs doublures, sans PostgreSQL. Machin interface les construit sur sa connexion
	(machincast.interface.main_ports_postgres).

	Scénario: Elle s'ouvre, et garantit le fil musical
		Quand la fenêtre s'ouvre sans base de données
		Alors la fenêtre annonce « Aucun fil musical : « Fil musical » est créé, permanent et sans élément ; sa liste se remplit dans sa fiche. »
		Et le fil musical « Fil musical » est dans la doublure

	Plan du scénario: Chaque genre de fiche s'ouvre sur ses ports
		Quand la fenêtre s'ouvre sans base de données
		Et j'y ouvre une nouvelle fiche « <genre> »
		Alors l'onglet ouvert s'y intitule « <titre> »

		Exemples:
			| genre    | titre             |
			| event    | Nouvel événement  |
			| sequence | Nouvelle séquence |
			| bank     | Nouvelle banque   |
			| sound    | Nouveau stream    |
			| feed     | Nouveau feed      |

	Scénario: Une fiche retenue ne se rouvre que si son élément est encore là
		Étant donné la banque « Titres » dans la doublure
		Quand la fenêtre s'ouvre sans base de données
		Et les onglets retenus y sont ceux de la banque « Titres », et d'une banque effacée
		Alors une seule fiche y est ouverte, « Banque : Titres »

	Scénario: Une base qui ne répond plus laisse un onglet fermé, et le journal dit pourquoi
		Étant donné la banque « Titres » dans la doublure
		Quand la fenêtre s'ouvre sans base de données
		Et la doublure des fiches ne répond plus, et j'y rouvre l'onglet fermé de la banque « Titres »
		Alors le journal dit « onglet « card:bank:1 » non rouvert : connexion perdue »

	Scénario: Les onglets à la demande s'ouvrent sur leurs ports
		Quand la fenêtre s'ouvre sans base de données
		Et j'y ouvre les onglets « Simulation », « Airplay », « API »
		Alors ses onglets comptent « Simulation », « Airplay », « API »

	Scénario: Ajouter des sonores à une banque passe par le choix et par les ports
		Étant donné la banque « Titres » dans la doublure
		Quand la fenêtre s'ouvre sans base de données
		Et j'y choisis d'ajouter le sonore 7 à la banque « Titres »
		Alors la fenêtre annonce « 1 sonore ajouté à 1 banque. »

	Scénario: Une base qui tarde à répondre ne fige pas la fenêtre, et ne reçoit qu'une demande à la fois
		https://github.com/dascritch/machincast/issues/1229
		Quand la fenêtre s'ouvre sans base de données
		Et la doublure perd la base, sans répondre à une nouvelle connexion
		Alors la doublure n'a reçu qu'une demande, et le cadre rouge reste
		Quand la doublure répond enfin
		Alors le cadre rouge y disparaît, et la fenêtre annonce « Base de données retrouvée. »

	Scénario: La base perdue, elle le dit au-dessus des onglets
		Quand la fenêtre s'ouvre sans base de données
		Et la doublure perd la base
		Alors le cadre rouge y dit « Base de données inaccessible. »
