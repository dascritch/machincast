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

	# ─── Le format (https://github.com/dascritch/machincast/issues/170) ───

	Plan du scénario: L'aperçu dit ce que liront les auditeurs d'un sonore fictif, à chaque frappe
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre, pour le nom public, la fiche <fiche>
		Et je saisis le nom public « <nom> », avec « <masquage> »
		Alors l'aperçu du nom public est « <aperçu> »

		Exemples:
			| fiche                   | nom                           | masquage | aperçu                                             |
			| de la banque « Pubs »   | ♪ {artiste} - {titre} - Ma Radio | affiché  | ♪ Les Gaufres Électriques - Café de Minuit - Ma Radio |
			| de la banque « Pubs »   | ♪ {artiste} - {titre} - Ma Radio | hérité   | ♪ Les Gaufres Électriques - Café de Minuit - Ma Radio |
			| de la banque « Pubs »   | ♪ {titre}                     | masqué   | (texte public de la radio)                         |
			| de la banque « Pubs »   | Vos annonceurs                | affiché  | Les Gaufres Électriques – Café de Minuit           |
			| de la banque « Pubs »   | Vos annonceurs                | masqué   | Vos annonceurs                                     |
			| d'une nouvelle séquence | {titre} !                     | affiché  | Café de Minuit !                                   |
			| d'un nouvel événement   | La Nuit : {titre}             | affiché  | La Nuit : Café de Minuit                           |

	Scénario: Le format s'enregistre tel quel, et se relit
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Et je saisis le nom public « ♪ {artiste} - {titre} - Ma Radio », avec « affiché »
		Et j'enregistre la fiche
		Alors le nom public de la banque « Pubs » en base est « ♪ {artiste} - {titre} - Ma Radio »
		Quand j'ouvre la fiche de la banque « Pubs »
		Alors l'aperçu du nom public est « ♪ Les Gaufres Électriques - Café de Minuit - Ma Radio »

	Scénario: L'icône d'aide explique les formats, et ses exemples se reprennent d'un clic
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Et je clique sur l'icône d'aide du nom public
		Alors l'aide du nom public cite « {artiste} » et « {titre} »
		Et l'aide du nom public donne les exemples :
			| format                                 | ce que lisent les auditeurs                              |
			| ♪ {artiste} - {titre} - Ma Radio | ♪ Les Gaufres Électriques - Café de Minuit - Ma Radio |
			| {titre}, par {artiste}                 | Café de Minuit, par Les Gaufres Électriques              |
			| La Matinale : {titre}                  | La Matinale : Café de Minuit                             |
			| La Matinale                            | La Matinale                                              |
		Quand je clique sur « Utiliser » pour « {titre}, par {artiste} »
		Alors le nom public de la fiche est « {titre}, par {artiste} »
		Et l'aide du nom public est fermée

	Scénario: Sans le plugin, ni l'aperçu ni l'aide ne se montrent
		Étant donné que le plugin « public_title » n'est pas activé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Alors la fiche n'a pas d'aperçu du nom public
