# language: fr
Fonctionnalité: Le champ des étiquettes de l'onglet Recherche, sans base
	En tant que programmateur musical,
	je veux chercher les sonores qui portent une étiquette,
	afin de composer une banque ou de vérifier mon étiquetage.

	https://github.com/dascritch/machincast/issues/1099 : le champ du plugin, sur des étiquettes en mémoire. La recherche
	elle-même est au cœur : son contrat est dans tests/contrat/test_search_repository.py, et l'onglet dans
	plugin_interface_points.feature.

	Contexte:
		Étant donné les étiquettes en mémoire :
			| type     | nom    |
			| Genre    | polka  |
			| Ambiance | festif |

	Scénario: Le champ propose toutes les étiquettes, aucune, puis chacune par type
		Quand le champ de la recherche s'ouvre
		Alors il propose « Toutes les étiquettes », « Sans étiquette », « Ambiance : festif », « Genre : polka »
		Et il ne restreint pas la recherche, et le titre n'en dit rien

	Scénario: Chercher une étiquette
		Quand le champ de la recherche s'ouvre
		Et j'y cherche « Ambiance : festif »
		Alors la recherche se refait, pour les sonores qui portent « Ambiance : festif »
		Et le titre dit « Ambiance : festif »

	Scénario: Chercher les sonores sans étiquette
		Quand le champ de la recherche s'ouvre
		Et j'y cherche « Sans étiquette »
		Alors la recherche se refait, pour les sonores qui n'en portent aucune
		Et le titre dit « Sans étiquette »

	Scénario: L'étiquette choisie le reste, même renommée
		Quand le champ de la recherche s'ouvre
		Et j'y cherche « Ambiance : festif »
		Et « Ambiance : festif » est renommée « dansant » ailleurs, et l'onglet revient au premier plan
		Alors il propose « Toutes les étiquettes », « Sans étiquette », « Ambiance : dansant », « Genre : polka »
		Et le titre dit « Ambiance : dansant »

	Scénario: Une étiquette supprimée ne se cherche plus
		Quand le champ de la recherche s'ouvre
		Et j'y cherche « Ambiance : festif »
		Et « Ambiance : festif » est supprimée ailleurs, et l'onglet revient au premier plan
		Alors il ne restreint pas la recherche, et le titre n'en dit rien

	Scénario: Une base injoignable laisse le champ tel qu'il était
		Quand le champ de la recherche s'ouvre
		Et j'y cherche « Ambiance : festif »
		Et la base devient injoignable, et l'onglet revient au premier plan
		Alors le titre dit « Ambiance : festif »
