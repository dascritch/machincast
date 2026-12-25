# language: fr
Fonctionnalité: Les émissions en alternance : un événement méta joue, selon la semaine du mois, l'une de ses émissions
	En tant que responsable d'antenne,
	je veux identifier les émissions qui se partagent le même créneau horaire en fonction de la semaine,
	afin de donner la bonne indication sur le calendrier, sur l'affichage public et jouer le bon sonore programmé.

	https://github.com/dascritch/machincast/issues/609, ticket enfant de
	https://github.com/dascritch/machincast/issues/606. « Mercredi soir », le mercredi de 20 h à 21 h, est l'événement
	méta : il fait jouer « Sonia », « Les ahuris » ou « Zôtre », selon la semaine du mois, ou une semaine sur deux, par
	quinzaine, comptée depuis sa première occurrence, le 2 décembre. Son alternance est rangée dans sa colonne
	properties, sous la clé « alternation ». Décembre 2026 a cinq mercredis : le 2, le 9, le 16, le 23 et le 30.

	Contexte:
		Étant donné les événements :
			| nom           | priorité | début            | fin              | jours     |
			| Mercredi soir | show     | 2026-12-02 20:00 | 2026-12-02 21:00 | wednesday |
			| Sonia         | show     | 2026-11-30 10:00 | 2026-11-30 11:00 | monday    |
			| Les ahuris    | show     | 2026-12-01 10:00 | 2026-12-01 11:00 |           |
			| Zôtre         | show     | 2026-12-01 14:00 | 2026-12-01 15:00 |           |
			| Matinale      | show     | 2026-12-01 07:00 | 2026-12-01 09:00 |           |
			| Panne         | fallback |                  |                  |           |
		Et le plugin des émissions en alternance, chargé

	# ─── La grille ─────────────────────────────────────────

	Scénario: Chaque mercredi joue l'émission de sa semaine dans le mois, sous son nom
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Zôtre » le 16, « Les ahuris » le 23, « Sonia » le 30

	Scénario: Un passage choisi à la main l'emporte sur la rotation
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et le passage du « 2026-12-16 » de « Mercredi soir » choisi : « Sonia »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Sonia » le 16, « Les ahuris » le 23, « Sonia » le 30

	Scénario: Par quinzaine, deux émissions alternent une semaine sur deux, depuis la première occurrence, même d'un mois à l'autre
		Étant donné l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Zôtre » le 9, « Sonia » le 16, « Zôtre » le 23, « Sonia » le 30
		Et le calendrier de janvier 2027 montre « Zôtre » le 6, « Sonia » le 13, « Zôtre » le 20, « Sonia » le 27

	Scénario: Par quinzaine aussi, un passage choisi à la main l'emporte
		Étant donné l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Et le passage du « 2026-12-16 » de « Mercredi soir » choisi : « Zôtre »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Zôtre » le 9, « Zôtre » le 16, « Zôtre » le 23, « Sonia » le 30

	Scénario: Une semaine sur trois, trois émissions alternent, depuis la première occurrence
		Étant donné l'alternance d'une semaine sur 3 de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Zôtre » le 16, « Sonia » le 23, « Les ahuris » le 30
		Et le calendrier de janvier 2027 montre « Zôtre » le 6, « Sonia » le 13, « Les ahuris » le 20, « Zôtre » le 27

	Scénario: Une semaine sur quatre, la rotation revient toutes les quatre semaines
		Étant donné l'alternance d'une semaine sur 4 de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Sonia »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Zôtre » le 16, « Sonia » le 23, « Sonia » le 30
		Et le calendrier de janvier 2027 montre « Les ahuris » le 6, « Zôtre » le 13, « Sonia » le 20, « Sonia » le 27

	Plan du scénario: Le rang d'un jour dans sa quinzaine, depuis la première occurrence
		Alors depuis le « 2026-12-02 », le « <jour> » est la <rang> semaine de sa quinzaine

		Exemples:
			| jour       | rang |
			| 2026-12-02 | 1    |
			| 2026-12-08 | 1    |
			| 2026-12-09 | 2    |
			| 2026-12-16 | 1    |
			| 2027-01-06 | 2    |

	Scénario: Une semaine sans émission dans la rotation joue l'événement méta lui-même
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », —
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Zôtre » le 16, « Les ahuris » le 23, « Mercredi soir » le 30

	Scénario: La prochaine diffusion de chaque émission, dans l'onglet Événements, suit la rotation
		https://github.com/dascritch/machincast/issues/670 : la colonne « Prochaine diffusion » de l'onglet Événements
		donne à chaque émission l'occurrence de l'événement méta qui la fait jouer.

		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », —
		Quand la prochaine diffusion des événements est lue, le « 2026-12-03 10:00 »
		Alors la prochaine diffusion est :
			| événement     | prochaine diffusion |
			| Sonia         | 2027-01-06 20:00    |
			| Les ahuris    | 2026-12-09 20:00    |
			| Zôtre         | 2026-12-16 20:00    |
			| Mercredi soir | 2026-12-30 20:00    |
			| Matinale      | aucune              |

	Scénario: Les émissions de l'alternance sont hors grille : leurs propres dates ne jouent pas
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand la grille est lue
		Alors la grille lue a « Mercredi soir », « Matinale »

	Scénario: Une émission choisie qui n'est pas parmi celles de l'alternance est ignorée
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et le passage du « 2026-12-16 » de « Mercredi soir » choisi : « Matinale »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Zôtre » le 16, « Les ahuris » le 23, « Sonia » le 30

	Plan du scénario: Le rang d'un jour parmi les mêmes jours de son mois
		Alors le « <jour> » est le <rang> de son mois

		Exemples:
			| jour       | rang |
			| 2026-12-02 | 1    |
			| 2026-12-07 | 1    |
			| 2026-12-08 | 2    |
			| 2026-12-28 | 4    |
			| 2026-12-29 | 5    |
			| 2026-12-31 | 5    |

	# ─── La fiche de l'événement méta ──────────────────────

	Scénario: La fiche de l'événement méta montre ses émissions, leur rotation et ses prochains passages
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », —
		Et le passage du « 2026-12-16 » de « Mercredi soir » choisi : « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Alors la récurrence est « Créneau en alternance », et la section remplace la liste de lecture
		Et son rythme est « Par mois, selon la semaine du mois », parmi « Par mois, selon la semaine du mois », « Par quinzaine, une semaine sur deux », « Une semaine sur trois », « Une semaine sur quatre »
		Et elle propose les émissions « Les ahuris », « Matinale », « Sonia », « Zôtre », dont « Les ahuris », « Sonia », « Zôtre » sont cochées
		Et sa rotation est :
			| rang                  | émission                |
			| 1er mercredi du mois  | Sonia                   |
			| 2e mercredi du mois   | Les ahuris              |
			| 3e mercredi du mois   | Zôtre                   |
			| 4e mercredi du mois   | Les ahuris              |
			| 5e mercredi du mois   | — l'événement lui-même  |
		Et ses 8 prochains passages commencent par :
			| passage                       | émission                            |
			| mercredi 02/12/2026 à 20:00   | Selon la rotation : Sonia           |
			| mercredi 09/12/2026 à 20:00   | Selon la rotation : Les ahuris      |
			| mercredi 16/12/2026 à 20:00   | Sonia                               |
			| mercredi 23/12/2026 à 20:00   | Selon la rotation : Les ahuris      |
			| mercredi 30/12/2026 à 20:00   | Selon la rotation : — l'événement lui-même |
		Et la section ne signale aucun changement

	Scénario: Choisir un passage, puis enregistrer, range l'alternance sous la clé du plugin, sans toucher au reste
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et la propriété « note » de « Mercredi soir » : « à relire »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je choisis « Zôtre » pour le passage du « 2026-12-09 »
		Alors la section signale un changement
		Quand la section s'enregistre
		Alors « Mercredi soir » a pour propriétés :
			"""
			{"note": "à relire", "alternation": {"mode": "monthly", "candidates": [2, 3, 4], "rotation": {"1": 2, "2": 3, "3": 4, "4": 3, "5": 2}, "choices": {"2026-12-09": 4}}}
			"""

	Scénario: Par quinzaine, la fiche ne montre que deux semaines, chacune avec son prochain passage
		Étant donné l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-12-05 10:00 »
		Alors son rythme est « Par quinzaine, une semaine sur deux »
		Et sa rotation est :
			| rang                                         | émission |
			| 1re semaine de la quinzaine, dont le 16/12/2026 | Sonia    |
			| 2e semaine de la quinzaine, dont le 09/12/2026  | Zôtre    |
		Et ses 8 prochains passages commencent par :
			| passage                       | émission                    |
			| mercredi 09/12/2026 à 20:00   | Selon la rotation : Zôtre   |
			| mercredi 16/12/2026 à 20:00   | Selon la rotation : Sonia   |

	Scénario: Une semaine sur trois, la fiche montre trois semaines, chacune avec son prochain passage
		Étant donné l'alternance d'une semaine sur 3 de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-12-05 10:00 »
		Alors son rythme est « Une semaine sur trois »
		Et sa rotation est :
			| rang                                   | émission   |
			| 1re semaine sur 3, dont le 23/12/2026 | Sonia      |
			| 2e semaine sur 3, dont le 09/12/2026  | Les ahuris |
			| 3e semaine sur 3, dont le 16/12/2026  | Zôtre      |

	Scénario: Passer du mois à une semaine sur quatre change la rotation, et s'enregistre
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je choisis le rythme « Une semaine sur quatre »
		Alors la section signale un changement
		Et la rotation montre 4 semaines
		Quand la section s'enregistre
		Alors « Mercredi soir » a pour propriétés :
			"""
			{"alternation": {"mode": "four_weekly", "candidates": [2, 3, 4], "rotation": {"1": 2, "2": 3, "3": 4, "4": 3}, "choices": {}}}
			"""

	Scénario: Passer du mois à la quinzaine change la rotation, et s'enregistre
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je choisis le rythme « Par quinzaine, une semaine sur deux »
		Alors la section signale un changement
		Et la rotation montre 2 semaines
		Et le passage du « 2026-12-09 » est « Selon la rotation : Les ahuris »
		Quand la section s'enregistre
		Alors « Mercredi soir » a pour propriétés :
			"""
			{"alternation": {"mode": "fortnightly", "candidates": [2, 3, 4], "rotation": {"1": 2, "2": 3}, "choices": {}}}
			"""

	Scénario: Créer une émission sur le créneau partagé l'ajoute, cochée, et l'enregistre avec l'événement méta
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Alors le bouton « Créer une émission sur ce créneau partagé » est à côté de « Émissions qui se partagent le créneau »
		Quand je crée l'émission « Clara » sur ce créneau partagé
		Alors elle propose les émissions « Les ahuris », « Matinale », « Sonia », « Zôtre », « Clara (à créer) », dont « Les ahuris », « Sonia », « Zôtre », « Clara (à créer) » sont cochées
		Et la section signale un changement
		Et l'événement « Clara » n'existe pas encore
		Quand je choisis « Clara (à créer) » pour le 5e rang de la rotation
		Et la section s'enregistre
		Alors l'événement « Clara » est une émission, de « 2026-12-02 20:00 » à « 2026-12-02 21:00 », sans jour de récurrence
		Et l'alternance de « Mercredi soir » a « Clara » parmi ses émissions, et au 5e rang de sa rotation
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Les ahuris » le 9, « Zôtre » le 16, « Les ahuris » le 23, « Clara » le 30

	Scénario: L'émission créée sur le créneau partagé prend son nom pour nom public, et hérite de l'événement méta
		Étant donné « Mercredi soir » masque ses sonores, passe en fin de liste au secours « Panne », et a pour secours de stream tombé « Panne »
		Et l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je crée l'émission « Clara » sur ce créneau partagé
		Et la section s'enregistre
		Alors l'événement « Clara » a pour nom public « Clara »
		Et « Clara » masque ses sonores, passe en fin de liste au secours « Panne », et a pour secours de stream tombé « Panne »

	Scénario: Sans masquage, fin de liste ni secours, l'émission créée n'en a pas non plus
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je crée l'émission « Clara » sur ce créneau partagé
		Et la section s'enregistre
		Alors « Clara » laisse décider le masquage, rejoue sa liste, sans secours
		Et « Clara » a pour propriétés :
			"""
			{}
			"""

	Scénario: Une émission à créer au nom déjà pris n'est pas ajoutée, et la section dit pourquoi
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je crée l'émission « Matinale » sur ce créneau partagé
		Alors elle propose les émissions « Les ahuris », « Matinale », « Sonia », « Zôtre », dont aucune n'est cochée
		Et elle dit, sous ses émissions, « Un autre événement s'appelle déjà « Matinale ». »

	Scénario: La même émission à créer n'est ajoutée qu'une fois
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je crée l'émission « Clara » sur ce créneau partagé
		Et je crée l'émission « Clara » sur ce créneau partagé
		Alors elle propose les émissions « Les ahuris », « Matinale », « Sonia », « Zôtre », « Clara (à créer) », dont « Clara (à créer) » sont cochées
		Et elle dit, sous ses émissions, « Un autre événement s'appelle déjà « Clara ». »

	Scénario: Abandonner la création ne change rien
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et j'abandonne la création d'une émission sur ce créneau partagé, par « Annuler la création »
		Alors elle propose les émissions « Les ahuris », « Matinale », « Sonia », « Zôtre », dont aucune n'est cochée
		Et la section ne signale aucun changement

	Scénario: Retirer une émission la retire de la rotation, qui revient à l'événement lui-même
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je décoche l'émission « Sonia »
		Alors la rotation est « — l'événement lui-même », « Les ahuris », « Zôtre », « Les ahuris », « — l'événement lui-même »

	Scénario: Sans émission cochée, l'enregistrement est refusé
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je choisis la récurrence « Créneau en alternance »
		Alors la section remplace la liste de lecture
		Et la section refuse l'enregistrement : « Choisissez au moins une émission qui partage le créneau. »

	Scénario: Revenir à « Hebdomadaire » retire l'alternance, et rend la liste de lecture
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je choisis la récurrence « Hebdomadaire »
		Alors la section ne remplace plus la liste de lecture
		Quand la section s'enregistre
		Alors « Mercredi soir » a pour propriétés :
			"""
			{}
			"""

	Scénario: Pour un nouvel événement, les passages à venir attendent son enregistrement
		Quand j'ouvre la section des émissions en alternance d'un nouvel événement, le « 2026-11-23 10:00 »
		Alors la récurrence est « Hebdomadaire »
		Et elle dit « Enregistrez l'événement pour voir ses passages à venir. »
		Et sa rotation est par « 1re semaine du mois », « 2e semaine du mois », « 3e semaine du mois », « 4e semaine du mois », « 5e semaine du mois »

	# ─── La récurrence, seulement avec un jour de la semaine ─────

	Scénario: La récurrence ne se choisit qu'une fois un jour de la semaine coché
		Quand j'ouvre la section des émissions en alternance d'un nouvel événement, le « 2026-11-23 10:00 »
		Alors la récurrence ne se choisit pas, et dit « Cochez d'abord un jour de la semaine : l'événement revient les jours de la récurrence »
		Quand la fiche coche le jour « mercredi » de la récurrence
		Alors la récurrence se choisit
		Quand la fiche décoche tous les jours de la récurrence
		Alors la récurrence ne se choisit pas, et dit « Cochez d'abord un jour de la semaine : l'événement revient les jours de la récurrence »

	Scénario: Une alternance déjà choisie revient toujours à « Hebdomadaire », mais ne s'enregistre pas sans jour de la semaine
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et la fiche décoche tous les jours de la récurrence
		Alors la récurrence se choisit
		Et la section refuse l'enregistrement : « Cochez un jour de la semaine : l'événement revient les jours de la récurrence. »
		Quand je choisis la récurrence « Hebdomadaire »
		Alors la récurrence ne se choisit pas, et dit « Cochez d'abord un jour de la semaine : l'événement revient les jours de la récurrence »

	Scénario: Dans la fiche, cocher un jour de la récurrence rend la récurrence choisissable
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors la récurrence de la fiche ne se choisit pas
		Quand je coche le jour « mercredi » de la récurrence de la fiche
		Alors la récurrence de la fiche se choisit

	Scénario: Sans alternance, la section est cachée et ne décale pas la liste de lecture de la fiche
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Alors la section des émissions en alternance est cachée, et la liste de lecture alignée sur le formulaire
		Quand je coche le jour « mercredi » de la récurrence de la fiche
		Et je choisis la récurrence « Créneau en alternance » dans la fiche
		Alors la section des émissions en alternance remplace la liste de lecture

	# ─── La fiche d'une émission de l'alternance ───────────

	Scénario: La fiche d'une émission de l'alternance montre, à la place de l'encadré de sa grille, le créneau qu'elle partage, et ses émissions en tableau
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Les ahuris »
		Alors la fiche montre, à la place de l'encadré de la grille, l'encadré « Créneau partagé » : « Cette émission partage le créneau « Mercredi soir », le mercredi de 20h à 21h. »
		Et son tableau est :
			| Rotation                    | Prochain passage            | Émission   |
			| 1er et 5e mercredi du mois  | mercredi 02/12/2026 à 20:00 | Sonia      |
			| 2e et 4e mercredi du mois   | mercredi 09/12/2026 à 20:00 | Les ahuris |
			| 3e mercredi du mois         | mercredi 16/12/2026 à 20:00 | Zôtre      |
		Et seule la ligne « Les ahuris », l'émission de la fiche, est en gras
		Quand je double-clique sur la ligne « Les ahuris » du tableau
		Alors l'onglet ouvert est la fiche de l'événement « Les ahuris »
		Quand je double-clique sur la ligne « Zôtre » du tableau
		Alors l'onglet ouvert est la fiche de l'événement « Zôtre »
		Et la fiche montre, à la place de l'encadré de la grille, l'encadré « Créneau partagé » : « Cette émission partage le créneau « Mercredi soir », le mercredi de 20h à 21h. »
		Quand j'ouvre la fiche de l'événement « Matinale »
		Alors la fiche montre l'encadré de la grille

	Scénario: Une émission de l'alternance, réglée à l'heure du créneau, s'enregistre sans le chevaucher
		https://github.com/dascritch/machincast/issues/702 : elle ne joue jamais son propre créneau ; c'est le créneau en
		alternance qui la fait jouer.

		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et « Sonia » réglée à l'heure du créneau, le mercredi de 20:00 à 21:00, depuis le 2026-12-02
		Et le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Sonia »
		Et je saisis le nom public « Sonia, la voix »
		Et j'enregistre la fiche
		Alors l'événement « Sonia » a pour nom public « Sonia, la voix »

	Scénario: Deux émissions d'un même créneau, l'une les semaines paires, l'autre les impaires, s'enregistrent
		https://github.com/dascritch/machincast/issues/712 : le chevauchement se vérifie avec le rythme que la section
		écrit ; « Sonia » dure deux heures, « Mercredi soir » une, sans événement méta.

		Étant donné « Mercredi soir » au rythme « fortnightly », semaine 2
		Et « Sonia » réglée à l'heure du créneau, le mercredi de 20:00 à 22:00, depuis le 2026-12-02
		Et le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Sonia »
		Et je choisis, dans la fiche, la récurrence « Quinzomadaire » et la semaine « Semaine impaire »
		Et j'enregistre la fiche
		Alors « Sonia » a pour propriétés :
			"""
			{"alternation": {"frequency": "fortnightly", "week": 1}}
			"""

	Scénario: Une émission de chaque semaine chevauche, sur le même créneau, une émission par quinzaine
		https://github.com/dascritch/machincast/issues/712 : la semaine paire de « Mercredi soir », la première après
		l'horloge, est le 9 décembre.

		Étant donné « Mercredi soir » au rythme « fortnightly », semaine 2
		Et « Sonia » réglée à l'heure du créneau, le mercredi de 20:00 à 22:00, depuis le 2026-12-02
		Et le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Sonia »
		Et je saisis le nom public « Sonia, la voix »
		Et j'enregistre la fiche
		Alors la fiche signale « Chevauche l'événement « Mercredi soir », de même priorité, le 09/12/2026 à 20:00. »

	Scénario: « Vérifier la grille » signale les choix à venir qui ne jouent plus, et les retire sans toucher aux autres
		https://github.com/dascritch/machincast/issues/703 : un choix pour un jour qui n'est plus une session du créneau,
		ou pour une émission qui n'est plus dans son alternance, ne joue plus. Un choix passé reste, comme l'historique.

		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et le passage du « 2026-11-25 » de « Mercredi soir » choisi : « Zôtre »
		Et le passage du « 2026-12-10 » de « Mercredi soir » choisi : « Zôtre »
		Et le passage du « 2026-12-16 » de « Mercredi soir » choisi : « Matinale »
		Et le passage du « 2026-12-23 » de « Mercredi soir » choisi : « Sonia »
		Et le plugin, qui répond à « Vérifier la grille »
		Quand la grille est vérifiée, le « 2026-12-01 10:00 »
		Alors les restes périmés signalés sont :
			| reste                                                                                       |
			| Choix du 10/12/2026 dans l'alternance de « Mercredi soir », qui n'a plus de session ce jour-là |
			| Choix du 16/12/2026 dans l'alternance de « Mercredi soir », pour une émission qui n'y est plus |
		Quand les restes périmés signalés sont retirés
		Alors « Mercredi soir » a pour propriétés :
			"""
			{"alternation": {"mode": "monthly", "candidates": [2, 3, 4], "rotation": {"1": 2, "2": 3, "3": 4, "4": 3, "5": 2}, "choices": {"2026-11-25": 4, "2026-12-23": 2}}}
			"""

	Scénario: Les émissions d'un créneau supprimé reprennent leurs propres dates, dans le calendrier, sans doublon avant
		https://github.com/dascritch/machincast/issues/705 : le calendrier relit les événements supprimés, pour leurs
		occurrences d'avant leur suppression ; le créneau ne fait plus jouer ses émissions après la sienne. Sonia joue
		les semaines impaires, Zôtre les paires : le 2 et le 9, c'est le créneau qui les a fait jouer.

		Étant donné l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Et « Sonia » réglée à l'heure du créneau, le mercredi de 20:00 à 21:00, depuis le 2026-12-02
		Et « Zôtre » réglée à l'heure du créneau, le mercredi de 20:00 à 21:00, depuis le 2026-12-02
		Et « Sonia » au rythme « fortnightly », semaine 1
		Et « Zôtre » au rythme « fortnightly », semaine 2
		Et « Mercredi soir » supprimé le « 2026-12-10 12:00 »
		Quand la grille du calendrier est lue, événements supprimés compris
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Zôtre » le 9, « Sonia » le 16, « Zôtre » le 23, « Sonia » le 30

	Scénario: Une émission d'un créneau supprimé, encore dans une alternance en service, reste hors grille
		Étant donné l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Et l'événement « Jeudi soir », le jeudi de 20:00 à 21:00, depuis le 2026-12-03
		Et l'alternance par quinzaine de « Jeudi soir » : « Sonia », « Les ahuris »
		Et « Sonia » réglée à l'heure du créneau, le mercredi de 20:00 à 21:00, depuis le 2026-12-02
		Et « Sonia » au rythme « fortnightly », semaine 1
		Et « Mercredi soir » supprimé le « 2026-12-10 12:00 »
		Quand la grille du calendrier est lue, événements supprimés compris
		Alors le calendrier de décembre 2026 montre « Sonia » le 2, « Zôtre » le 9

	Scénario: Par quinzaine, avec une seule autre émission
		Étant donné l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Quand j'ouvre la section des émissions en alternance de « Sonia », le « 2026-11-23 10:00 »
		Alors la section remplace l'encadré de la grille par « Cette émission partage le créneau « Mercredi soir », le mercredi de 20h à 21h. »
		Et son tableau est :
			| Rotation                    | Prochain passage            | Émission |
			| 1re semaine de la quinzaine | mercredi 02/12/2026 à 20:00 | Sonia    |
			| 2e semaine de la quinzaine  | mercredi 09/12/2026 à 20:00 | Zôtre    |
		Et seule la ligne « Sonia », l'émission de la fiche, est en gras

	Scénario: Un événement méta qui revient deux jours par semaine, à la demi-heure, les dit
		Étant donné « Mercredi soir » revient le lundi et le mercredi, de 20:30 à 21:00
		Et l'alternance par quinzaine de « Mercredi soir » : « Sonia », « Zôtre »
		Quand j'ouvre la section des émissions en alternance de « Zôtre », le « 2026-11-23 10:00 »
		Alors la section remplace l'encadré de la grille par « Cette émission partage le créneau « Mercredi soir », le lundi et le mercredi de 20h30 à 21h. »
		Et son tableau est :
			| Rotation                    | Prochain passage          | Émission |
			| 1re semaine de la quinzaine | lundi 30/11/2026 à 20:30  | Sonia    |
			| 2e semaine de la quinzaine  | lundi 07/12/2026 à 20:30  | Zôtre    |

	Scénario: Une émission choisie seulement à la main, ou hors de la rotation, le dit
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Sonia », « Zôtre », « Sonia », « Sonia »
		Et « Les ahuris » et « Matinale » sont aussi parmi les émissions de « Mercredi soir »
		Et le passage du « 2026-12-09 » de « Mercredi soir » choisi : « Les ahuris »
		Quand j'ouvre la section des émissions en alternance de « Zôtre », le « 2026-11-23 10:00 »
		Alors son tableau est :
			| Rotation                     | Prochain passage            | Émission   |
			| 1er, 2e, 4e et 5e mercredi du mois | mercredi 02/12/2026 à 20:00 | Sonia      |
			| Choisie à la main            | mercredi 09/12/2026 à 20:00 | Les ahuris |
			| 3e mercredi du mois          | mercredi 16/12/2026 à 20:00 | Zôtre      |
			| Hors de la rotation          | —                           | Matinale   |

	Scénario: La fiche de l'événement méta, ou d'un événement hors de toute alternance, garde l'encadré de sa grille
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Alors la section laisse l'encadré de la grille
		Quand j'ouvre la section des émissions en alternance de « Matinale », le « 2026-11-23 10:00 »
		Alors la section laisse l'encadré de la grille

	Scénario: Une émission retirée de l'alternance retrouve l'encadré de sa grille
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Sonia », « Zôtre », « Sonia », « Sonia »
		Quand j'ouvre la section des émissions en alternance de « Les ahuris », le « 2026-11-23 10:00 »
		Alors la section laisse l'encadré de la grille

	# ─── Le rythme d'un événement qui revient (https://github.com/dascritch/machincast/issues/661) ───
	#
	# Selon le numéro ISO de la semaine : en décembre 2026, le 2 est en semaine 49, le 9 en 50, le 16 en 51, le 23
	# en 52, le 30 en 53 ; en janvier 2027, le 6 en semaine 1, le 13 en 2, le 20 en 3, le 27 en 4.

	Scénario: Un événement quinzomadaire, semaine paire, ne joue que les semaines paires, même après une année de 53 semaines
		Étant donné « Mercredi soir » au rythme « fortnightly », semaine 2
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Mercredi soir » le 9, « Mercredi soir » le 23
		Et le calendrier de janvier 2027 montre « Mercredi soir » le 13, « Mercredi soir » le 27

	Scénario: Toutes les 3 semaines, la semaine 2 du numéro ISO
		Étant donné « Mercredi soir » au rythme « three_weekly », semaine 2
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Mercredi soir » le 9, « Mercredi soir » le 30
		Et le calendrier de janvier 2027 montre « Mercredi soir » le 13

	Scénario: Mensuel, le 3e mercredi du mois
		Étant donné « Mercredi soir » au rythme « monthly », semaine 3
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Mercredi soir » le 16
		Et le calendrier de janvier 2027 montre « Mercredi soir » le 20

	Scénario: La récurrence propose ses rythmes ; chacun, sa semaine, préchoisie selon le jour du début
		Quand j'ouvre la section des émissions en alternance d'un nouvel événement, le « 2026-11-23 10:00 »
		Et la fiche coche le jour « mercredi » de la récurrence
		Et le jour du début de la fiche est le « 2026-12-16 »
		Alors la récurrence est « Hebdomadaire », parmi « Hebdomadaire », « Créneau en alternance », « Quinzomadaire », « Toutes les 3 semaines », « Toutes les 4 semaines », « Mensuel »
		Et la semaine ne se choisit pas
		Quand je choisis la récurrence « Quinzomadaire »
		Alors la semaine est « Semaine impaire », parmi « Semaine paire », « Semaine impaire »
		Quand je choisis la récurrence « Toutes les 3 semaines »
		Alors la semaine est « Semaine 3 », parmi « Semaine 1 », « Semaine 2 », « Semaine 3 »
		Quand je choisis la récurrence « Toutes les 4 semaines »
		Alors la semaine est « Semaine 3 », parmi « Semaine 1 », « Semaine 2 », « Semaine 3 », « Semaine 4 »
		Quand je choisis la récurrence « Mensuel »
		Alors la semaine est « 3e mercredi du mois », parmi « 1er mercredi du mois », « 2e mercredi du mois », « 3e mercredi du mois », « 4e mercredi du mois », « 5e mercredi du mois »
		Et la section ne remplace plus la liste de lecture

	Scénario: Un rythme s'enregistre sous la clé du plugin ; revenir à « Hebdomadaire » le retire
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je choisis la récurrence « Quinzomadaire »
		Alors la semaine est « Semaine impaire », parmi « Semaine paire », « Semaine impaire »
		Quand je choisis la semaine « Semaine paire »
		Alors la section signale un changement
		Quand la section s'enregistre
		Alors « Mercredi soir » a pour propriétés :
			"""
			{"alternation": {"frequency": "fortnightly", "week": 2}}
			"""
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Alors la récurrence est « Quinzomadaire »
		Et la semaine est « Semaine paire », parmi « Semaine paire », « Semaine impaire »
		Quand je choisis la récurrence « Hebdomadaire »
		Et la section s'enregistre
		Alors « Mercredi soir » a pour propriétés :
			"""
			{}
			"""

	Scénario: Les semaines à venir d'un événement qui s'espace lui-même, et leur menu
		Étant donné « Mercredi soir » au rythme « fortnightly », semaine 2
		Et la session du « 2026-12-23 » de « Mercredi soir » sautée
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-30 10:00 »
		Alors ses semaines à venir commencent par :
			| semaine                     | diffusion   | menu                   |
			| mercredi 02/12/2026 à 20:00 | Ne joue pas | Programmer une session |
			| mercredi 09/12/2026 à 20:00 | Joue        | Annuler cette session  |
			| mercredi 16/12/2026 à 20:00 | Ne joue pas | Programmer une session |
			| mercredi 23/12/2026 à 20:00 | Annulée     | Rétablir cette session |
		Quand je choisis « Annuler cette session » pour la semaine du « mercredi 09/12/2026 à 20:00 »
		Alors la section annonce « Session de « Mercredi soir » du mercredi 9 décembre annulée. »
		Et la semaine du « mercredi 09/12/2026 à 20:00 » est « Annulée »
		Quand je choisis « Rétablir cette session » pour la semaine du « mercredi 23/12/2026 à 20:00 »
		Alors la section annonce « Session de « Mercredi soir » du mercredi 23 décembre rétablie. »
		Quand je choisis « Programmer une session » pour la semaine du « mercredi 02/12/2026 à 20:00 »
		Alors la section annonce « Session de « Mercredi soir » programmée le mercredi 2 décembre. »
		Et l'événement « Mercredi soir (session programmée le mercredi 2 décembre) » joue une fois, de « 2026-12-02 20:00 » à « 2026-12-02 21:00 »
		Quand la grille est lue
		Alors le calendrier de décembre 2026 montre « Mercredi soir (session programmée le mercredi 2 décembre) » le 2, « Mercredi soir » le 23

	Scénario: L'onglet Événements dit la récurrence d'un rythme, et celle d'une émission de l'alternance ; un créneau en alternance vide n'est pas en anomalie
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Sonia », « Les ahuris », « Sonia »
		Et « Matinale » revient le mardi, au rythme « monthly », semaine 1
		Et les notes du plugin, dans l'onglet Événements
		Quand l'onglet Événements est lu
		Alors il montre :
			| Nom           | Récurrence                                         | Anomalie       |
			| Les ahuris    | « Mercredi soir » : 2e et 4e mercredi du mois      | événement vide |
			| Matinale      | mardi, 1er mardi du mois                           | événement vide |
			| Mercredi soir | mercredi                                           |                |
			| Sonia         | « Mercredi soir » : 1er, 3e et 5e mercredi du mois | événement vide |
			| Zôtre         |                                                    | événement vide |

	Scénario: La semaine type montre les émissions d'un créneau en alternance côte à côte, chacune avec sa règle, et un rythme espacé
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Sonia », « Les ahuris », « Sonia »
		Et « Matinale » revient le mardi, au rythme « monthly », semaine 1
		Et les notes du plugin, dans l'onglet Événements
		Quand la semaine type est lue, du lundi « 2026-11-30 » au dimanche « 2026-12-06 »
		Alors elle montre :
			| Jour       | Début | Nom        | Récurrence                     |
			| 2026-12-01 | 07:00 | Matinale   | 1er mardi du mois              |
			| 2026-12-02 | 20:00 | Sonia      | 1er, 3e et 5e mercredi du mois |
			| 2026-12-02 | 20:00 | Les ahuris | 2e et 4e mercredi du mois      |

	Scénario: La semaine type laisse la moitié du créneau à une émission qui ne passe qu'une fois toutes les 4 semaines
		https://github.com/dascritch/machincast/issues/856 : seule sur son créneau, une émission qui passe une fois toutes
		les 4 semaines, dans un créneau en alternance ou d'elle-même, ne prend que la moitié de sa largeur, pour montrer
		l'alternance ; Sonia, qui y passe deux fois, garde toute la largeur.

		Étant donné l'alternance d'une semaine sur 4 de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Sonia »
		Et « Matinale » revient le mardi, au rythme « four_weekly », semaine 2
		Et les notes du plugin, dans l'onglet Événements
		Quand la semaine type est lue, du lundi « 2026-11-30 » au dimanche « 2026-12-06 »
		Alors elle donne la part de la largeur du créneau :
			| Nom        | Part |
			| Matinale   | 0.5  |
			| Sonia      |      |
			| Les ahuris | 0.5  |
			| Zôtre      | 0.5  |

	Scénario: Un créneau en alternance ne propose pas les créneaux en alternance, et une émission créée prend le premier rang vide
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », —, « Les ahuris », —
		Quand j'ouvre la section des émissions en alternance d'un nouvel événement, le « 2026-11-23 10:00 »
		Alors elle propose les émissions « Les ahuris », « Matinale », « Sonia », « Zôtre », dont aucune n'est cochée
		Quand j'ouvre la section des émissions en alternance de « Mercredi soir », le « 2026-11-23 10:00 »
		Et je crée l'émission « Clara » sur ce créneau partagé
		Alors la rotation est « Sonia », « Les ahuris », « Clara (à créer) », « Les ahuris », « — l'événement lui-même »

	Scénario: Dans la fiche d'une émission de l'alternance, le nom du créneau est un lien vers sa fiche
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Les ahuris »
		Et je clique sur le lien « Mercredi soir » de l'encadré « Créneau partagé »
		Alors l'onglet ouvert est la fiche de l'événement « Mercredi soir »
		Et la fiche ne dit pas que sa liste est vide

	# ─── Le plugin ─────────────────────────────────────────

	Plan du scénario: Le plugin s'accroche à la grille de chaque binaire qui la lit, et à la fiche de l'interface
		Quand le plugin des émissions en alternance s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                  |
			| Machin_player    | « grid.substitutions »                                  |
			| Machin_webserver  | « grid.substitutions »                                  |
			| Machin_interface | « grid.substitutions », « interface.event_card », « interface.events_list », « interface.grid_check » |

	# ─── Premier jour de la semaine (https://github.com/dascritch/machincast/issues/762) ───

	Plan du scénario: Les jours d'un créneau se disent dans l'ordre de la semaine, du premier jour réglé
		Étant donné la semaine commence le <premier>
		Quand le créneau revient le mercredi et le dimanche, de 20:00 à 21:00
		Alors il se dit « <créneau> »

		Exemples:
			| premier  | créneau                                 |
			| lundi    | le mercredi et le dimanche de 20h à 21h |
			| dimanche | le dimanche et le mercredi de 20h à 21h |

	# ─── En anglais (https://github.com/dascritch/machincast/issues/1022) ───

	Scénario: En anglais, les rangs se lisent sans note de traduction, et les jours gardent leur majuscule
		Alors en anglais, une alternance dit :
			| rang des semaines, un seul                | 1st week of the month                    |
			| rang des semaines, plusieurs              | 2nd and 4th week of the month            |
			| rang d'un jour                            | 1st Wednesday of the month               |
			| rang de la quinzaine                      | 1st week of the fortnight                |
			| rang sur quatre semaines                  | 1st week of 4                            |
			| créneau du mercredi et du dimanche        | on Wednesday and on Sunday from 20h to 21h |
			| prochain passage                          | Wednesday 2026-12-02 at 20:00            |
