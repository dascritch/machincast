# language: fr
Fonctionnalité: Machin indexer --reset-fades, les fondus réglés sur les sonores effacés
	En tant qu'administrateur du poste,
	je veux effacer les fondus réglés sur les sonores par une option de Machin indexer,
	afin de revenir à ceux des banques et des paramètres du service sans écrire de SQL.

	https://github.com/dascritch/machincast/issues/1225. Un fondu réglé sur un sonore, même de 0 seconde, l'emporte sur celui que sa
	banque applique à défaut, et sur celui des paramètres du service. L'indexation n'y touche jamais.

	Contexte:
		Étant donné les sonores aux fondus réglés à la main « Neige » et « Pluie », et « Vent » sans fondu réglé

	Scénario: Tous les fondus réglés s'effacent, et rien d'autre
		Quand je lance « Machin indexer --reset-fades »
		Alors Machin indexer se termine avec le code 0, et ne dit que « fondus effacés sur 2 sonores »
		Et « Neige » n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête
		Et « Pluie » n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête
		Et « Vent » n'a pas été modifié
		Et le log ne note pas ce lancement comme une indexation

	Scénario: Avec --sound, un seul sonore perd ses fondus
		Quand je lance « Machin indexer --reset-fades --sound » pour « Pluie »
		Alors Machin indexer se termine avec le code 0, et ne dit que « fondus effacés sur 1 sonore »
		Et « Pluie » n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête
		Et « Neige » n'a pas été modifié

	Scénario: Sans fondu à effacer, Machin indexer le dit aussi
		Quand je lance « Machin indexer --reset-fades --sound » pour « Vent »
		Alors Machin indexer se termine avec le code 0, et ne dit que « fondus effacés sur 0 sonore »
		Et « Vent » n'a pas été modifié

	Plan du scénario: --reset-fades n'indexe rien : une option de l'indexation est refusée
		Quand je lance « Machin indexer --reset-fades <option> »
		Alors Machin indexer se termine avec le code 2, et ne dit que « --reset-fades ne s'emploie que seul, ou avec --sound »
		Et « Neige » n'a pas été modifié

		Exemples:
			| option               |
			| --full-audit         |
			| --full-audit --force |
			| --force              |
			| --window             |
