# language: fr
Fonctionnalité: Vérifier la grille, depuis le menu « Maintenance »
	En tant que programmateur de l'antenne,
	je veux retrouver les restes que d'importants changements dans les événements laissent dans la grille à venir,
	afin de la remettre au propre sans fouiller chaque fiche.

	https://github.com/dascritch/machincast/issues/703, spec § 8.9. Les sessions ne sont pas stockées : la grille les
	recalcule à chaque lecture, il n'y a rien à purger ni à reconstruire. Restent les sessions annulées d'un jour qui
	n'est plus une session de leur événement, et ce que signalent les plugins : la fenêtre les retire, après
	confirmation, sans changer la grille. Les chevauchements à venir entre événements de même priorité se corrigent
	dans les fiches.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 15:30:00 »
		Et les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days   |
			| Continue |             | background_programming |                  |                  |        |
			| Matinale |             | show                   | 2026-10-19 07:00 | 2026-10-19 09:00 | monday |
			| Midi     |             | show                   | 2026-10-19 12:00 | 2026-10-19 13:00 | monday |

	Scénario: Une grille propre n'a ni reste ni chevauchement
		Étant donné la session du 2026-10-26 de l'événement « Matinale » est sautée
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Vérifier la grille… » dans le menu « Maintenance »
		Alors la fenêtre « Vérifier la grille » ne montre aucun reste périmé
		Et la fenêtre « Vérifier la grille » ne montre aucun chevauchement

	Scénario: Les sessions annulées d'un jour sans session se retirent, après confirmation ; les autres restent
		Étant donné la session du 2026-10-26 de l'événement « Matinale » est sautée
		Et la session du 2026-10-27 de l'événement « Matinale » est sautée
		Et la session du 2026-10-12 de l'événement « Midi » est sautée
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Vérifier la grille… » dans le menu « Maintenance »
		Alors la fenêtre « Vérifier la grille » montre les restes périmés :
			| reste                                                                             |
			| Session annulée du 27/10/2026 de « Matinale », qui n'a plus de session ce jour-là |
		Quand je retire les restes périmés de la fenêtre « Vérifier la grille »
		Alors la fenêtre « Vérifier la grille » ne montre aucun reste périmé
		Et les sessions sautées en base sont « Matinale » le 2026-10-26, « Midi » le 2026-10-12

	Scénario: Un chevauchement à venir est signalé ; un double-clic ouvre la fiche, où le corriger
		Étant donné un autre événement « Réveil » en base, le lundi de 08:00 à 10:00, depuis le 2026-10-26
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Vérifier la grille… » dans le menu « Maintenance »
		Alors la fenêtre « Vérifier la grille » montre les chevauchements :
			| chevauchement                                                                       |
			| « Matinale » chevauche « Réveil », de même priorité, le 26/10/2026 à 08:00 |
		Quand je double-clique sur le premier chevauchement de la fenêtre « Vérifier la grille »
		Alors l'onglet ouvert est « Événement : Matinale »
