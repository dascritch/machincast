# language: fr
Fonctionnalité: Le critère des étiquettes dans l'entonnoir d'un tableau, sans base
	En tant que programmateur musical,
	je veux ne voir que les sonores qui portent une étiquette, ou les cacher,
	afin de composer une banque ou de vérifier mon étiquetage.

	https://github.com/dascritch/machincast/issues/1099, https://github.com/dascritch/machincast/issues/827 : le critère du
	plugin, sur des étiquettes en mémoire. La recherche elle-même est au cœur : son contrat est dans
	tests/contrat/test_search_repository.py, et l'entonnoir dans table_filters.feature.

	Contexte:
		Étant donné les étiquettes en mémoire :
			| type     | nom    |
			| Genre    | polka  |
			| Ambiance | festif |

	Scénario: La fenêtre propose les étiquettes par type, et les sonores qui n'en ont pas
		Quand la fenêtre du critère s'ouvre
		Alors la fenêtre du critère s'appelle « Filtrer par étiquette »
		Et la fenêtre du critère propose « Sans étiquette », « Ambiance : festif », « Genre : polka »
		Et le critère filtre les sonores qui portent « Ambiance : festif »

	Scénario: Cacher les sonores d'une étiquette
		Quand la fenêtre du critère s'ouvre
		Et j'y choisis « Cacher » et « Genre : polka »
		Alors le critère cache les sonores qui portent « Genre : polka »
		Et la pilule dit « Sauf Genre : polka »

	Scénario: Les sonores sans étiquette
		Quand la fenêtre du critère s'ouvre
		Et j'y choisis « Seulement » et « Sans étiquette »
		Alors le critère filtre les sonores qui n'en portent aucune
		Et la pilule dit « Sans étiquette »

	Scénario: Une base injoignable ne propose aucune étiquette
		Étant donné la base des étiquettes injoignable
		Quand la fenêtre du critère s'ouvre
		Alors la fenêtre du critère propose « Sans étiquette »
