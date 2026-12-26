# language: fr
Fonctionnalité: Les règles des rediffusions, sans base
	En tant que technicien antenne,
	je veux régler les rediffusions d'une émission dans sa fiche,
	afin de réduire les risques d'erreurs et accélérer les manipulations.

	https://github.com/dascritch/machincast/issues/917 : la section de la fiche et l'onglet Événements, sur une grille en
	mémoire. rerun.feature les montre dans MachinCast, sur la base de test, avec la grille que lit Machin player. Le 30
	novembre 2026 est un lundi.

	Contexte:
		Étant donné les événements en mémoire :
			| nom           | priorité | début            | fin              | jours     |
			| Matinale      | show     | 2026-11-30 07:00 | 2026-11-30 09:00 | monday    |
			| Mercredi soir | show     | 2026-12-02 20:00 | 2026-12-02 21:00 | wednesday |
			| Sonia         | show     | 2026-11-30 10:00 | 2026-11-30 11:00 |           |
			| Les ahuris    | show     | 2026-12-01 10:00 | 2026-12-01 11:00 |           |
			| Journal       | show     | 2026-12-01 22:30 | 2026-12-01 23:00 | tuesday   |
			| Flash         | special  | 2026-12-03 21:30 | 2026-12-03 21:45 |           |
			| Nuit          | background_programming |    |                  |           |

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

	Scénario: Un nom déjà pris par un autre événement est numéroté
		Étant donné en mémoire, la rediffusion « Matinale ® J+1 » de « Sonia », J+1, le mardi de 05:00 à 06:00, sa liste
		Quand j'ouvre la section des rediffusions de « Matinale », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+1 (mardi) » à 20:00, « Ses mêmes sonores », « Après chaque session »
		Et la section s'enregistre
		Alors l'événement « Matinale ® J+1 2 » est une émission, du « 2026-12-01 20:00 » au « 2026-12-01 22:00 », le « tuesday »

	Scénario: Le décalage d'une rediffusion passe à la semaine suivante
		Quand j'ouvre la section des rediffusions de « Mercredi soir », le « 2026-12-01 10:00 »
		Et j'ajoute une rediffusion, « J+6 (mardi) » à 20:00, « Ses mêmes sonores », « Après chaque session »
		Et la section s'enregistre
		Alors l'événement « Mercredi soir ® J+6 » est une émission, du « 2026-12-08 20:00 » au « 2026-12-08 21:00 », le « tuesday »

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

	Plan du scénario: Sans fiche, l'encart des rediffusions ne se montre que pour une émission ou un spécial d'une durée fixée en base
		Quand j'ouvre la section des rediffusions de « <événement> », le « 2026-12-01 10:00 »
		Alors l'encart des rediffusions <état>

		Exemples:
			| événement | état             |
			| Matinale  | se montre        |
			| Flash     | se montre        |
			| Nuit      | ne se montre pas |

	# ─── La fiche d'une rediffusion ────────────────────────

	Scénario: La fiche d'une rediffusion fixe ses réglages, dit ce qu'elle rediffuse, et mène à la fiche de sa source
		Étant donné en mémoire, la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, ses mêmes sonores
		Quand j'ouvre la section des rediffusions de « Matinale bis », le « 2026-12-01 10:00 »
		Alors la section fixe les réglages de l'événement
		Et elle dit « Rediffusion de « Matinale », J+1 (mardi) : ses mêmes sonores. Ses réglages sont ceux de la session rejouée. »
		Quand je clique sur le nom de la source
		Alors la section ouvre la fiche de l'événement « Matinale »

	Scénario: La fiche d'une rediffusion dit que sa source n'est plus en base
		Étant donné en mémoire, la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, sa liste
		Et « Matinale » est supprimé en mémoire
		Quand j'ouvre la section des rediffusions de « Matinale bis », le « 2026-12-01 10:00 »
		Alors elle dit « Rediffusion de « un événement qui n'est plus en base », J+1 (mardi) : sa liste. Ses réglages sont ceux de la session rejouée. »

	# ─── L'onglet Événements ───────────────────────────────

	Scénario: L'onglet Événements dit ce que rejoue chaque rediffusion, dont la liste vide n'est pas une anomalie
		Étant donné en mémoire, la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00, sa liste
		Et en mémoire, la rediffusion « Perdue » d'un événement effacé
		Alors l'onglet Événements note « Rediffusion de « Matinale », J+1 » pour « Matinale bis »
		Et l'onglet Événements note « Rediffusion de « ? », J+1 » pour « Perdue »
		Et il ne note rien pour les autres événements
