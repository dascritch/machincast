# language: fr
Fonctionnalité: Démarrer l'interface à la connexion (https://github.com/dascritch/machincast/issues/1104)
	En tant que technicien radio,
	je veux que l'interface s'ouvre quand un utilisateur se connecte au poste,
	afin que l'antenne soit surveillée sans que personne ait à y penser.

	# Le bureau lance les raccourcis de ~/.config/autostart (Desktop Application Autostart Specification). La case décochée
	# garde le raccourci, avec Hidden=true : le choix de l'utilisateur survit aux mises à jour du poste.

	Contexte:
		Étant donné l'horloge de l'interface au « 2026-12-26 10:00:00 »

	# ─── La case des préférences ───────────────────────────────

	Scénario: La case, dans les préférences de l'interface, page « Interface »
		Quand la fenêtre des préférences de l'interface s'ouvre
		Alors sa page « Interface » a la case « Démarrer l'interface graphique à la connexion de cet utilisateur sur ce poste », décochée

	Scénario: Cochée, l'interface démarre à la connexion ; décochée, elle ne démarre plus
		Quand la fenêtre de l'interface s'ouvre
		Et j'enregistre les préférences avec le démarrage à la connexion coché
		Alors le bureau lance « Machin interface » à la connexion
		Et la fenêtre des préférences montre la case cochée
		Quand j'enregistre les préférences avec le démarrage à la connexion décoché
		Alors le bureau ne lance rien à la connexion
		Et la fenêtre des préférences montre la case décochée

	Scénario: Les préférences enregistrées sans toucher à la case n'écrivent rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'enregistre les préférences avec le démarrage à la connexion décoché
		Alors aucun raccourci de démarrage n'existe

	Scénario: Un raccourci de démarrage que MachinCast n'a pas créé n'est pas touché, et la barre d'état le dit
		Étant donné un raccourci de démarrage « machincast.desktop » posé par l'utilisateur
		Quand la fenêtre de l'interface s'ouvre
		Et j'enregistre les préférences avec le démarrage à la connexion décoché
		Alors ce raccourci est intact
		Et la barre d'état dit que le démarrage à la connexion n'a pas changé

	# ─── Avec le service de diffusion ──────────────────────────

	Scénario: L'installation du service coche la case
		Quand install.sh installe le service de diffusion
		Alors le bureau lance « Machin interface » à la connexion

	Scénario: Une mise à jour du service ne recoche pas la case décochée par l'utilisateur
		Quand install.sh installe le service de diffusion
		Et la fenêtre de l'interface s'ouvre
		Et j'enregistre les préférences avec le démarrage à la connexion décoché
		Et install.sh installe le service de diffusion
		Alors le bureau ne lance rien à la connexion

	Scénario: install.sh ne coche la case qu'avec le service
		Alors install.sh ne lance « machincast.installation autostart » que dans l'installation du service
