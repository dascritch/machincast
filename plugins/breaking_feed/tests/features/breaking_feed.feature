# language: fr
Fonctionnalité: Couper l'antenne vers un feed, en imprévu
	En tant que technicien radio,
	je veux basculer immédiatement l'antenne vers un feed extérieur,
	afin de démarrer au plus vite une émission imprévue.

	https://github.com/dascritch/machincast/issues/473. Dans le sous-menu « Couper » de l'antenne, du menu « Diffusion »
	comme du clic droit sur un sonore de l'onglet Antenne, « vers un feed… » ouvre une fenêtre qui fait choisir le
	titre public de l'émission, le feed, parmi tous ceux en base, et la durée : jusqu'à la prochaine émission, pendant
	quelques heures, ou jusqu'à la coupure du feed. Le nom interne n'est pas demandé : « Breaking feed » suivi de la date
	et de l'heure ISO de son début (https://github.com/dascritch/machincast/issues/725). Un feed qu'aucun stream actif ne
	suit en reçoit un, titré de son nom, à la coupure ou à la pré-écoute, comme à son ajout dans une liste. Pour vérifier le feed avant de couper, la fenêtre
	l'écoute sans le jouer : son VU-mètre, et le remplissage de sa mémoire tampon, celle du feed ; un feed d'entrée audio
	s'écoute par l'entrée elle-même, sans mémoire tampon. « Pré-écoute » l'ouvre dans la pré-écoute. Valider crée un imprévu (priorité breaking,
	https://github.com/dascritch/machincast/issues/402), qui passe avant tout autre événement : il commence aussitôt, sa
	liste est le stream du feed, et Machin player relit la grille. Sans fin, sa liste ne boucle pas : quand le stream
	s'arrête, l'antenne revient à ce qui est en dessous. Terminé, l'imprévu du plugin devient effaçable : quand il quitte
	l'antenne pour un autre événement, Machin player le marque supprimé, et Machin purge l'effacera
	(https://github.com/dascritch/machincast/issues/729). Le 2 décembre 2026 est un mercredi.

	Contexte:
		Étant donné l'horloge de l'imprévu au « 2026-12-02 11:00:00 »
		Et les événements :
			| nom      | priorité               | début            | fin              |
			| Matinale | show                   | 2026-12-02 10:00 | 2026-12-02 12:00 |
			| Journal  | show                   | 2026-12-02 13:00 | 2026-12-02 13:30 |
			| Fil      | background_programming |                  |                  |
		Et le feed « Studio mobile », suivi par le stream actif « Relais »
		Et le feed « Satellite », qu'aucun stream ne suit
		Et le feed d'entrée audio « Micro studio »

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin de l'imprévu vers un feed s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                   |
			| Machin_interface | « interface.cut_menu »   |
			| Machin_player    | « player.event_stop », « player.event_start », « player.service_stop » |

	Scénario: Le sous-menu « Couper » propose de couper vers un feed
		Quand le plugin ajoute son entrée au sous-menu « Couper »
		Alors le sous-menu a l'entrée « vers un feed… »

	# ─── La fenêtre ────────────────────────────────────────

	Scénario: La fenêtre propose tous les feeds, et la prochaine émission, sans demander de nom interne
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors elle propose les feeds « Micro studio », « Satellite », « Studio mobile »
		Et elle propose de tenir l'antenne « Jusqu'à la prochaine émission, « Journal », à 13:00 »
		Et elle ne demande pas de nom interne

	Scénario: Le bouton qui ferme la fenêtre sans couper dit ce qu'il annule
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors le bouton qui l'abandonne dit « Annuler l'imprévu »

	Scénario: Jusqu'à la prochaine émission, l'imprévu prend aussitôt l'antenne, jusqu'à son début, sous son titre public
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je lui donne le titre public « Édition spéciale »
		Et je choisis de tenir l'antenne jusqu'à la prochaine émission
		Et je valide l'imprévu
		Alors l'événement « Breaking feed 2026-12-02T11:00:00 » est un imprévu, du « 2026-12-02 11:00 » au « 2026-12-02 13:00 », de liste « Relais »
		Et son titre public est « Édition spéciale »
		Et il est marqué comme un imprévu du plugin, sur le feed « Studio mobile »
		Et à « 2026-12-02 11:00:01 », l'événement à l'antenne est « Breaking feed 2026-12-02T11:00:00 »
		Et à « 2026-12-02 13:00:00 », l'événement à l'antenne est « Journal »
		Et Machin player a été prié de relire la grille
		Et la barre d'état annonce « L'imprévu « Édition spéciale » prend l'antenne, sur le feed « Studio mobile ». »

	Scénario: Pendant quelques heures, sans titre public
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je choisis de tenir l'antenne pendant 1,5 heure
		Et je valide l'imprévu
		Alors l'événement « Breaking feed 2026-12-02T11:00:00 » est un imprévu, du « 2026-12-02 11:00 » au « 2026-12-02 12:30 », de liste « Relais »
		Et il n'a pas de titre public
		Et la barre d'état annonce « L'imprévu « Breaking feed 2026-12-02T11:00:00 » prend l'antenne, sur le feed « Studio mobile ». »

	Scénario: Jusqu'à la coupure du feed, l'imprévu n'a pas de fin, et sa liste ne boucle pas
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je choisis de tenir l'antenne jusqu'à la coupure du feed
		Et je valide l'imprévu
		Alors l'événement « Breaking feed 2026-12-02T11:00:00 » est un imprévu, du « 2026-12-02 11:00 », sans fin, de liste « Relais »
		Et à « 2026-12-02 15:00:00 », l'événement à l'antenne est « Breaking feed 2026-12-02T11:00:00 »

	Scénario: L'imprévu commence à l'instant exact de la validation, après le sonore commencé dans la même seconde
		https://github.com/dascritch/machincast/issues/1039 : un événement ne coupe que ce qui a commencé avant lui. Arrondi à
		la seconde, l'imprévu semblait avoir commencé avant ce sonore, et en attendait la fin.

		Étant donné l'horloge de l'imprévu au « 2026-12-02 11:00:05.700 »
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je choisis de tenir l'antenne pendant 1,5 heure
		Et je valide l'imprévu
		Alors l'événement « Breaking feed 2026-12-02T11:00:05 » est un imprévu, du « 2026-12-02 11:00:05.700 » au « 2026-12-02 12:30:05.700 », de liste « Relais »
		Et il coupe un sonore du fil musical commencé au « 2026-12-02 11:00:05.200 »

	Scénario: Un feed qu'aucun stream ne suit en reçoit un, titré de son nom, en coupant
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Satellite »
		Et je valide l'imprévu
		Alors l'événement « Breaking feed 2026-12-02T11:00:00 » est un imprévu, du « 2026-12-02 11:00 » au « 2026-12-02 13:00 », de liste « Satellite »
		Et le stream « Satellite » suit le feed « Satellite », actif

	Scénario: Deux imprévus dans la même seconde ont chacun leur nom
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je valide l'imprévu
		Et la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je valide l'imprévu
		Alors les imprévus en base sont « Breaking feed 2026-12-02T11:00:00 », « Breaking feed 2026-12-02T11:00:00 2 »

	# ─── L'imprévu terminé ─────────────────────────────────

	Scénario: L'imprévu du plugin qui quitte l'antenne pour un autre événement devient effaçable
		Étant donné l'imprévu du plugin « Breaking feed 2026-12-02T11:00:00 », sur le feed « Studio mobile »
		Quand Machin player dit la fin de « Breaking feed 2026-12-02T11:00:00 », puis le début de « Fil »
		Alors « Breaking feed 2026-12-02T11:00:00 » est supprimé
		Et « Fil » n'est pas supprimé

	Scénario: Un arrêt de la diffusion ne le rend pas effaçable : à la reprise, il reprend l'antenne
		Étant donné l'imprévu du plugin « Breaking feed 2026-12-02T11:00:00 », sur le feed « Studio mobile »
		Quand Machin player dit la fin de « Breaking feed 2026-12-02T11:00:00 », puis l'arrêt de la diffusion
		Et Machin player dit le début de « Breaking feed 2026-12-02T11:00:00 »
		Alors « Breaking feed 2026-12-02T11:00:00 » n'est pas supprimé

	Scénario: Un imprévu créé par une fiche ne devient jamais effaçable
		Étant donné l'imprévu « Alerte », créé par une fiche
		Quand Machin player dit la fin de « Alerte », puis le début de « Fil »
		Alors « Alerte » n'est pas supprimé

	# ─── Vérifier le feed ──────────────────────────────────

	Scénario: La fenêtre écoute le feed, sans le jouer : son VU-mètre, et sa mémoire tampon qui se remplit
		Étant donné le feed « Studio mobile » diffuse un son de test, sur un serveur local, avec une mémoire tampon de 2 secondes
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Alors son VU-mètre montre bientôt le son du feed
		Et sa mémoire tampon dit bientôt « Mémoire tampon : 100 % de 2 s »
		Quand je ferme la fenêtre de l'imprévu
		Alors elle n'écoute plus le feed

	Scénario: Un feed d'entrée audio s'écoute par l'entrée elle-même, sans mémoire tampon
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Micro studio »
		Alors son VU-mètre montre bientôt le son du feed
		Et sa mémoire tampon dit bientôt « Entrée audio, sans mémoire tampon »

	Scénario: « Pré-écoute » ouvre le stream du feed dans la pré-écoute, créé au besoin
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Et je choisis le feed « Studio mobile »
		Et je clique sur « Pré-écoute » dans la fenêtre de l'imprévu
		Alors la pré-écoute du stream « Relais » est demandée
		Quand je choisis le feed « Satellite »
		Et je clique sur « Pré-écoute » dans la fenêtre de l'imprévu
		Et je clique sur « Pré-écoute » dans la fenêtre de l'imprévu
		Alors la pré-écoute du stream « Satellite » est demandée deux fois
		Et le stream « Satellite » suit le feed « Satellite », actif

	# ─── Les refus ─────────────────────────────────────────

	Scénario: Sans feed en base, la fenêtre le dit, et ne crée rien
		Étant donné aucun feed en base
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors la fenêtre refuse : « Aucun feed en base. »
		Et son bouton « Couper vers le feed » est inactif

	Scénario: Sans émission dans les sept jours, « jusqu'à la prochaine émission » est inactif
		Étant donné « Journal » supprimé
		Quand la fenêtre de l'imprévu vers un feed s'ouvre
		Alors tenir l'antenne jusqu'à la prochaine émission est inactif, avec l'infobulle « Aucune émission dans les sept jours. »
		Et elle tient l'antenne pendant 1 heure, par défaut
