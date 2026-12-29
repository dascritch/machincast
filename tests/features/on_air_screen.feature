# language: fr
Fonctionnalité: Écran de l'antenne, sans base de données
	En tant que technicien d'antenne,
	je veux garder à l'écran ce qui a été diffusé quand la base ne répond plus,
	afin de suivre l'antenne pendant la panne, et de la retrouver complète ensuite.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit la base par un port,
	machincast.interface.on_air_repository : ces scénarios lui en donnent la doublure. L'onglet, avec la socket d'état et la
	base de test, est dans default_screen.feature.

	Contexte:
		Étant donné l'écran de l'antenne, et 3 passages depuis le lancement de la diffusion, le premier à 18:00

	Scénario: Une base perdue laisse les passages à l'écran, et le journal le dit
		Alors l'écran de l'antenne montre 3 passages
		Quand la base ne répond plus à l'écran de l'antenne
		Et la diffusion joue un nouveau sonore à 19:00
		Alors l'écran de l'antenne montre 3 passages
		Et le journal dit « airplay illisible : connexion perdue »

	Scénario: La frise d'un sonore retrouve son plan quand la base répond de nouveau
		Quand la base ne répond plus à l'écran de l'antenne
		Et la diffusion joue un nouveau sonore à 19:00
		Alors la frise de l'écran de l'antenne n'a pas de plan
		Et le journal dit « plan du sonore 5 illisible : connexion perdue »
		Quand la base répond de nouveau à l'écran de l'antenne
		Et la diffusion joue un nouveau sonore à 19:00
		Alors la frise de l'écran de l'antenne commence le sonore à 1 seconde
