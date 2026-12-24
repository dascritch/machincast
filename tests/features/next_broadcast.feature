# language: fr
Fonctionnalité: Prochaine diffusion des événements, et sa reprogrammation
	En tant qu'animateur,
	je veux voir dans l'onglet Événements la prochaine diffusion de chaque événement et pouvoir la reprogrammer,
	afin de préparer et ajuster la grille.

	https://github.com/dascritch/machincast/issues/670. La colonne « Prochaine diffusion » suit le planning du
	calendrier : une session sautée ne compte pas, ni une session qu'un événement plus prioritaire recouvre ; un
	événement que le plugin alternation fait jouer par un autre passe aux occurrences que celui-ci lui donne
	(plugins/alternation). Reprogrammer décale cette seule session, comme « Décaler cette session… » du calendrier
	(https://github.com/dascritch/machincast/issues/631) : elle est sautée, et une copie ponctuelle joue au moment
	choisi. Le mercredi 21 octobre 2026, à 9 h.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days                      |
			| Continue |             | background_programming |                  |                  |                           |
			| Matinale |             | show                   | 2026-10-19 07:00 | 2026-10-19 09:00 | monday, wednesday, friday |
			| Journal  |             | show                   | 2026-10-21 12:00 | 2026-10-21 12:30 |                           |
			| Midi     |             | show                   | 2026-10-22 13:00 | 2026-10-22 14:00 | thursday                  |
			| Écrasé   |             | show                   | 2026-10-22 18:00 | 2026-10-22 18:30 | thursday                  |
			| Élections |            | special                | 2026-10-22 17:00 | 2026-10-22 20:00 |                           |
			| Ancien   |             | show                   | 2026-10-01 10:00 | 2026-10-01 11:00 |                           |
			| Panne    |             | fallback               |                  |                  |                           |
		Et la session du 2026-10-22 de l'événement « Midi » est sautée

	Scénario: La colonne « Prochaine diffusion » tient compte des sessions sautées et des événements plus prioritaires
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors la prochaine diffusion des événements est :
			| Nom       | Prochaine diffusion |
			| Élections | 2026-10-22 17:00    |
			| Ancien    |                     |
			| Écrasé    | 2026-10-29 18:00    |
			| Journal   | 2026-10-21 12:00    |
			| Matinale  | 2026-10-23 07:00    |
			| Midi      | 2026-10-29 13:00    |
			| Continue  | à l'antenne         |
			| Panne     |                     |

	Scénario: La prochaine diffusion se cherche sur huit semaines, pas au-delà
		Étant donné les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days |
			| Dernier  |             | show     | 2026-12-16 08:00 | 2026-12-16 08:30 |      |
			| Lointain |             | show     | 2026-12-16 10:00 | 2026-12-16 11:00 |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors la prochaine diffusion des événements est :
			| Nom      | Prochaine diffusion |
			| Dernier  | 2026-12-16 08:00    |
			| Lointain |                     |

	Scénario: Un événement sans fin s'arrête au début de celui qui l'a suivi, même terminé, comme sur le calendrier
		https://github.com/dascritch/machincast/issues/1009 : la prochaine diffusion ne lit des événements passés que ceux des
		deux derniers jours.

		Étant donné les événements :
			| name   | public_name | priority | starts_at        | ends_at          | days |
			| Direct |             | show     | 2026-10-21 08:00 |                  |      |
			| Flash  |             | special  | 2026-10-21 08:30 | 2026-10-21 08:40 |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors la prochaine diffusion des événements est :
			| Nom      | Prochaine diffusion |
			| Direct   |                     |
			| Flash    |                     |
			| Continue | à l'antenne         |

	Scénario: Reprogrammer la prochaine diffusion la décale, choisie à côté d'un calendrier réduit à sa semaine
		Étant donné le choix du moment donnera « 2026-10-21 15:00 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je choisis « Reprogrammer la prochaine diffusion… » au clic droit sur la prochaine diffusion de « Journal »
		Alors le choix du moment a proposé « 2026-10-21 12:00 », à côté du calendrier de la semaine du 19 octobre
		Et la barre d'état a annoncé « Session de « Journal » du mercredi 21 octobre décalée au mercredi 21 octobre à 15:00. »
		Et la prochaine diffusion des événements est :
			| Nom                                       | Prochaine diffusion |
			| Journal                                   |                     |
			| Journal (session décalée du mercredi 21 octobre) | 2026-10-21 15:00    |

	Scénario: Reprogrammer n'est proposé que sur la prochaine diffusion, et seulement d'une session à venir
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors le clic droit sur la prochaine diffusion propose :
			| événement | état     | infobulle                                                     |
			| Journal   | active   |                                                               |
			| Continue  | inactive | Un fil musical permanent n'a pas de session à décaler          |
			| Ancien    | inactive | Aucune diffusion dans les huit semaines                       |
		Et le clic droit sur le nom de « Journal » ne propose pas de reprogrammer
