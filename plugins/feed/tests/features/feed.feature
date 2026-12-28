# language: fr
Fonctionnalité: Le plugin virtuel « feed » : utiliser des flux externes comme source sonore
	En tant que technicien radio,
	je veux masquer les feeds quand ma radio n'en utilise pas,
	afin de simplifier l'interface et de ne pas perdre ses utilisateurs.

	https://github.com/dascritch/machincast/issues/374. Le plugin n'a pas de code : la fonction reste dans le cœur, qui
	masque l'onglet « Feeds » et son entrée du menu « Affichage » quand le plugin n'est pas activé. Un feed déjà en
	base suffit à l'offrir : une installation existante ne perd rien. Les scénarios de l'onglet et de
	la fiche d'un feed, qui ouvrent l'onglet, activent le plugin dans leur contexte.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »

	Scénario: Sans le plugin et sans feed, l'onglet Feeds n'est pas offert
		Étant donné que le plugin « feed » n'est pas activé
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » n'offre pas l'entrée « Ouvrir l'onglet Feeds »
		Et le manifest du plugin « feed » est virtuel

	Scénario: Avec le plugin, l'onglet Feeds est offert
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet Feeds »

	Scénario: Sans le plugin, un feed déjà en base suffit à offrir l'onglet Feeds
		Étant donné que le plugin « feed » n'est pas activé
		Et le feed « Radio amie » en base
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet Feeds »

	Scénario: Sans le plugin et sans feed, un onglet Feeds retenu n'est pas rouvert
		Étant donné que le plugin « feed » n'est pas activé
		Et les onglets retenus « antenne », « liste:Feeds »
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » n'offre pas l'entrée « Ouvrir l'onglet Feeds »
		Et aucun onglet « Feeds » n'est ouvert

	Scénario: Un autre plugin qui offre la même fonction offre aussi l'onglet Feeds
		https://github.com/dascritch/machincast/issues/1169 : le cœur connaît la fonction « feeds », pas le plugin « feed ».
		Étant donné que le plugin « feed » n'est pas activé
		Mais que le plugin « tuner » offre la fonction « feeds »
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » offre l'entrée « Ouvrir l'onglet Feeds »
