# language: fr
Fonctionnalité: Le plugin virtuel « api » : ouvrir une API et un espace web privatif
	En tant que technicien radio,
	je veux masquer l'API et l'intranet quand ma radio n'en a pas l'usage,
	afin de simplifier l'interface et de ne pas perdre ses utilisateurs.

	https://github.com/dascritch/machincast/issues/374. Le plugin n'a pas de code : la fonction reste dans le cœur,
	qui masque l'entrée « Ouvrir l'onglet API » du menu « Affichage » et la page « Intranet » des paramètres du
	service quand le plugin n'est pas activé. Un compte API en base, ou un intranet déjà allumé dans
	machincast.toml, suffit à l'offrir : une installation existante ne perd rien. Les scénarios des comptes, qui
	ouvrent l'onglet, activent le plugin dans leur contexte.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »

	Scénario: Sans le plugin, sans compte et sans intranet allumé, l'API n'est pas offerte
		Étant donné le plugin « api » n'est pas activé
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » n'offre pas l'entrée « Ouvrir l'onglet API »
		Et les paramètres du service n'ont pas la page « Intranet »
		Et le manifest du plugin « api » est virtuel

	Scénario: Avec le plugin, l'API est offerte
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet API »
		Et les paramètres du service ont la page « Intranet »

	Scénario: Sans le plugin, un compte API déjà en base suffit à offrir l'API
		Étant donné le plugin « api » n'est pas activé
		Et le compte API « marie » en base
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet API »

	Scénario: Sans le plugin, un intranet déjà allumé suffit à offrir l'API
		Étant donné le plugin « api » n'est pas activé
		Et l'intranet allumé dans la configuration
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet API »
