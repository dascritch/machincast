# language: fr
Fonctionnalité: Les rediffusions : un événement rejoue la session précédente d'une émission ou d'un spécial
	En tant que technicien antenne,
	je veux déclarer des événements qui sont rediffusés,
	afin de réduire les risques d'erreurs et accélérer les manipulations.

	https://github.com/dascritch/machincast/issues/664. Une rediffusion est un événement de la grille ; sa colonne
	properties a, sous la clé « rerun », sa source, son décalage, de 0 à 15 jours, et si elle rejoue les mêmes sonores
	ou la liste. Elle se règle dans la fiche de sa source ; les règles de cette section sont dans
	rerun_rules.feature, et celles de la base dans tests/contrat. « Matinale » joue chaque lundi de 07:00 à 09:00, « Mercredi
	soir », le mercredi de 20:00 à 21:00, est un créneau en alternance. Le 30 novembre 2026 est un lundi.

	Contexte:
		Étant donné les événements :
			| nom           | priorité | début            | fin              | jours     |
			| Matinale      | show     | 2026-11-30 07:00 | 2026-11-30 09:00 | monday    |
			| Mercredi soir | show     | 2026-12-02 20:00 | 2026-12-02 21:00 | wednesday |
			| Sonia         | show     | 2026-11-30 10:00 | 2026-11-30 11:00 |           |
			| Les ahuris    | show     | 2026-12-01 10:00 | 2026-12-01 11:00 |           |
			| Journal       | show     | 2026-12-01 22:30 | 2026-12-01 23:00 | tuesday   |
			| Flash         | special  | 2026-12-03 21:30 | 2026-12-03 21:45 |           |
			| Nuit          | background_programming |    |                  |           |
		Et le plugin des rediffusions, chargé

	# ─── La grille ─────────────────────────────────────────

	Scénario: Une rediffusion rejoue, sur son créneau, la session de sa source, sous son nom
		Étant donné la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Quand la grille est lue
		Alors à « 2026-12-08 20:30 », l'événement actif est « Matinale », de « 2026-12-08 20:00 » à « 2026-12-08 22:00 »
		Et à « 2026-12-08 20:30 », il rejoue les mêmes sonores de la session de « Matinale » du « 2026-12-07 »

	Scénario: Une rediffusion de la liste la tire de nouveau
		Étant donné la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, sa liste
		Quand la grille est lue
		Alors à « 2026-12-08 20:30 », il rejoue la liste de la session de « Matinale » du « 2026-12-07 »

	Scénario: Une rediffusion ne joue pas après une session annulée de sa source
		Étant donné la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Et la session du « 2026-12-07 » de « Matinale » est annulée
		Quand la grille est lue
		Alors à « 2026-12-08 20:30 », le fil musical « Nuit » joue
		Et à « 2026-12-15 20:30 », l'événement actif est « Matinale », de « 2026-12-15 20:00 » à « 2026-12-15 22:00 »

	Scénario: La rediffusion d'un créneau en alternance rejoue l'émission que la rotation y a fait jouer
		Étant donné le plugin des émissions en alternance, chargé
		Et l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Sonia », « Les ahuris », « Sonia »
		Et la rediffusion « Jeudi soir » de « Mercredi soir », J+1, le jeudi de 22:00 à 23:00, ses mêmes sonores
		Quand la grille est lue
		Alors à « 2026-12-03 22:30 », l'événement actif est « Sonia », de « 2026-12-03 22:00 » à « 2026-12-03 23:00 »
		Et à « 2026-12-10 22:30 », l'événement actif est « Les ahuris », de « 2026-12-10 22:00 » à « 2026-12-10 23:00 »
		Et à « 2026-12-10 22:30 », il rejoue les mêmes sonores de la session de « Les ahuris » du « 2026-12-09 »

	Scénario: La rediffusion d'un événement espacé ne joue qu'après les sessions qui ont joué
		Étant donné le plugin des émissions en alternance, chargé
		Et « Matinale » ne joue qu'une semaine sur deux, la semaine paire
		Et la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Quand la grille est lue
		Alors à « 2026-12-01 20:30 », le fil musical « Nuit » joue
		Et à « 2026-12-08 20:30 », l'événement actif est « Matinale », de « 2026-12-08 20:00 » à « 2026-12-08 22:00 »
		Et à « 2026-12-15 20:30 », le fil musical « Nuit » joue

	Scénario: Le calendrier exporté montre la rediffusion d'un créneau en alternance sous le nom public de l'émission, signalée
		https://github.com/dascritch/machincast/issues/303 : le plugin « push » publie la grille, show.rerun si la
		publication signale les rediffusions.

		Étant donné le plugin des émissions en alternance, chargé
		Et l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Sonia », « Les ahuris », « Sonia »
		Et le nom public de « Sonia » est « Sonia, la voix »
		Et la rediffusion « Jeudi soir » de « Mercredi soir », J+1, le jeudi de 22:00 à 23:00, ses mêmes sonores
		Quand le calendrier exporté est lu, le « 2026-12-01 10:00 »
		Alors il montre « Sonia, la voix », rediffusion du « 02/12/2026 », le « 2026-12-03 22:00 »
		Et il montre « Sonia, la voix », sans rediffusion, le « 2026-12-02 20:00 »

	# ─── La fiche de la source ─────────────────────────────

	Scénario: La section des rediffusions ne se montre que pour une émission ou un spécial d'une durée fixée
		https://github.com/dascritch/machincast/issues/721 : elle suit la case « Fin » et la priorité de la fiche.

		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-01 10:00:00 »
		Et les sections des rediffusions et des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors la fiche montre la section des rediffusions
		Quand je décoche la fin de la fiche
		Alors la fiche ne montre pas la section des rediffusions
		Quand je coche la fin de la fiche
		Alors la fiche montre la section des rediffusions
		Quand je choisis la priorité « Fil musical »
		Alors la fiche ne montre pas la section des rediffusions
		Quand je choisis la priorité « Émission »
		Alors la fiche montre la section des rediffusions
		Quand j'ouvre la fiche de l'événement « Nuit »
		Alors la fiche ne montre pas la section des rediffusions

	Scénario: Les rediffusions s'enregistrent avec la fiche de leur source, dans la même transaction
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-01 10:00:00 »
		Et les sections des rediffusions et des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et j'ajoute dans la fiche une rediffusion, « J+1 (mardi) » à 21:00, « Ses mêmes sonores », « Après chaque session »
		Et j'enregistre la fiche
		Alors la fiche signale « La rediffusion du 01/12/2026 à 21:00 chevauche « Journal », de même priorité ou plus haute. »
		Et « Matinale » n'a pas de rediffusion
		Quand je règle dans la fiche la première rediffusion à 20:00
		Et j'enregistre la fiche
		Alors « Matinale » a 1 rediffusion
		Et l'événement « Matinale ® J+1 » est une émission, du « 2026-12-01 20:00 » au « 2026-12-01 22:00 », le « tuesday »

	Scénario: Un événement qui a des rediffusions garde la section sans fin, mais son enregistrement est refusé
		https://github.com/dascritch/machincast/issues/721 : ses rediffusions restent visibles, pour être retirées.

		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-01 10:00:00 »
		Et la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Et les sections des rediffusions et des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je décoche la fin de la fiche
		Alors la fiche montre la section des rediffusions
		Quand j'enregistre la fiche
		Alors la fiche signale « Donnez une fin à l'événement, pour rediffuser ses sessions. »
		Et « Matinale » a 1 rediffusion

	# ─── La fiche d'une rediffusion ────────────────────────

	Scénario: Dans la fiche d'une rediffusion, seuls restent son nom interne, sa grille et sa section, même avec l'alternance
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-01 10:00:00 »
		Et la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Et les sections des rediffusions et des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale bis »
		Alors la fiche ne montre que son nom interne, sa grille et la section des rediffusions
		Quand j'ouvre la fiche de l'événement « Matinale »
		Alors la fiche montre sa liste, la section des rediffusions et le rythme de l'alternance

	Scénario: L'onglet Événements dit qu'une rediffusion rejoue sa source, et sa liste vide n'est pas une anomalie
		Étant donné la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Et le plugin des rediffusions, chargé dans l'interface
		Quand l'onglet Événements est lu
		Alors « Matinale bis » a pour récurrence « Rediffusion de « Matinale », J+1 », sans anomalie

	# ─── Le plugin ─────────────────────────────────────────

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin des rediffusions s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                              |
			| Machin_player    | « grid.substitutions »                                                              |
			| Machin_cast      | « grid.substitutions »                                                              |
			| Machin_webserver | « grid.substitutions »                                                              |
			| Machin_interface | « grid.substitutions », « interface.event_card », « interface.events_list »        |
