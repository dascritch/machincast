# language: fr
Fonctionnalité: Prise en main : les écrans vides expliquent les concepts avant de les activer
	En tant que coordinateur d'antenne,
	je veux comprendre les concepts avant de les activer,
	afin de comprendre ce que je fais.

	https://github.com/dascritch/machincast/issues/882. Tant qu'aucun élément d'un genre n'existe, son onglet remplace son
	tableau par une invitation centrée : un texte qui dit à quoi sert le genre, et des boutons qui créent le premier élément.
	L'onglet Calendrier n'existe qu'une fois un événement borné dans le temps créé : avant, le menu « Affichage » l'ouvre,
	avec une question qui explique la grille.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-15 08:00:00 »
		Et le lancement ne crée aucun événement

	# ─── Antenne ───────────────────────────────────────────────

	Scénario: Sans événement, l'onglet Antenne n'affiche que son invitation
		Quand la fenêtre de l'interface s'ouvre
		Alors l'onglet « Antenne » montre l'invitation « Pour commencer à construire votre antenne, il vous faut au moins un fil de programmation continu, et probablement une banque de sonores. »
		Et l'invitation de l'onglet « Antenne » demande « Par où souhaitez-vous commencer ? »
		Et l'invitation de l'onglet « Antenne » propose « ➕ Créer un premier événement pour la programmation continue », « ➕ Créer une banque de sonores »
		Et l'onglet « Antenne » ne montre pas son écran par défaut

	Scénario: Avec un événement, l'onglet Antenne montre son écran par défaut
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Alors l'onglet « Antenne » n'a pas d'invitation
		Et l'onglet « Antenne » montre l'écran par défaut

	Scénario: Le premier bouton de l'Antenne ouvre un fil de programmation continue
		Quand la fenêtre de l'interface s'ouvre
		Et je clique sur « ➕ Créer un premier événement pour la programmation continue »
		Alors l'onglet ouvert est « Nouvel événement »
		Et la priorité de la fiche est « Fil musical »

	Scénario: Le second bouton de l'Antenne ouvre une nouvelle banque
		Quand la fenêtre de l'interface s'ouvre
		Et je clique sur « ➕ Créer une banque de sonores »
		Alors l'onglet ouvert est « Nouvelle banque »

	Scénario: L'invitation de l'Antenne disparaît quand un événement existe, à la relecture
		Quand la fenêtre de l'interface s'ouvre
		Et un autre poste ajoute le fil musical « Continue »
		Et j'appuie sur « F5 »
		Alors l'onglet « Antenne » n'a pas d'invitation
		Et l'onglet « Antenne » montre l'écran par défaut

	Scénario: Une base injoignable laisse l'Antenne comme avec un événement, et le journal le dit
		https://github.com/dascritch/machincast/issues/1159
		Quand la fenêtre de l'interface s'ouvre
		Et la base devient injoignable pour l'interface
		Et j'appuie sur « F5 »
		Alors l'onglet « Antenne » n'a pas d'invitation
		Et le journal dit « liste des événements illisible : the connection is closed »

	# ─── Événements ────────────────────────────────────────────

	Scénario: Sans événement, l'onglet Événements remplace son tableau par une invitation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors l'onglet « Événements » montre l'invitation « Ici, vous gérez les événements de votre antenne. Votre programmation hors émissions, les émissions régulières, les événements spéciaux et les gestions d'incidents techniques. »
		Et l'invitation de l'onglet « Événements » demande « Que souhaitez-vous créer en premier ? »
		Et l'invitation de l'onglet « Événements » propose « ➕ La programmation continue », « ➕ Une émission régulière », « ➕ Un événement vierge »
		Et le tableau de l'onglet « Événements » est caché

	Plan du scénario: Chaque bouton de l'invitation des événements ouvre une fiche préremplie
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « <bouton> »
		Alors l'onglet ouvert est « Nouvel événement »
		Et la priorité de la fiche est « <priorite> »

		Exemples:
			| bouton                       | priorite    |
			| ➕ La programmation continue | Fil musical |
			| ➕ Une émission régulière    | Émission    |
			| ➕ Un événement vierge       | Émission    |

	Scénario: Un événement existant remplace l'invitation par le tableau
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors l'onglet « Événements » n'a pas d'invitation
		Et le tableau de l'onglet « Événements » est visible

	# ─── Banques, séquences, feeds ─────────────────────────────

	Scénario: Sans banque, l'onglet Banques remplace son tableau par une invitation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors l'onglet « Banques » montre l'invitation « Ici, vous gérez les banques de sonores. Une banque permet de piocher aléatoirement ou non dans un groupe de sonores, en général placés dans un répertoire. »
		Et l'invitation de l'onglet « Banques » demande « Quand vous appelez une banque dans un événement ou une séquence, un seul sonore est diffusé. »
		Et l'invitation de l'onglet « Banques » demande « Pour commencer, créez au moins une banque pour votre programmation continue. »
		Et l'invitation de l'onglet « Banques » propose « ➕ Créer une banque »
		Et le tableau de l'onglet « Banques » est caché

	Scénario: Le bouton de l'invitation des banques ouvre une nouvelle banque
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « ➕ Créer une banque »
		Alors l'onglet ouvert est « Nouvelle banque »

	Scénario: Sans séquence, l'onglet Séquences remplace son tableau par une invitation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Alors l'onglet « Séquences » montre l'invitation « Ici, vous gérez les séquences, qui permettent de construire des éléments de programmation récurrents et complexes avec des sonores et des banques. Par exemple pour enchaîner un identifiant de station radio, puis un partenariat, puis une bande-annonce d'émission. »
		Et l'invitation de l'onglet « Séquences » demande « Si la fonctionnalité vous intéresse, commencez par créer une séquence. »
		Et l'invitation de l'onglet « Séquences » propose « ➕ Créer une séquence »
		Et le tableau de l'onglet « Séquences » est caché

	Scénario: Le bouton de l'invitation des séquences ouvre une nouvelle séquence
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Et je clique sur « ➕ Créer une séquence »
		Alors l'onglet ouvert est « Nouvelle séquence »

	Scénario: Sans feed, l'onglet Feeds remplace son tableau par une invitation
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Alors l'onglet « Feeds » montre l'invitation « Ici, vous gérez l'insertion de feeds externes, sous forme de streaming ou d'entrées par la carte son. »
		Et l'invitation de l'onglet « Feeds » demande « Si la fonctionnalité vous intéresse, commencez par créer un feed. »
		Et l'invitation de l'onglet « Feeds » propose « ➕ Créer un feed »
		Et le tableau de l'onglet « Feeds » est caché

	Scénario: Le bouton de l'invitation des feeds ouvre un nouveau feed
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et je clique sur « ➕ Créer un feed »
		Alors l'onglet ouvert est « Nouveau feed »

	Scénario: Une banque existante remplace l'invitation par le tableau
		Étant donné la banque « Publicité », aléatoire, sans nom public, avec aucun sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors l'onglet « Banques » n'a pas d'invitation
		Et le tableau de l'onglet « Banques » est visible

	Scénario: Un filtre sans résultat garde le tableau, pas l'invitation
		Étant donné la banque « Publicité », aléatoire, sans nom public, avec aucun sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je filtre la liste par « zzz »
		Alors l'onglet « Banques » n'a pas d'invitation
		Et le tableau de l'onglet « Banques » est visible

	# ─── Calendrier ────────────────────────────────────────────

	Scénario: Sans événement borné, l'onglet Calendrier n'est pas ouvert
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Le menu Affichage appelle le Calendrier et lui souhaite la bienvenue
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Grille horaire » dans le menu « Affichage »
		Alors l'onglet ouvert est « Calendrier »
		Et l'information dit « Bienvenue dans la grille horaire de vos événements. Cliquez un horaire pour créer un événement. »

	Scénario: Avec un événement borné, l'onglet Calendrier est ouvert, sans explication
		Étant donné les événements :
			| name   | public_name | priority | starts_at        | ends_at          | days |
			| Matin  |             | show     | 2026-12-16 07:00 | 2026-12-16 08:00 |      |
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Quand je choisis « Ouvrir l'onglet Grille horaire » dans le menu « Affichage »
		Alors l'onglet ouvert est « Calendrier »
		Et aucune information n'est donnée

	Scénario: L'onglet Calendrier apparaît à la relecture qui suit la création d'un événement borné
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Et un autre poste ajoute l'émission « Matin » du 2026-12-16, de 07:00 à 08:00
		Et j'appuie sur « F5 »
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
