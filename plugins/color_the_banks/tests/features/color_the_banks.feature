# language: fr
Fonctionnalité: Une couleur par banque, choisie dans sa fiche
	En tant que technicien radio,
	je veux que les banques aient dans l'interface des couleurs différentes,
	afin de m'aider quand je dois prendre le direct.

	https://github.com/dascritch/machincast/issues/1312. Les tableaux et la frise demandent la couleur par le point
	« interface.bank_colour » : tests/features/bank_colours.feature du cœur. Ici, ce que le plugin répond, et où il se règle.

	Contexte:
		Étant donné la banque « Jingles », à la couleur « #2040c0 »
		Et la banque « Disques », sans couleur

	# ─── Ce que le plugin répond ───

	Scénario: Une banque répond sa couleur à ses cellules, une autre rien
		Alors la cellule de « Jingles » est « #2040c0 »
		Et la cellule de « Disques » n'a pas de couleur
		Et la cellule d'une banque inconnue n'a pas de couleur

	Scénario: La frise ne se colore que si on le demande
		Alors la frise de « Jingles » n'a pas de couleur
		Quand la fenêtre du plugin s'ouvre
		Et je coche « Colorer aussi la frise de l'onglet Antenne »
		Alors la frise de « Jingles » est « #2040c0 »
		Et la frise de « Disques » n'a pas de couleur
		Quand la fenêtre du plugin s'ouvre
		Alors « Colorer aussi la frise de l'onglet Antenne » est cochée

	Scénario: La base se relit toutes les 30 secondes, et aussitôt après un changement dans l'interface
		Quand la cellule de « Jingles » est « #2040c0 »
		Et un autre poste donne à « Jingles » la couleur « #c02040 »
		Alors la cellule de « Jingles » est « #2040c0 »
		Quand 30 secondes passent
		Alors la cellule de « Jingles » est « #c02040 »

	Scénario: Une base injoignable garde les couleurs connues
		Quand la cellule de « Jingles » est « #2040c0 »
		Et la base devient injoignable
		Et 30 secondes passent
		Alors la cellule de « Jingles » est « #2040c0 »

	Scénario: Une base injoignable se dit dans la fenêtre, et la case revient
		Quand la fenêtre du plugin s'ouvre
		Et la base devient injoignable
		Et je coche « Colorer aussi la frise de l'onglet Antenne »
		Alors la fenêtre dit « La couleur de la frise ne peut être enregistrée : connexion refusée »
		Et « Colorer aussi la frise de l'onglet Antenne » est décochée

	# ─── La fiche d'une banque ───

	Scénario: La fiche montre la couleur de la banque, et la retire
		Quand la fiche de « Jingles » s'ouvre
		Alors la ligne « Couleur » montre « #2040c0 », et de quoi la retirer
		Et la fiche n'est pas modifiée
		Quand je retire la couleur
		Alors la ligne « Couleur » montre « Choisir… », sans rien à retirer
		Et la fiche est modifiée
		Et la cellule de « Jingles » est « #2040c0 »
		Quand la fiche s'enregistre
		Alors la cellule de « Jingles » n'a pas de couleur

	Scénario: Une couleur se choisit
		Quand la fiche de « Disques » s'ouvre
		Alors la ligne « Couleur » montre « Choisir… », sans rien à retirer
		Quand je choisis la couleur « #80C020 »
		Alors la ligne « Couleur » montre « #80c020 », et de quoi la retirer
		Et la fiche est modifiée
		Quand la fiche s'enregistre
		Alors la cellule de « Disques » est « #80c020 »

	Scénario: Un choix abandonné ne change rien
		Quand la fiche de « Jingles » s'ouvre
		Et j'abandonne le choix de la couleur
		Alors la ligne « Couleur » montre « #2040c0 », et de quoi la retirer
		Et la fiche n'est pas modifiée

	Scénario: Une nouvelle banque n'a pas de couleur
		Quand la fiche d'une nouvelle banque s'ouvre
		Alors la ligne « Couleur » montre « Choisir… », sans rien à retirer
