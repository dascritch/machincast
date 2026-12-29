# language: fr
Fonctionnalité: Écran de l'historique de diffusion, sans base de données
	En tant que responsable d'antenne,
	je veux garder l'historique à l'écran quand la base ne répond plus, et savoir qu'un export n'a pas pu se faire,
	afin de ne pas prendre une panne pour une antenne muette.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit la base par un port,
	machincast.interface.plays_repository : ces scénarios lui en donnent la doublure. Son onglet, dans la fenêtre de
	l'interface et sur la base de test, est dans airplay_tab.feature.

	Contexte:
		Étant donné les passages de « Neige » à 18:00 et de « Pluie » à 19:30, l'écran de l'historique à 20:00

	Scénario: L'écran montre les passages de la période demandée, du plus récent au plus ancien
		Quand l'écran de l'historique s'affiche
		Alors l'écran de l'historique montre les titres « Pluie », « Neige »
		Quand je règle l'écran de l'historique sur 1 heure
		Alors l'écran de l'historique montre les titres « Pluie »

	Scénario: Relu, l'écran garde ses passages si la base ne répond pas, et le journal le dit
		Quand l'écran de l'historique s'affiche
		Et la base ne répond plus à l'écran de l'historique
		Et l'écran de l'historique se relit
		Alors l'écran de l'historique montre les titres « Pluie », « Neige »
		Et le journal dit « airplay illisible : connexion perdue »

	Scénario: Un export sans la base n'écrit rien, et le dit
		Quand l'écran de l'historique s'affiche
		Et la base ne répond plus à l'écran de l'historique
		Et j'exporte l'écran de l'historique
		Alors l'export est annoncé par « Export impossible : connexion perdue », et aucun fichier n'est écrit
