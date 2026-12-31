# language: fr
Fonctionnalité: Le bandeau des plugins, au-dessus des onglets
	En tant que responsable technique,
	je veux qu'un plugin puisse afficher un message qui ne peut pas attendre qu'on ouvre sa fenêtre,
	afin de voir tout de suite, par exemple, qu'un stream est en échec.

	https://github.com/dascritch/machincast/issues/822. Le point « interface.banners » demande à chaque plugin la liste des
	textes à montrer, une ligne chacun ; le bandeau disparaît quand aucun plugin n'a rien à dire.

	Scénario: Le bandeau montre les messages de chaque plugin, et disparaît quand ils n'en ont plus
		Étant donné un plugin « premier » qui répond au bandeau « Premier message », « Deuxième message »
		Et un plugin « second » qui répond au bandeau « Message du second »
		Quand le bandeau des plugins se relit
		Alors le bandeau montre « Premier message », « Deuxième message », « Message du second »
		Quand le plugin « premier » ne répond plus rien au bandeau
		Et le plugin « second » ne répond plus rien au bandeau
		Et le bandeau des plugins se relit
		Alors le bandeau est caché

	Scénario: Une réponse qui n'est pas une liste est laissée
		Étant donné un plugin « fautif » dont la réponse au bandeau n'est pas une liste
		Et un plugin « second » qui répond au bandeau « Message du second »
		Quand le bandeau des plugins se relit
		Alors le bandeau montre « Message du second »

	Scénario: Un message peut porter des boutons, et son clic relit le bandeau
		https://github.com/dascritch/machincast/issues/828
		Étant donné un plugin « rappel » qui répond au bandeau « Sauvegarde à refaire », avec le bouton « Plus tard » qui l'efface
		Et un plugin « second » qui répond au bandeau « Message du second »
		Quand le bandeau des plugins se relit
		Alors le bandeau montre « Sauvegarde à refaire », « Message du second »
		Et le bandeau garde le même bouton « Plus tard »
		Quand je clique sur « Plus tard » dans le bandeau
		Alors le bandeau montre « Message du second »
		Et le bandeau n'a plus de bouton
