# language: fr
Fonctionnalité: Le dépôt d'un plugin, construit par le cœur
	En tant que développeur de plugins,
	je veux recevoir mon dépôt, et non la connexion à la base,
	afin que mes règles et mes écrans se testent sans PostgreSQL.

	https://github.com/dascritch/machincast/issues/925 : le plugin dit une fois comment construire son dépôt. Le cœur le
	construit sur la connexion du moment, celle de la fiche ou de la liste, et la garde pour lui.

	Contexte:
		Étant donné les points d'extension d'un binaire

	Scénario: Un plugin reçoit son dépôt, construit sur la connexion de l'appel, et pas la connexion
		Étant donné le plugin « genres », qui déclare son dépôt, abonné à la fiche d'un événement
		Quand la fiche d'un événement s'ouvre sur la connexion « fiche »
		Alors « genres » reçoit le dépôt « genres sur fiche »
		Et « genres » ne reçoit pas de connexion
		Et « genres » reçoit aussi le parent de la fiche

	Scénario: Chaque plugin reçoit son propre dépôt
		Étant donné le plugin « genres », qui déclare son dépôt, abonné à la fiche d'un événement
		Et le plugin « niveaux », qui déclare son dépôt, abonné à la fiche d'un événement
		Quand la fiche d'un événement s'ouvre sur la connexion « fiche »
		Alors « genres » reçoit le dépôt « genres sur fiche »
		Et « niveaux » reçoit le dépôt « niveaux sur fiche »

	Scénario: Un plugin qui ne déclare pas de dépôt n'a rien de la base
		Étant donné le plugin « ancien », abonné à la fiche d'un événement
		Quand la fiche d'un événement s'ouvre sur la connexion « fiche »
		Alors « ancien » ne reçoit ni dépôt ni connexion

	Scénario: La colonne d'une liste se lit dans le dépôt du plugin, ou sans rien de la base s'il n'en déclare pas
		Étant donné le plugin « genres », qui déclare son dépôt, abonné à la fiche d'un événement
		Et le plugin « ancien », abonné à la fiche d'un événement
		Alors sur la connexion « liste », la colonne de « genres » se lit dans « genres sur liste »
		Et sur la connexion « liste », la colonne de « ancien » se lit sans la base

	Scénario: Un point sans connexion ne donne pas de dépôt
		Étant donné le plugin « genres », qui déclare son dépôt, abonné à la fiche d'un événement
		Quand la fiche d'un événement s'ouvre sans connexion
		Alors « genres » ne reçoit ni dépôt ni connexion

	Scénario: Un dépôt qui ne se construit pas n'empêche pas les autres plugins de répondre
		Étant donné le plugin « cassé », dont le dépôt ne se construit pas, abonné à la fiche d'un événement
		Et le plugin « genres », qui déclare son dépôt, abonné à la fiche d'un événement
		Quand la fiche d'un événement s'ouvre sur la connexion « fiche »
		Alors « cassé » n'est pas appelé
		Et « genres » reçoit le dépôt « genres sur fiche »

	Scénario: Hors d'une fiche ou d'une liste, un plugin ouvre son dépôt sur sa propre connexion, au rôle du binaire
		Sa fenêtre, ou ce qu'il garde en mémoire et relit de temps en temps.

		Étant donné le plugin « genres », chargé dans « Machin_player », qui déclare son dépôt
		Quand « genres » ouvre son dépôt
		Alors il obtient le dépôt « genres sur machincast_player »

	Scénario: Une base injoignable se dit au plugin sans exception de PostgreSQL
		Étant donné le plugin « genres », chargé dans « Machin_player », qui déclare son dépôt
		Et une base injoignable
		Alors « genres » apprend que la base est injoignable en ouvrant son dépôt

	Scénario: Ce qu'un dépôt ouvert hors d'une fiche a écrit est validé à sa fermeture, ou annulé en entier sur une erreur
		Étant donné un plugin qui ouvre son dépôt sur la base de test
		Quand il écrit une ligne, puis ferme son dépôt
		Et il écrit une autre ligne, puis une requête échoue
		Alors le plugin apprend l'erreur
		Et seule la première ligne est en base
