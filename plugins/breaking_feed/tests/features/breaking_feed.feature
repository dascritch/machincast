# language: fr
Fonctionnalité: Couper l'antenne vers un feed, en imprévu
	En tant que technicien radio,
	je veux basculer immédiatement l'antenne vers un feed extérieur,
	afin de démarrer au plus vite une émission imprévue.

	https://github.com/dascritch/machincast/issues/473. Dans le sous-menu « Couper » de l'antenne, du menu « Diffusion »
	comme du clic droit sur un sonore de l'onglet Antenne, « vers un feed… » ouvre une fenêtre qui fait choisir le nom
	de l'événement, son titre public, le feed, parmi ceux qu'un stream actif suit, et la durée : jusqu'à la prochaine
	émission, pendant quelques heures, ou jusqu'à la coupure du feed. Pour vérifier le feed avant de couper, la fenêtre
	l'écoute sans le jouer : son VU-mètre, et le remplissage de sa mémoire tampon, celle du feed ; « Pré-écoute » l'ouvre
	dans la pré-écoute. Valider crée un imprévu (priorité breaking,
	https://github.com/dascritch/machincast/issues/402), qui passe avant tout autre événement : il commence aussitôt, sa
	liste est le stream du feed, et Machin player relit la grille. Sans fin, sa liste ne boucle pas : quand le stream
	s'arrête, l'antenne revient à ce qui est en dessous. Le 2 décembre 2026 est un mercredi.

	Contexte:
		Étant donné l'horloge de l'imprévu au « 2026-12-02 11:00:00 »
		Et les événements :
			| nom      | priorité               | début            | fin              |
			| Matinale | show                   | 2026-12-02 10:00 | 2026-12-02 12:00 |
			| Journal  | show                   | 2026-12-02 13:00 | 2026-12-02 13:30 |
			| Fil      | background_programming |                  |                  |
		Et le feed « Studio mobile », suivi par le stream actif « Relais »
		Et le feed « Satellite », suivi par le stream désactivé « Parabole »

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin de l'imprévu vers un feed s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                   |
			| Machin_interface | « interface.cut_menu »   |
			| Machin_player    |                          |

	Scénario: Le sous-menu « Couper » propose de couper vers un feed
		Quand le plugin ajoute son entrée au sous-menu « Couper »
		Alors le sous-menu a l'entrée « vers un feed… »

	# ─── La fenêtre ────────────────────────────────────────

	Scénario: La fenêtre propose les feeds qu'un stream actif suit, et la prochaine émission
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors elle propose les feeds « Studio mobile »
		Et elle propose de tenir l'antenne « Jusqu'à la prochaine émission, « Journal », à 13:00 »
		Et son nom est « Imprévu Studio mobile »

	Scénario: Jusqu'à la prochaine émission, l'imprévu prend aussitôt l'antenne, jusqu'à son début, sous son titre public
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je nomme l'imprévu « Flash spécial »
		Et je lui donne le titre public « Édition spéciale »
		Et je choisis de tenir l'antenne jusqu'à la prochaine émission
		Et je valide l'imprévu
		Alors l'événement « Flash spécial » est un imprévu, du « 2026-12-02 11:00 » au « 2026-12-02 13:00 », de liste « Relais »
		Et son titre public est « Édition spéciale »
		Et à « 2026-12-02 11:00:01 », l'événement à l'antenne est « Flash spécial »
		Et à « 2026-12-02 13:00:00 », l'événement à l'antenne est « Journal »
		Et Machin player a été prié de relire la grille
		Et la barre d'état annonce « L'imprévu « Flash spécial » prend l'antenne, sur le feed « Studio mobile ». »

	Scénario: Pendant quelques heures
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis de tenir l'antenne pendant 1,5 heure
		Et je valide l'imprévu
		Alors l'événement « Imprévu Studio mobile » est un imprévu, du « 2026-12-02 11:00 » au « 2026-12-02 12:30 », de liste « Relais »
		Et il n'a pas de titre public

	Scénario: Jusqu'à la coupure du feed, l'imprévu n'a pas de fin, et sa liste ne boucle pas
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis de tenir l'antenne jusqu'à la coupure du feed
		Et je valide l'imprévu
		Alors l'événement « Imprévu Studio mobile » est un imprévu, du « 2026-12-02 11:00 », sans fin, de liste « Relais »
		Et à « 2026-12-02 15:00:00 », l'événement à l'antenne est « Imprévu Studio mobile »

	# ─── Vérifier le feed ──────────────────────────────────

	Scénario: La fenêtre écoute le feed, sans le jouer : son VU-mètre, et sa mémoire tampon qui se remplit
		Étant donné le feed « Studio mobile » diffuse un son de test, sur un serveur local, avec une mémoire tampon de 2 secondes
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors son VU-mètre montre bientôt le son du feed
		Et sa mémoire tampon dit bientôt « Mémoire tampon : 100 % de 2 s »
		Quand je ferme la fenêtre de l'imprévu
		Alors elle n'écoute plus le feed

	Scénario: « Pré-écoute » ouvre le stream du feed dans la pré-écoute
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je clique sur « Pré-écoute » dans la fenêtre de l'imprévu
		Alors la pré-écoute du stream « Relais » est demandée

	# ─── Les refus ─────────────────────────────────────────

	Scénario: Un nom vide, ou déjà pris, est refusé, et rien n'est créé
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je nomme l'imprévu « Matinale »
		Et je valide l'imprévu
		Alors la fenêtre refuse : « Le nom « Matinale » est déjà pris. »
		Quand je nomme l'imprévu « »
		Et je valide l'imprévu
		Alors la fenêtre refuse : « Donnez un nom à l'imprévu. »
		Et aucun imprévu n'est en base
		Et Machin player n'a pas été prié de relire la grille

	Scénario: Sans feed qu'un stream actif suit, la fenêtre le dit, et ne crée rien
		Étant donné le stream « Relais » désactivé
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors la fenêtre refuse : « Aucun feed n'a de stream actif. »
		Et son bouton « Couper vers le feed » est inactif

	Scénario: Sans émission dans les sept jours, « jusqu'à la prochaine émission » est inactif
		Étant donné « Journal » supprimé
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors tenir l'antenne jusqu'à la prochaine émission est inactif, avec l'infobulle « Aucune émission dans les sept jours. »
		Et elle tient l'antenne pendant 1 heure, par défaut
