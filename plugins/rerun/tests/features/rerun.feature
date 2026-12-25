# language: fr
Fonctionnalité: Les rediffusions : un événement rejoue la session précédente d'une émission ou d'un spécial
	En tant que technicien antenne,
	je veux déclarer des événements qui sont rediffusés,
	afin de réduire les risques d'erreurs et accélérer les manipulations.

	https://github.com/dascritch/machincast/issues/664. Une rediffusion est un événement de la grille ; sa colonne
	properties a, sous la clé « rerun », sa source, son décalage, de 0 à 15 jours, et si elle rejoue les mêmes sonores
	ou la liste. Elle se règle dans la fiche de sa source. « Matinale » joue chaque lundi de 07:00 à 09:00, « Mercredi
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

	Scénario: La fiche d'une émission propose les jours de rediffusion, du même jour à J+15, nommés d'après le sien
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion
		Alors les boutons de la section sont « ➖ Retirer », « ➕ Ajouter une rediffusion »
		Et ses jours sont « Le même jour », « J+1 (mardi) », « J+2 (mercredi) », « J+3 (jeudi) », « J+4 (vendredi) », « J+5 (samedi) », « J+6 (dimanche) », « J+7 (lundi) », « J+8 (mardi) », « J+9 (mercredi) », « J+10 (jeudi) », « J+11 (vendredi) », « J+12 (samedi) », « J+13 (dimanche) », « J+14 (lundi) », « J+15 (mardi) »
		Et elle propose « Après chaque session », puis une seule fois après les sessions du « 07/12/2026 », du « 14/12/2026 »…

	Scénario: En anglais, les jours de rediffusion gardent leur majuscule
		https://github.com/dascritch/machincast/issues/1022
		Alors en anglais, la rediffusion d'un samedi se propose « The same day », « D+1 (Sunday) », « D+2 (Monday) »

	Scénario: Une rediffusion après chaque session est un événement qui revient, aux jours de sa source décalés
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+1 (mardi) » à 20:00, « Ses mêmes sonores », « Après chaque session »
		Et la section s'enregistre
		Alors l'événement « Matinale ® J+1 » est une émission, du « 2026-12-01 20:00 » au « 2026-12-01 22:00 », le « tuesday »
		Et ses propriétés sont la rediffusion de « Matinale », J+1, ses mêmes sonores

	Scénario: Le nom interne d'une rediffusion est toujours marqué « ® », numéroté pour un même décalage
		https://github.com/dascritch/machincast/issues/701

		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+1 (mardi) » à 18:00, « Ses mêmes sonores », « Après chaque session »
		Et j'ajoute une rediffusion, « J+1 (mardi) » à 13:00, « Sa liste, tirée de nouveau », « Après chaque session »
		Et la section s'enregistre
		Alors l'événement « Matinale ® J+1 » est une émission, du « 2026-12-01 18:00 » au « 2026-12-01 20:00 », le « tuesday »
		Et l'événement « Matinale ® J+1 2 » est une émission, du « 2026-12-01 13:00 » au « 2026-12-01 15:00 », le « tuesday »

	Scénario: Une rediffusion d'une seule session est un événement ponctuel
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+2 (mercredi) » à 06:00, « Sa liste, tirée de nouveau », « Une seule fois, après la session du 07/12/2026 »
		Et la section s'enregistre
		Alors l'événement « Matinale ® J+2 » est une émission, du « 2026-12-09 06:00 » au « 2026-12-09 08:00 », sans jour
		Et ses propriétés sont la rediffusion de « Matinale », J+2, sa liste

	Scénario: Rouverte, la fiche montre ses rediffusions, qui suivent ses changements, ou se suppriment
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+1 (mardi) » à 20:00, « Ses mêmes sonores », « Après chaque session »
		Et j'ajoute une rediffusion, « J+2 (mercredi) » à 06:00, « Sa liste, tirée de nouveau », « Une seule fois, après la session du 07/12/2026 »
		Et la section s'enregistre
		Et j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Alors elle montre « J+1 (mardi) » à 20:00, « Ses mêmes sonores », « Après chaque session »
		Et elle montre « J+2 (mercredi) » à 06:00, « Sa liste, tirée de nouveau », « Une seule fois, après la session du 07/12/2026 »
		Quand je règle la première rediffusion à 19:00
		Et je retire la seconde rediffusion
		Et la section s'enregistre
		Alors l'événement « Matinale ® J+1 » est une émission, du « 2026-12-01 19:00 » au « 2026-12-01 21:00 », le « tuesday »
		Et l'événement « Matinale ® J+2 » est supprimé
		Et « Matinale » a 1 rediffusion

	Scénario: Une rediffusion qui chevauche un événement de même priorité ou plus haute est refusée
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+1 (mardi) » à 21:00, « Ses mêmes sonores », « Après chaque session »
		Alors la section refuse l'enregistrement : « La rediffusion du 01/12/2026 à 21:00 chevauche « Journal », de même priorité ou plus haute. »

	Scénario: Une rediffusion peut chevaucher le fil musical
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+3 (jeudi) » à 18:00, « Ses mêmes sonores », « Après chaque session »
		Et la section s'enregistre
		Alors « Matinale » a 1 rediffusion

	Scénario: Seule une émission ou un spécial se rediffuse
		Quand j'ouvre la section des rediffusions de « Nuit », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion
		Alors la section refuse l'enregistrement : « Seule une émission ou un spécial se rediffuse. »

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

	Scénario: La fiche d'une rediffusion fixe ses réglages, dit ce qu'elle rediffuse, et mène à la fiche de sa source
		Étant donné la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Quand j'ouvre la section des rediffusions de « Matinale bis », le « 2026-12-01 10:00 »
		Alors la section fixe les réglages de l'événement
		Et elle dit « Rediffusion de « Matinale », J+1 (mardi) : ses mêmes sonores. Ses réglages sont ceux de la session rejouée. »
		Quand je clique sur le nom de la source
		Alors la section ouvre la fiche de l'événement « Matinale »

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
			| Machin_webserver | « grid.substitutions »                                                              |
			| Machin_interface | « grid.substitutions », « interface.event_card », « interface.events_list »        |
