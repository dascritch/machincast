# language: fr
Fonctionnalité: Les commandes du dépannage font ce que la page en dit
	En tant qu'administrateur du poste,
	je veux pouvoir copier une commande de la page de dépannage sans la relire,
	afin de réparer la base de production sans l'abîmer.

	Chaque commande est lue dans TROUBLESHOOTING.fr.md, et jouée sur la base de test.

	Scénario: La commande du dépannage efface les fondus de tous les sonores, et rien d'autre
		https://github.com/dascritch/machincast/issues/1222 : elle s'écrit dans la base de production, et doit suivre son schéma.
		Étant donné un sonore aux fondus, aux points et aux positions réglés à la main, et un autre sans fondu réglé
		Quand je joue la commande du dépannage qui efface les fondus
		Alors le premier sonore n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête
		Et le second sonore n'a pas été modifié
