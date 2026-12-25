# language: fr
Fonctionnalité: Tableau d'une recherche
	En tant que programmateur de l'antenne,
	je veux un tableau qui suive ma dernière frappe,
	afin que la recherche ne me fasse jamais attendre pour rien.

	https://github.com/dascritch/machincast/issues/1005, spec § 8.2. L'onglet Recherche et la liste des sonores montrent
	leurs lignes par le même tableau (machincast.interface.found_table). Ces scénarios lui donnent une doublure de la base,
	qui le fait attendre, échoue, ou change entre deux pages.

	Contexte:
		Étant donné un tableau de recherche sur 1200 sonores, de « Spot 0001 » à « Spot 1200 »

	Scénario: Une frappe rapide ne lance jamais deux recherches à la fois, et ne montre que la dernière
		Étant donné la doublure fait attendre ses réponses
		Quand le tableau cherche coup sur coup « s », « sp », « spot », « spot 12 »
		Et la doublure répond
		Alors le tableau montre « Spot 1200 »
		Et il n'a rien montré d'autre
		Et la doublure n'a jamais eu deux recherches à la fois

	Scénario: Une recherche remplacée avant d'avoir commencé ne part jamais
		Étant donné la doublure fait attendre ses réponses, même à une recherche arrêtée
		Quand le tableau cherche coup sur coup « s », « sp », « spot », « spot 12 »
		Et la doublure répond
		Alors la doublure n'a reçu que « s », « spot 12 »

	Scénario: Un tableau fermé pendant sa recherche ne reçoit rien
		Étant donné la doublure fait attendre ses réponses
		Quand le tableau cherche coup sur coup « spot 12 »
		Et le tableau se ferme
		Et la doublure répond
		Alors le tableau a 0 ligne

	Scénario: Un tri choisi avant toute recherche vaut pour la première
		Quand le tableau se trie par sa colonne 1, à l'envers
		Alors la doublure n'a reçu aucune recherche
		Quand le tableau cherche « spot »
		Alors le tableau a 500 lignes, la première « Spot 1200 »

	Scénario: Un élément renommé entre deux pages ne se montre pas deux fois
		https://github.com/dascritch/machincast/issues/567 : renommé, il se place après les éléments déjà montrés.
		Quand le tableau cherche « spot »
		Et « Spot 0001 » est renommé « Spot 9999 »
		Et le tableau se lit jusqu'au bout
		Alors le tableau a 1200 lignes, la première « Spot 0001 »

	Scénario: Une suite qui a disparu ne laisse pas le tableau l'attendre
		Quand le tableau cherche « spot »
		Et les sonores après « Spot 0500 » sont retirés
		Et le tableau se lit jusqu'au bout
		Alors le tableau a 500 lignes, la première « Spot 0001 »

	Scénario: Un export que la base interrompt échoue, au lieu d'écrire une partie du tableau
		Quand le tableau cherche « spot »
		Et la doublure échoue avec « base arrêtée »
		Alors tout lire échoue avec « Recherche impossible : base arrêtée »
		Et le tableau a 500 lignes, la première « Spot 0001 »

	Scénario: Une erreur imprévue de la recherche se signale, au lieu de se perdre dans son fil
		Quand la doublure a un défaut
		Alors chercher « spot » lève son erreur dans le fil de l'interface
