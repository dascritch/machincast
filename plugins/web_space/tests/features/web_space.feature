# language: fr
Fonctionnalité: Le plugin virtuel « web_space » : ouvrir un espace web privatif
	En tant que technicien radio,
	je veux n'ouvrir que l'API quand ma radio n'a pas besoin des pages de l'intranet,
	afin de simplifier l'interface et de ne pas perdre ses utilisateurs.

	https://github.com/dascritch/machincast/issues/374. Le plugin n'a pas de code : la fonction reste dans le cœur,
	qui ne sert les pages de l'espace web (l'accueil, le calendrier, la documentation et les pages des plugins) que si le
	plugin est activé. La connexion, ses fichiers statiques et l'API restent servis. Rien d'autre n'ouvre ces pages, ni
	une connexion passée, ni une base qui ne répond pas (https://github.com/dascritch/machincast/issues/999). Il demande
	le plugin « api ».

	Scénario: Sans le plugin, les pages de l'espace web ne sont pas servies
		Étant donné les plugins activés « api »
		Quand Machin webserver démarre
		Alors la page « / » n'est pas servie
		Et la page « /calendar » n'est pas servie
		Et la page « /documentation » n'est pas servie
		Et la page « /login » est servie
		Et la page « /static/intranet.css » est servie
		Et la page « /api/v1/openapi.json » est servie
		Et le manifest du plugin « web_space » est virtuel et demande « api »

	Scénario: Avec le plugin, les pages de l'espace web sont servies
		Étant donné les plugins activés « api », « web_space »
		Quand Machin webserver démarre
		Alors la page « / » est servie
		Et la page « /calendar » est servie
		Et la page « /documentation » est servie

	Plan du scénario: Sans le plugin, rien n'ouvre les pages de l'espace web
		https://github.com/dascritch/machincast/issues/999 : une première connexion par navigateur, ou une base
		injoignable, les ouvrait.
		Étant donné les plugins activés « api »
		Et <cas>
		Quand Machin webserver démarre
		Alors la page « / » n'est pas servie
		Et la page « /calendar » n'est pas servie
		Et la page « /documentation » n'est pas servie

		Exemples:
			| cas                                         |
			| une connexion déjà faite par le navigateur  |
			| une base de production qui ne répond pas    |

	Plan du scénario: Les pages d'un plugin sont celles de l'espace web, et ses routes d'API celles de l'API
		https://github.com/dascritch/machincast/issues/999
		Étant donné les plugins activés <plugins>
		Et le plugin « horloge », qui ajoute une page, un fichier statique et une route d'API
		Et une session valide de « marie », de jeton « jeton-de-marie »
		Quand Machin webserver démarre
		Alors la page « /plugins/horloge » <page>
		Et la page « /plugins/horloge/static/horloge.css » <page>
		Et la route « /api/v1/plugins/horloge/heure » répond « {"heure": 9} » au jeton « jeton-de-marie »

		Exemples:
			| plugins                | page             |
			| « api »                | n'est pas servie |
			| « api », « web_space » | est servie       |
