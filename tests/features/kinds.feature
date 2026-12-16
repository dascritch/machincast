# language: fr
Fonctionnalité: L'interface ne montre que les genres que la base justifie
	En tant que coordinateur d'une petite antenne,
	je veux ne pas voir de colonnes, de lignes ni de menus pour ce que je n'ai pas créé,
	afin de lire un écran sans bruit.

	https://github.com/dascritch/machincast/issues/898. Sans séquence, ou avec moins de deux événements ou de deux
	banques, le genre n'a pas de colonne dans les tableaux (Antenne, incidents), pas de ligne pour le sonore en
	cours et le suivant, et ses entrées sont absentes des menus de l'antenne. Une séquence suffit à montrer les
	séquences ; il faut deux événements, ou deux banques, pour les distinguer.
	Les textes des écrans vides se lisent sur toute leur hauteur.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-15 08:00:00 »
		Et le lancement ne crée aucun événement
		Et le fil musical « Fil »

	Scénario: Avec un événement, sans séquence ni banque, les colonnes de ces genres sont absentes
		Quand la fenêtre de l'interface s'ouvre
		Alors le tableau de l'onglet « Antenne » n'a pas les colonnes « Événement », « Séquence », « Banque »
		Et l'onglet « Antenne » n'a pas les lignes « Événement », « Séquence », « Banque » du sonore en cours et du suivant
		Et le menu de diffusion cache les entrées de l'événement, de la séquence et de la banque
		Et l'écran des incidents n'a pas les colonnes « Banque », « Événement »

	Scénario: Une séquence montre les séquences, rien d'autre
		Étant donné la séquence « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Alors le tableau de l'onglet « Antenne » a la colonne « Séquence »
		Et le tableau de l'onglet « Antenne » n'a pas les colonnes « Événement », « Banque »
		Et l'onglet « Antenne » a la ligne « Séquence » du sonore en cours
		Et le menu de diffusion montre les entrées de la séquence

	Scénario: Deux événements montrent les événements
		Étant donné le fil musical « Second »
		Quand la fenêtre de l'interface s'ouvre
		Alors le tableau de l'onglet « Antenne » a la colonne « Événement »
		Et le menu de diffusion montre les entrées de l'événement
		Et l'écran des incidents a la colonne « Événement »

	Scénario: Deux banques montrent les banques
		Étant donné les banques « Pubs », « Jingles »
		Quand la fenêtre de l'interface s'ouvre
		Alors le tableau de l'onglet « Antenne » a la colonne « Banque »
		Et l'onglet « Antenne » a la ligne « Banque » du sonore en cours
		Et l'écran des incidents a la colonne « Banque »

	Scénario: Une colonne cachée par le compte reste cachée quand son genre revient
		Étant donné les banques « Pubs », « Jingles »
		Quand la fenêtre de l'interface s'ouvre
		Et le compte cache la colonne « Banque » du tableau de l'onglet « Antenne »
		Et une banque est effacée de la base
		Et les genres sont relus
		Alors le tableau de l'onglet « Antenne » n'a pas les colonnes « Banque »
		Quand un autre poste ajoute la banque « Radio »
		Et les genres sont relus
		Alors le tableau de l'onglet « Antenne » n'a pas les colonnes « Banque »

	Scénario: Une colonne que le compte n'a pas cachée revient avec son genre
		Étant donné la banque « Pubs »
		Quand la fenêtre de l'interface s'ouvre
		Alors le tableau de l'onglet « Antenne » n'a pas les colonnes « Banque »
		Quand un autre poste ajoute la banque « Jingles »
		Et les genres sont relus
		Alors le tableau de l'onglet « Antenne » a la colonne « Banque »

	Scénario: Les textes des écrans vides se lisent sur toute leur hauteur
		Quand un écran vide « séquences » s'affiche dans une fenêtre de 900 pixels de large
		Alors chaque paragraphe de l'écran vide a toute la hauteur que sa largeur demande
