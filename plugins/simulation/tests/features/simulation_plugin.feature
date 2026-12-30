# language: fr
Fonctionnalité: Le plugin virtuel « simulation » : simuler l'antenne sur une période
	En tant que technicien radio,
	je veux masquer la simulation quand ma radio ne s'en sert pas,
	afin de simplifier l'interface et de ne pas perdre ses utilisateurs.

	https://github.com/dascritch/machincast/issues/374. Le plugin n'a pas de code : la fonction reste dans le cœur,
	qui masque l'entrée « Ouvrir l'onglet Simulation » du menu « Affichage » quand le plugin n'est pas activé.
	Aucune donnée ne prouve qu'elle sert : le plugin est désactivé par défaut, et à cocher.
	Les scénarios de l'onglet, qui l'ouvrent, activent le plugin dans leur contexte.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »

	Scénario: Sans le plugin, l'onglet Simulation n'est pas offert
		Étant donné que le plugin « simulation » n'est pas activé
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » n'offre pas l'entrée « Ouvrir l'onglet Simulation »
		Et le manifest du plugin « simulation » est virtuel

	Scénario: Avec le plugin, l'onglet Simulation est offert
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet Simulation »

	Scénario: Sans le plugin, un onglet Simulation retenu n'est pas rouvert
		Étant donné que le plugin « simulation » n'est pas activé
		Et les onglets retenus « simulation »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre n'a pas d'onglet « Simulation »
