# language: fr
Fonctionnalité: Le plugin virtuel « public_title » : modifier l'artiste et le titre montrés au public
	En tant que technicien radio,
	je veux masquer le titrage public quand ma radio n'en change pas,
	afin de simplifier les fiches et de ne pas perdre ses utilisateurs.

	https://github.com/dascritch/machincast/issues/374. Le plugin n'a pas de code : la fonction reste dans le cœur,
	dont les fiches de sonore, de banque, de séquence et d'événement n'offrent le choix du masquage de l'artiste et
	du titre, et le nom public qui les remplace, que si le plugin est activé. Aucune donnée ne prouve que la fonction
	sert : le plugin est désactivé par défaut, et à cocher. Les valeurs déjà saisies sont conservées.
	Les scénarios des fiches, qui y touchent, activent le plugin dans leur contexte.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et les sonores :
			| artist | title | type | state  | duration | location                   |
			|        | Spot  | file | active | 30       | /srv/pubs/spot.flac        |
		Et la banque « Pubs », séquentielle, de nom public « Radio Thune », avec « Spot »

	Scénario: Sans le plugin, la fiche d'une banque n'offre ni le masquage ni le nom public
		Étant donné que le plugin « public_title » n'est pas activé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Alors la fiche n'offre ni le masquage ni le nom public
		Et le manifest du plugin « public_title » est virtuel

	Scénario: Sans le plugin, la fiche d'un sonore n'offre pas le masquage
		Étant donné que le plugin « public_title » n'est pas activé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Spot »
		Alors la fiche n'offre pas le masquage

	Scénario: Avec le plugin, la fiche d'une banque offre le masquage et le nom public
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Alors la fiche offre le masquage et le nom public

	Scénario: Avec le plugin, la fiche d'un sonore offre le masquage
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Spot »
		Alors la fiche offre le masquage
