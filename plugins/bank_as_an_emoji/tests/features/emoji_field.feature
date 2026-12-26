# language: fr
Fonctionnalité: Le nom interne et le champ de l'emoji, sans fiche ni base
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

	# ─── Le nom interne ────────────────────────────────────

	Plan du scénario: L'emoji d'un nom interne est le pictogramme qui le commence, suivi d'une espace
		Alors le nom interne « <nom> » a l'emoji « <emoji> » et le nom « <reste> »

		Exemples:
			| nom              | emoji | reste             |
			| 🌟 Publicités    | 🌟    | Publicités        |
			| ☀️ Matinale      | ☀️    | Matinale          |
			| 🇫🇷 Chanson      | 🇫🇷    | Chanson           |
			| 👩‍🔧 Atelier       | 👩‍🔧    | Atelier           |
			| 👍🏽 Bravo         | 👍🏽    | Bravo             |
			| Publicités       |       | Publicités        |
			| 🌟Publicités     |       | 🌟Publicités      |
			| Top 🌟 Hits      |       | Top 🌟 Hits       |

	# ─── Le choix d'un emoji ───────────────────────────────

	Scénario: Un nom sans emoji a un bouton « Emoji… », et rien à retirer
		Étant donné un formulaire dont le nom interne est « Jingles »
		Quand le champ de l'emoji prend la place du nom interne
		Alors le bouton de l'emoji montre « Emoji… »
		Et « Retirer l'emoji » est inactif
		Et le nom interne éditable est « Jingles »

	Scénario: Le bouton de l'emoji ouvre le sélecteur d'emojis de KDE, et l'emoji qu'il copie va au nom interne
		Étant donné le sélecteur d'emojis de KDE installé
		Et un formulaire dont le nom interne est « Jingles »
		Et le champ de l'emoji a pris la place du nom interne
		Quand je clique sur le bouton de l'emoji
		Alors le sélecteur d'emojis de KDE est lancé
		Quand il copie « 📢 » dans le presse-papiers
		Alors le bouton de l'emoji montre « 📢 »
		Et le nom interne du formulaire est « 📢 Jingles »

	Scénario: Chaque emoji copié remplace le précédent, et ce qui n'est pas un emoji est ignoré
		Étant donné le sélecteur d'emojis de KDE installé
		Et un formulaire dont le nom interne est « Jingles »
		Et le champ de l'emoji a pris la place du nom interne
		Quand je clique sur le bouton de l'emoji
		Et il copie « 📢 » dans le presse-papiers
		Et il copie « 👩‍🔧 » dans le presse-papiers
		Et le presse-papiers reçoit « un texte »
		Alors le bouton de l'emoji montre « 👩‍🔧 »

	Scénario: Un emoji copié hors d'un choix est ignoré
		Étant donné le sélecteur d'emojis de KDE installé
		Et un formulaire dont le nom interne est « Jingles »
		Et le champ de l'emoji a pris la place du nom interne
		Quand le presse-papiers reçoit « 📢 »
		Alors le bouton de l'emoji montre « Emoji… »
		Quand je clique sur le bouton de l'emoji
		Et le choix se termine, dix minutes après
		Et il copie « 📢 » dans le presse-papiers
		Alors le bouton de l'emoji montre « Emoji… »

	Scénario: Sans le sélecteur de KDE, le bouton ouvre une grille d'emojis
		Étant donné le sélecteur d'emojis de KDE absent
		Et un formulaire dont le nom interne est « Jingles »
		Et le champ de l'emoji a pris la place du nom interne
		Quand je clique sur le bouton de l'emoji
		Alors la grille d'emojis s'ouvre
		Quand je choisis « 📢 » dans la grille
		Alors la grille d'emojis est fermée
		Et le bouton de l'emoji montre « 📢 »

	Scénario: Dans la grille, un autre emoji se colle ; un texte qui n'en est pas un est ignoré
		Étant donné le sélecteur d'emojis de KDE absent
		Et un formulaire dont le nom interne est « Jingles »
		Et le champ de l'emoji a pris la place du nom interne
		Quand je clique sur le bouton de l'emoji
		Et je colle « ab » dans la grille, puis Entrée
		Alors la grille d'emojis s'ouvre
		Et le bouton de l'emoji montre « Emoji… »
		Quand je colle « 👩‍🔧 » dans la grille, puis Entrée
		Alors le nom interne du formulaire est « 👩‍🔧 Jingles »

	# ─── Le plugin ─────────────────────────────────────────

	Plan du scénario: Le plugin ne s'abonne qu'au point de la fiche d'une banque, dans Machin interface
		Quand le plugin de la banque en emoji s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                 |
			| Machin_interface | « interface.bank_card » |
			| Machin_webserver  | aucun point            |
			| Machin_player    | aucun point            |
