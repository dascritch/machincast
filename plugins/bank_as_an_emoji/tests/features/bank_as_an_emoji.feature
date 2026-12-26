# language: fr
Fonctionnalité: La banque en emoji : un emoji au début du nom interne d'une banque, choisi dans sa fiche
	En tant que technicien radio,
	je veux que le nom interne de la banque commence par un emoji,
	afin de la reconnaître d'un coup d'œil dans les tableaux d'airplay et des sonores à venir.

	https://github.com/dascritch/machincast/issues/505. L'emoji est rangé dans les premiers caractères du nom interne,
	suivi d'une espace : « 🌟 Publicités ». Dans la fiche de la banque, le nom interne éditable ne le montre pas : il est
	précédé du bouton de l'emoji, qui ouvre le sélecteur d'emojis de KDE, plasma-emojier : il copie l'emoji choisi
	dans le presse-papiers, d'où la fiche le prend. Sans lui, le bouton ouvre une grille d'emojis. Les tableaux, qui
	montrent le nom interne, montrent l'emoji avec lui.

	Ici, la fiche de la banque, sur la base de test ; le nom interne, le choix d'un emoji et la grille se jouent sans base
	dans emoji_field.feature (https://github.com/dascritch/machincast/issues/909).

	Contexte:
		Étant donné les banques « 🌟 Publicités » et « Jingles »
		Et le plugin de la banque en emoji, chargé

	# ─── La fiche de la banque ─────────────────────────────

	Scénario: La fiche montre le bouton de l'emoji, puis le nom interne sans son emoji
		Quand j'ouvre la fiche de la banque « 🌟 Publicités »
		Alors le bouton de l'emoji montre « 🌟 »
		Et le nom interne éditable est « Publicités »
		Et le champ du nom interne de la fiche est caché
		Et le bouton de l'emoji est devant le nom interne, dans la ligne « Nom interne »
		Et la fiche n'est pas modifiée

	Scénario: Le raccourci du libellé « Nom interne » va au nom sans emoji
		Quand j'ouvre la fiche de la banque « Jingles »
		Et le raccourci du libellé « Nom interne » donne le focus à son champ
		Alors le nom interne éditable a le focus

	Scénario: Choisir un emoji le met au début du nom interne enregistré
		Quand j'ouvre la fiche de la banque « Jingles »
		Et je choisis l'emoji « 📢 »
		Alors la fiche est modifiée
		Quand j'enregistre la fiche
		Alors la banque « 📢 Jingles » est en base, et « Jingles » n'y est plus

	Scénario: Changer le nom garde l'emoji
		Quand j'ouvre la fiche de la banque « 🌟 Publicités »
		Et je remplace le nom interne éditable par « Réclames »
		Et j'enregistre la fiche
		Alors la banque « 🌟 Réclames » est en base, et « 🌟 Publicités » n'y est plus

	Scénario: « Retirer l'emoji » le retire du nom interne
		Quand j'ouvre la fiche de la banque « 🌟 Publicités »
		Et je clique sur « Retirer l'emoji »
		Et j'enregistre la fiche
		Alors la banque « Publicités » est en base, et « 🌟 Publicités » n'y est plus

	Scénario: Un emoji sans nom ne fait pas un nom : la fiche demande le nom interne
		Quand j'ouvre la fiche de la banque « 🌟 Publicités »
		Et je remplace le nom interne éditable par « »
		Et j'enregistre la fiche
		Alors la fiche dit l'erreur « Le nom interne est obligatoire. »
		Et la banque « 🌟 Publicités » est toujours en base

	Scénario: La copie d'une banque garde son emoji
		Quand j'ouvre la copie de la banque « 🌟 Publicités »
		Alors le bouton de l'emoji montre « 🌟 »
		Et le nom interne éditable est « Publicités (copie) »

	Scénario: Annuler rend l'emoji et le nom enregistrés
		Quand j'ouvre la fiche de la banque « 🌟 Publicités »
		Et je choisis l'emoji « 📢 »
		Et j'annule la fiche
		Alors le bouton de l'emoji montre « 🌟 »
		Et la fiche n'est pas modifiée

	Scénario: La fiche d'une banque supprimée fige le sélecteur et le nom
		Étant donné la banque « Jingles » supprimée
		Quand j'ouvre la fiche de la banque « Jingles »
		Alors le bouton de l'emoji et le nom interne éditable sont figés
