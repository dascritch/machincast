# language: fr
Fonctionnalité: Sauvegarder sur un support externe
	En tant que technicien radio,
	je veux copier sur une clé USB ou un disque externe tout ce qui permet de réinstaller MachinCast,
	afin de reprendre l'antenne sur un autre ordinateur après une panne, un vol ou un incendie.

	https://github.com/dascritch/machincast/issues/828, plan de reprise d'activité. « Machin backup-db --external SUPPORT »
	écrit dans un nouveau dossier daté du support la base, le fichier de paramètres et le document « Votre installation ».
	Les fichiers sonores n'y sont pas : MachinCast n'en écrit jamais aucun, à copier soi-même. L'entrée « Sauvegarder sur un
	support externe… » du menu « Maintenance » choisit le support, puis lance cette commande.

	# ─── La commande ───────────────────────────────────────────

	Scénario: Le dossier daté du support a la base, les paramètres et le document de l'équipe
		Étant donné une configuration dont la base de production est la base de test
		Et le document « Votre installation » de l'équipe
		Et un support externe
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe réussit
		Et le support a un seul dossier, « sauvegarde machincast 2026-10-22T08-30-00 », avec :
			| fichier                                  |
			| Votre installation.md                    |
			| machincast-2026-10-22T08-30-00.toml      |
			| machincast_test-2026-10-22T08-30-00.sql  |
		Et ces fichiers sont inscrits à cette place dans la liste des fichiers de MachinCast, et aucun autre
		Et la sauvegarde externe a annoncé « sauvegarde externe finie : …/sauvegarde machincast 2026-10-22T08-30-00 »

	Scénario: Une clé USB qui refuse de changer les droits d'un fichier reçoit quand même la sauvegarde
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe
		Et ce support refuse de changer les droits d'un fichier
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe réussit

	Scénario: Sans document de l'équipe, la sauvegarde se fait et le dit
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe réussit
		Et la sauvegarde externe a averti « document « Votre installation » absent de la sauvegarde »

	Scénario: Une sauvegarde interrompue ne passe jamais pour une bonne
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe
		Et pg_dump absent du poste
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe échoue
		Et le support a un seul dossier, « sauvegarde machincast 2026-10-22T08-30-00 (en cours) », vide
		Et la sauvegarde externe a signalé « pg_dump introuvable » et « sauvegarde machincast 2026-10-22T08-30-00 incomplète, à effacer »

	Scénario: Un support qui perd les fichiers ne laisse pas annoncer une bonne sauvegarde
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe
		Et ce support perd les fichiers d'un dossier renommé
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe échoue
		Et la sauvegarde externe a signalé « machincast_test-2026-10-22T08-30-00.sql » et « incomplète, à effacer »
		Et la liste des fichiers de MachinCast n'a rien de cette sauvegarde

	Scénario: Une sauvegarde arrêtée en chemin ne s'inscrit pas comme un export
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe
		Et le document « Votre installation » illisible
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe échoue
		Et la liste des fichiers de MachinCast n'a rien de cette sauvegarde

	Scénario: Un support débranché entre-temps n'est pas recréé
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe, débranché
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe échoue
		Et le support n'existe toujours pas

	Scénario: Un dossier qui existe déjà n'est jamais réécrit
		Étant donné une configuration dont la base de production est la base de test
		Et un support externe
		Et le dossier « sauvegarde machincast 2026-10-22T08-30-00 » déjà sur ce support
		Quand je lance « Machin backup-db --external » sur ce support
		Alors la sauvegarde externe échoue
		Et le dossier déjà là n'a pas changé

	# ─── La fenêtre ────────────────────────────────────────────

	Scénario: La fenêtre propose les supports branchés, et dit ce qu'il reste à copier
		Étant donné les supports montés « CLE » et « DISQUE »
		Et les répertoires de banque « /sons/musique » et « /sons/pubs »
		Et une base de 48 Mo
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Alors les supports proposés sont « CLE » et « DISQUE », avec leur place libre
		Et la fenêtre dit « Place nécessaire : environ 48,0 Mo »
		Et la fenêtre demande de copier soi-même « /sons/musique » et « /sons/pubs »
		Et la fenêtre avertit que le support contiendra des mots de passe
		Et la fenêtre propose « Annuler la sauvegarde » et « Sauvegarder »

	Scénario: Une clé branchée pendant que la fenêtre est ouverte se propose
		Étant donné aucun support monté
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Alors « Sauvegarder » de la sauvegarde externe est grisé
		Et la fenêtre dit « Aucun support externe : branchez une clé USB ou un disque, et ouvrez-le dans le gestionnaire de fichiers. »
		Quand le support « CLE » est monté
		Et la fenêtre de la sauvegarde externe relit les supports
		Alors les supports proposés sont « CLE », avec leur place libre
		Et « Sauvegarder » de la sauvegarde externe est actif

	Scénario: Relire les supports garde celui qui est choisi
		Étant donné les supports montés « CLE » et « DISQUE »
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Et je choisis le support « DISQUE »
		Et le support « AUTRE » est monté
		Et la fenêtre de la sauvegarde externe relit les supports
		Alors le support choisi est « DISQUE »

	Scénario: Un support trop petit est refusé
		Étant donné les supports montés « CLE »
		Et une base plus grosse que la place libre
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Alors « Sauvegarder » de la sauvegarde externe est grisé
		Et la fenêtre dit « Pas assez de place sur ce support. »

	Scénario: Sans base, la fenêtre s'ouvre et propose les supports
		Étant donné les supports montés « CLE »
		Et la base de la sauvegarde externe est injoignable
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Alors la fenêtre dit « Place nécessaire : inconnue, la base ne répond pas »

	Scénario: La sauvegarde se lance sur le support choisi, et sa fin dit d'éjecter le support
		Étant donné les supports montés « CLE »
		Et une commande de sauvegarde qui réussit
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Et je clique sur « Sauvegarder » dans la sauvegarde externe
		Alors la fenêtre dit « Sauvegarde en cours sur … : ne débranchez pas le support. »
		Et la fenêtre propose « Fermer » et « Sauvegarder »
		Et « Sauvegarder » de la sauvegarde externe est grisé
		Et la fenêtre dit bientôt « Sauvegarde finie. Éjectez le support, puis rangez-le en lieu sûr, hors du studio. »
		Et la commande lancée est « backup-db --external » sur le support « CLE »

	Scénario: Un échec dit pourquoi, et la sauvegarde peut se relancer
		Étant donné les supports montés « CLE »
		Et une commande de sauvegarde qui échoue avec « sauvegarde impossible : plus de place »
		Quand j'ouvre la fenêtre de la sauvegarde externe
		Et je clique sur « Sauvegarder » dans la sauvegarde externe
		Alors la fenêtre dit bientôt « Sauvegarde externe impossible : sauvegarde impossible : plus de place »
		Et « Sauvegarder » de la sauvegarde externe est actif

	Scénario: Fermer la fenêtre n'arrête pas la sauvegarde, et la barre d'état en dit la fin
		Étant donné l'horloge de l'interface au « 2026-12-31 10:00:00 »
		Et les supports montés « CLE »
		Et une commande de sauvegarde qui dure
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Sauvegarder sur un support externe… » dans le menu « Maintenance »
		Et je lance la sauvegarde externe, puis ferme sa fenêtre
		Et je choisis « Sauvegarder sur un support externe… » dans le menu « Maintenance »
		Alors la même fenêtre est de nouveau là, où « Sauvegarder » est grisé
		Quand la commande de sauvegarde finit
		Alors la barre d'état annonce bientôt la fin de la sauvegarde externe
