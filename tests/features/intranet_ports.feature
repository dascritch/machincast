# language: fr
Fonctionnalité: Le serveur web lit la base par des ports
	En tant que mainteneur,
	je veux que le serveur web lise ses données par des ports,
	afin que ses réponses se testent sans PostgreSQL.

	https://github.com/dascritch/machincast/issues/1177. Ces scénarios construisent l'application avec les doublures
	en mémoire des ports SessionRepository, CatalogueRepository et AntennaRepository, sans aucune connexion PostgreSQL.

	Contexte:
		Étant donné l'API de l'intranet construite par les ports, sans PostgreSQL

	Scénario: La liste des sonores vient du port du catalogue
		Quand je demande à l'API « GET /api/v1/sounds », avec le jeton « jeton-de-regie »
		Alors l'API répond 200
		Et la liste « sounds » a pour premier titre « Café à minuit »

	Scénario: La fiche d'un sonore vient du port du catalogue
		Quand je demande à l'API « GET /api/v1/sounds/1 », avec le jeton « jeton-de-regie »
		Alors l'API répond 200
		Et la réponse JSON dit « title » « Café à minuit » et « state » « active »

	Scénario: Un élément inconnu du catalogue donne 404
		Quand je demande à l'API « GET /api/v1/sounds/999 », avec le jeton « jeton-de-regie »
		Alors l'API répond 404

	Scénario: Les incidents viennent du port de l'antenne passée
		Quand je demande à l'API « GET /api/v1/incidents », avec le jeton « jeton-de-regie »
		Alors l'API répond 200
		Et le premier incident est « dead air »

	Scénario: L'antenne en direct lit ses derniers passages par le port de l'antenne passée
		Quand je demande à l'API « GET /api/v1/live », avec le jeton « jeton-de-regie »
		Alors l'API répond 200
		Et le dernier passage de l'antenne en direct est « Six »

	Scénario: L'accueil se rend par les ports, sans PostgreSQL
		Quand je demande à l'API « GET / », avec le jeton « jeton-de-regie »
		Alors l'API répond 200
		Et la page contient « <span class="radio">Radio Thune</span> »
		Et la page contient « Six »
