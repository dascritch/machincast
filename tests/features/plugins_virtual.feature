# language: fr
Fonctionnalité: Les plugins virtuels
	https://github.com/dascritch/machincast/issues/374 : un plugin virtuel est une fonction du cœur que le technicien
	active ou masque. Son manifest dit « virtual » : vrai ; il n'a ni src/ ni register. Le cœur masque la fonction dans
	l'interface s'il n'est pas activé.

	https://github.com/dascritch/machincast/issues/1169 : le manifest nomme la fonction, « offers ». Le cœur ne regarde
	que les fonctions offertes, et ne connaît pas les plugins qui les offrent.

	Scénario: Un plugin virtuel activé est chargé sans code
		Étant donné le plugin virtuel « tuner », pour « Machin_interface », qui offre « feeds »
		Et les plugins activés « tuner »
		Quand « Machin_interface » charge ses plugins
		Alors les plugins virtuels chargés sont « tuner »
		Et les fonctions offertes sont « feeds »

	Scénario: Un plugin virtuel non activé masque la fonction
		Étant donné le plugin virtuel « tuner », pour « Machin_interface », qui offre « feeds »
		Quand « Machin_interface » charge ses plugins
		Alors aucun plugin n'est chargé
		Et aucune fonction n'est offerte

	Plan du scénario: Chaque plugin virtuel de MachinCast nomme sa fonction
		Alors le plugin « <plugin> » offre « <fonction> »

		Exemples:
			| plugin       | fonction      |
			| api          | api           |
			| feed         | feeds         |
			| public_title | public_titles |
			| simulation   | simulation    |
			| web_space    | web_space     |
