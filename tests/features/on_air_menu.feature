# language: fr
Fonctionnalité: Sous-menus de l'antenne, sans base de données
	En tant que technicien d'antenne,
	je veux choisir dans un menu ce qui coupe l'antenne ou s'y insère,
	afin de réagir vite, même quand la base ne répond plus.

	https://github.com/dascritch/machincast/issues/1159. Les menus lisent la base par deux ports,
	machincast.interface.insertions_repository et machincast.interface.cuts_repository, et interrogent les plugins sans voir
	la connexion : ces scénarios leur donnent les doublures des premiers, et une fonction pour les seconds. Leurs entrées,
	dans la fenêtre de l'interface et sur la base de test, sont dans interruption_interface.feature.

	Scénario: Le sous-menu des séquences les nomme, et insère celle que je choisis
		Étant donné les séquences « Pub » et « Annonces » à insérer
		Quand j'ouvre le sous-menu des séquences à insérer
		Alors ce sous-menu propose « Annonces », « Pub »
		Quand j'y choisis « Pub »
		Alors l'insertion de la séquence « Pub » est demandée

	Scénario: Sans la base, il n'y a rien à insérer, et le journal dit pourquoi
		Étant donné les séquences « Pub » et « Annonces » à insérer
		Et la base ne répond plus aux menus de l'antenne
		Quand j'ouvre le sous-menu des séquences à insérer
		Alors ce sous-menu propose « Aucune séquence »
		Et le journal dit « liste sequence illisible : connexion perdue »

	Scénario: Un plugin ajoute son entrée au sous-menu « Couper »
		Étant donné un plugin qui ajoute « par un flash » au sous-menu « Couper »
		Quand les sous-menus de l'antenne se construisent
		Alors le sous-menu « Couper » a pour dernière entrée « par un flash »

	Scénario: Un feed que suit un stream actif se pré-écoute, et peut couper l'antenne
		Étant donné le feed 10, suivi du stream 21, à l'antenne d'un sonore
		Quand je fais un clic droit sur le feed 10
		Alors le menu du feed pré-écoute le stream 21, et propose de couper l'événement par lui

	Scénario: Sans la base, un feed ne se pré-écoute pas, et ne coupe rien
		Étant donné le feed 10, suivi du stream 21, à l'antenne d'un sonore
		Et la base ne répond plus aux menus de l'antenne
		Quand je fais un clic droit sur le feed 10
		Alors le menu du feed ne propose qu'une coupure, inactive
		Et le journal dit « stream du feed 10 illisible : connexion perdue »

	Scénario: Sans la base, aucun secours n'est proposé
		Étant donné le secours « Panne »
		Alors les secours proposés sont « Panne »
		Étant donné la base ne répond plus aux menus de l'antenne
		Alors aucun secours n'est proposé
		Et le journal dit « événements de secours illisibles : connexion perdue »
