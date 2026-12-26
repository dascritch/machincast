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
	(https://github.com/dascritch/machincast/issues/729). Les règles de la fenêtre et de la fin d'un imprévu se jouent sans
	base dans breaking_rules.feature (https://github.com/dascritch/machincast/issues/910). Le 2 décembre 2026 est un mercredi.

	Contexte:
		Étant donné la base de test
		Et l'horloge de l'imprévu au « 2026-12-02 11:00:00 »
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

	Scénario: « Couper › vers un feed… » ouvre la fenêtre, qui crée l'imprévu dans la grille de Machin player
		Le feed n'a pas de stream : il en reçoit un, dans la même transaction.

		Quand je choisis « vers un feed… » dans le sous-menu « Couper », puis le feed « Satellite », et je valide
		Alors l'événement « Breaking feed 2026-12-02T11:00:00 » est un imprévu, du « 2026-12-02 11:00 » au « 2026-12-02 13:00 », de liste « Satellite »
		Et il est marqué comme un imprévu du plugin, sur le feed « Satellite »
		Et le stream « Satellite » suit le feed « Satellite », actif
		Et à « 2026-12-02 11:00:01 », l'événement à l'antenne est « Breaking feed 2026-12-02T11:00:00 »
		Et Machin player a été prié de relire la grille
		Et la barre d'état annonce « L'imprévu « Breaking feed 2026-12-02T11:00:00 » prend l'antenne, sur le feed « Satellite ». »

	Scénario: Machin player, à son rôle, rend effaçable l'imprévu du plugin terminé
		Étant donné l'imprévu du plugin « Breaking feed 2026-12-02T11:00:00 », sur le feed « Studio mobile »
		Quand le plugin, chargé dans Machin player, apprend la fin de « Breaking feed 2026-12-02T11:00:00 », puis le début de « Fil »
		Alors « Breaking feed 2026-12-02T11:00:00 » est supprimé
		Et « Fil » n'est pas supprimé
