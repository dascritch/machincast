# language: fr
Fonctionnalité: Les émissions en alternance : un événement méta joue, selon la semaine du mois, l'une de ses émissions
	En tant que responsable d'antenne,
	je veux identifier les émissions qui se partagent le même créneau horaire en fonction de la semaine,
	afin de donner la bonne indication sur le calendrier, sur l'affichage public et jouer le bon sonore programmé.

	https://github.com/dascritch/machincast/issues/609, ticket enfant de
	https://github.com/dascritch/machincast/issues/606. « Mercredi soir », le mercredi de 20 h à 21 h, est l'événement
	méta : il fait jouer « Sonia », « Les ahuris » ou « Zôtre », selon la semaine du mois, ou une semaine sur deux, par
	quinzaine, comptée depuis sa première occurrence, le 2 décembre. Son alternance est rangée dans sa colonne
	properties, sous la clé « alternation ». Les règles de la rotation, de la section et de « Vérifier la grille… » sont
	dans alternation_rules.feature, et celles de la base dans tests/contrat. Décembre 2026 a cinq mercredis : le 2, le 9, le 16, le 23 et le 30.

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

	# ─── La fiche de l'événement méta ──────────────────────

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

	# ─── La récurrence, seulement avec un jour de la semaine ─────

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

	Scénario: Une alternance et l'émission qu'elle crée s'enregistrent avec la fiche de l'événement
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-11-23 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Mercredi soir »
		Et je choisis la récurrence « Créneau en alternance » dans la fiche
		Et je crée l'émission « Clara » sur ce créneau partagé
		Et j'enregistre la fiche
		Alors l'alternance de « Mercredi soir » a « Clara » parmi ses émissions, et au 1er rang de sa rotation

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

	# ─── Le rythme d'un événement qui revient (https://github.com/dascritch/machincast/issues/661) ───
	#
	# Selon le numéro ISO de la semaine : en décembre 2026, le 2 est en semaine 49, le 9 en 50, le 16 en 51, le 23
	# en 52, le 30 en 53 ; en janvier 2027, le 6 en semaine 1, le 13 en 2, le 20 en 3, le 27 en 4.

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

	# ─── « Vérifier la grille… » (https://github.com/dascritch/machincast/issues/703) ───

	Scénario: La fenêtre « Vérifier la grille » montre les choix qui ne jouent plus, et les retire
		Étant donné l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Zôtre », « Les ahuris », « Sonia »
		Et le passage du « 2026-12-10 » de « Mercredi soir » choisi : « Zôtre »
		Et le passage du « 2026-12-23 » de « Mercredi soir » choisi : « Sonia »
		Et le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-01 10:00:00 »
		Et la section des émissions en alternance, dans la fiche d'un événement
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Vérifier la grille… » dans le menu « Maintenance »
		Alors la fenêtre « Vérifier la grille » montre « Choix du 10/12/2026 dans l'alternance de « Mercredi soir », qui n'a plus de session ce jour-là »
		Quand je retire les restes périmés de la fenêtre « Vérifier la grille »
		Alors la fenêtre « Vérifier la grille » ne montre plus rien
		Et « Mercredi soir » a pour propriétés :
			"""
			{"alternation": {"mode": "monthly", "candidates": [2, 3, 4], "rotation": {"1": 2, "2": 3, "3": 4, "4": 3, "5": 2}, "choices": {"2026-12-23": 2}}}
			"""

	# ─── Le plugin ─────────────────────────────────────────

	Plan du scénario: Le plugin s'accroche à la grille de chaque binaire qui la lit, et à la fiche de l'interface
		Quand le plugin des émissions en alternance s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                  |
			| Machin_player    | « grid.substitutions »                                  |
			| Machin_cast      | « grid.substitutions »                                  |
			| Machin_webserver  | « grid.substitutions »                                  |
			| Machin_interface | « grid.substitutions », « interface.event_card », « interface.events_list », « interface.grid_check » |
