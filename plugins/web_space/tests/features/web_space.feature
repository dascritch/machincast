# language: fr
Fonctionnalité: Le plugin virtuel « web_space » : ouvrir un espace web privatif
	En tant que technicien radio,
	je veux n'ouvrir que l'API quand ma radio n'a pas besoin des pages de l'intranet,
	afin de simplifier l'interface et de ne pas perdre ses utilisateurs.

	https://github.com/dascritch/machincast/issues/374. Le plugin n'a pas de code : la fonction reste dans le cœur,
	qui ne sert les pages de l'espace web (l'accueil, le calendrier, la documentation) que si le plugin est activé.
	La connexion, ses fichiers statiques et l'API restent servis. Une connexion déjà faite par le navigateur, en
	base, suffit à l'offrir : une installation existante ne perd rien. Il demande le plugin « api ».

	Scénario: Sans le plugin et sans connexion déjà faite, les pages de l'espace web ne sont pas servies
		Étant donné les plugins activés « api »
		Quand Machin webserver démarre
		Alors la page « / » n'est pas servie
		Et la page « /calendar » n'est pas servie
		Et la page « /documentation » n'est pas servie
		Et la page « /login » est servie
		Et le manifest du plugin « web_space » est virtuel et demande « api »

	Scénario: Avec le plugin, les pages de l'espace web sont servies
		Étant donné les plugins activés « api », « web_space »
		Quand Machin webserver démarre
		Alors la page « / » est servie
		Et la page « /calendar » est servie
		Et la page « /documentation » est servie

	Scénario: Sans le plugin, une connexion déjà faite par le navigateur suffit à servir les pages
		Étant donné les plugins activés « api »
		Et une connexion déjà faite par le navigateur
		Quand Machin webserver démarre
		Alors la page « / » est servie

	Scénario: Sans le plugin, une session de l'interface ne suffit pas
		Étant donné les plugins activés « api »
		Et une session de l'interface
		Quand Machin webserver démarre
		Alors la page « / » n'est pas servie
