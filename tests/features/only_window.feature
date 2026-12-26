# language: fr
Fonctionnalité: Une seule interface ouverte (https://github.com/dascritch/machincast/issues/1111)
	En tant que technicien radio,
	je veux qu'un second lancement de l'interface ramène au premier plan celle qui est déjà ouverte,
	afin de n'en avoir qu'une seule à l'écran, comme il n'y a qu'un seul Machin player.

	# L'interface se compte par compte et par fichier de configuration. Le second lancement est ici dans un fil à part : la
	# fenêtre ouverte lui répond depuis le sien.

	Contexte:
		Étant donné une interface ouverte avec la configuration « antenne.toml »

	Scénario: Un second lancement ramène la fenêtre ouverte, même réduite, et s'arrête là
		Étant donné sa fenêtre est réduite
		Quand je relance l'interface avec la configuration « antenne.toml »
		Alors le second lancement n'ouvre pas de fenêtre
		Et la fenêtre ouverte n'est plus réduite, et passe au premier plan
		Et le log du second lancement dit « interface déjà ouverte avec cette configuration : sa fenêtre revient au premier plan »

	Scénario: La fenêtre ouverte reçoit le droit de passer devant, que le bureau donne au second lancement
		Sous Wayland, une fenêtre ne passe devant qu'avec le jeton du programme que l'utilisateur vient de lancer.

		Quand je relance l'interface avec la configuration « antenne.toml », et le jeton d'activation « clic-42 »
		Alors la fenêtre ouverte est passée au premier plan avec le jeton « clic-42 »
		Et ce jeton ne reste pas dans l'environnement de l'interface

	Scénario: Un lien vers la même configuration est la même interface
		Étant donné le lien « machincast.toml » vers « antenne.toml »
		Quand je relance l'interface avec la configuration « machincast.toml »
		Alors le second lancement n'ouvre pas de fenêtre

	Scénario: Une interface lancée avec une autre configuration s'ouvre à côté
		Quand je relance l'interface avec la configuration « essai.toml »
		Alors le second lancement ouvre une fenêtre

	Scénario: Deux lancements presque ensemble n'ouvrent qu'une fenêtre
		Le bureau peut en lancer deux à la connexion : le second attend que la première ait fini de s'ouvrir.

		Étant donné l'interface de la configuration « lente.toml » est encore en train de s'ouvrir
		Quand je relance l'interface avec la configuration « lente.toml », et la première finit de s'ouvrir
		Alors le second lancement n'ouvre pas de fenêtre

	Scénario: Une interface qui a planté n'empêche pas d'en lancer une nouvelle
		Étant donné une interface de la configuration « plantee.toml », dans un autre processus, est tuée
		Quand je relance l'interface avec la configuration « plantee.toml »
		Alors le second lancement ouvre une fenêtre

	Scénario: Une interface qui ne répond plus n'empêche pas d'en ouvrir une autre, et le log le dit
		Étant donné l'interface de la configuration « figee.toml » ne répond plus
		Quand je relance l'interface avec la configuration « figee.toml »
		Alors le second lancement ouvre une fenêtre
		Et le log du second lancement dit « l'interface déjà ouverte ne répond pas : une autre s'ouvre »

	Scénario: Machin interface s'arrête sans erreur quand une interface est déjà ouverte
		Étant donné une interface ouverte avec la configuration de Machin interface
		Quand Machin interface démarre
		Alors Machin interface se termine avec le code 0, sans ouvrir de fenêtre
