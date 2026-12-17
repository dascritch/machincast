# language: fr
Fonctionnalité: Le champ de l'emoji ne dépend que d'un champ de texte et d'un formulaire
	En tant que mainteneur,
	je veux tester le champ de l'emoji sans fiche, sans base ni cœur,
	afin que le plugin ne dépende du cœur que par l'adaptateur de la fiche.

	https://github.com/dascritch/machincast/issues/909. Le champ remplace, dans la ligne « Nom interne » d'un formulaire, le
	champ du nom interne, qu'il cache, par le bouton de l'emoji et le nom sans emoji.

	Scénario: Le champ prend la place du nom interne dans son formulaire
		Étant donné un formulaire dont le nom interne est « 🌟 Publicités »
		Quand le champ de l'emoji prend la place du nom interne
		Alors le formulaire montre le champ de l'emoji dans la ligne du nom interne
		Et le nom interne du formulaire est caché
		Et le bouton de l'emoji dit « 🌟 » et le nom sans emoji « Publicités »

	Scénario: Choisir un emoji et changer le nom recompose le nom interne
		Étant donné un formulaire dont le nom interne est « Publicités »
		Et le champ de l'emoji a pris la place du nom interne
		Quand le champ choisit l'emoji « 🎺 » et le nom « Fanfare »
		Alors le nom interne du formulaire est « 🎺 Fanfare »

	Scénario: Retirer l'emoji laisse le nom seul
		Étant donné un formulaire dont le nom interne est « 🌟 Publicités »
		Et le champ de l'emoji a pris la place du nom interne
		Quand le champ retire l'emoji
		Alors le nom interne du formulaire est « Publicités »
