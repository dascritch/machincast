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

	Scénario: Un plugin qui ne déclare pas encore de dépôt reçoit la connexion
		Le temps que les plugins de https://github.com/dascritch/machincast/issues/907 en déclarent un.

		Étant donné le plugin « ancien », abonné à la fiche d'un événement
		Quand la fiche d'un événement s'ouvre sur la connexion « fiche »
		Alors « ancien » reçoit la connexion « fiche »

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
