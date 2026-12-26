# language: fr
Fonctionnalité: Hauteur des tableaux (https://github.com/dascritch/machincast/issues/1032)
	En tant qu'utilisateur de l'interface,
	je veux voir au moins 5 lignes d'un tableau, et l'agrandir au besoin,
	afin de comprendre qu'il y en a plusieurs, même sur un écran encombré.

	# legibility.feature vérifie les 5 lignes dans chaque écran, chaque fenêtre et chaque plugin.

	# ─── Au moins 5 lignes ─────────────────────────────────────

	Plan du scénario: <genre> montre 5 lignes entières, même dans une fenêtre trop basse
		Étant donné une page qui défile, avec <genre> de <lignes> lignes, entre deux explications
		Quand sa fenêtre fait 400 × 150 pixels
		Alors son tableau montre au moins 5 lignes, sans compter ses titres ni sa barre de défilement

		Exemples:
			| genre      | lignes |
			| un tableau | 50     |
			| un tableau | 0      |
			| un arbre   | 50     |
			| une liste  | 50     |
			| une liste  | 0      |

	Scénario: Une hauteur au plus, fixée par un écran, laisse voir 5 lignes
		Étant donné une page qui défile, avec une liste de 50 lignes, entre deux explications
		Et sa liste est limitée à 30 pixels de haut
		Quand sa fenêtre fait 400 × 150 pixels
		Alors son tableau montre au moins 5 lignes, sans compter ses titres ni sa barre de défilement

	Scénario: Les 5 lignes suivent la police
		Étant donné une page qui défile, avec un arbre de 50 lignes, entre deux explications
		Et sa fenêtre fait 400 × 150 pixels
		Quand la police de son tableau double
		Alors son tableau montre au moins 5 lignes, sans compter ses titres ni sa barre de défilement

	# ─── Agrandir un tableau ───────────────────────────────────

	Scénario: Tirer la poignée sous un tableau l'agrandit, et la page défile d'autant
		Étant donné une page qui défile, avec un tableau de 50 lignes, entre deux explications
		Et sa fenêtre fait 400 × 300 pixels
		Alors une poignée est sous son tableau, avec l'infobulle « Tirer pour changer la hauteur du tableau ; double-clic pour la hauteur d'origine »
		Quand je tire la poignée de 200 pixels vers le bas
		Alors son tableau a 200 pixels de plus
		Et la page défile en hauteur, de 200 pixels de plus

	Scénario: Tirer la poignée vers le haut ne descend pas sous 5 lignes
		Étant donné une page qui défile, avec un tableau de 50 lignes, entre deux explications
		Et sa fenêtre fait 400 × 300 pixels
		Quand je tire la poignée de 500 pixels vers le haut
		Alors son tableau montre au moins 5 lignes, sans compter ses titres ni sa barre de défilement

	Scénario: Un double-clic sur la poignée rend la hauteur d'origine
		Étant donné une page qui défile, avec un tableau de 50 lignes, entre deux explications
		Et sa fenêtre fait 400 × 300 pixels
		Quand je tire la poignée de 200 pixels vers le bas
		Et je double-clique sur la poignée
		Alors son tableau a retrouvé sa hauteur

	Scénario: La hauteur choisie est gardée à la prochaine ouverture
		Étant donné une page qui défile, avec un tableau de 50 lignes, entre deux explications
		Et sa fenêtre fait 400 × 300 pixels
		Quand je tire la poignée de 200 pixels vers le bas
		Et la même page s'ouvre de nouveau
		Alors son tableau a 200 pixels de plus

	Scénario: La liste de suggestions d'un champ n'a pas de poignée
		Étant donné une page qui défile, avec un champ qui suggère des noms
		Alors elle n'a aucune poignée

	Scénario: Un tableau caché cache sa poignée
		Étant donné une page qui défile, avec un tableau de 50 lignes, entre deux explications
		Et sa fenêtre fait 400 × 300 pixels
		Quand la page cache son tableau
		Alors aucune poignée n'est montrée
