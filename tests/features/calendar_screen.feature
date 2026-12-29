# language: fr
Fonctionnalité: Écran du calendrier, sans base de données
	En tant que programmateur de l'antenne,
	je veux garder la semaine à l'écran quand la base ne répond plus,
	afin de ne pas prendre une panne pour une grille où rien n'est prévu.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit la grille et les passages par un port,
	machincast.interface.calendar_repository, et écrit les sessions par un autre,
	machincast.interface.event_sessions_repository : ces scénarios lui en donnent les doublures. L'onglet, dans la fenêtre de
	l'interface et sur la base de test, est dans calendar.feature.

	Contexte:
		Étant donné le calendrier du mardi « 2026-10-20 16:40 », et l'émission « Matinale » du lundi et du jeudi à 07:00, d'une heure

	Scénario: Une semaine que la base ne donne pas laisse celle d'avant à l'écran, et le journal le dit
		https://github.com/dascritch/machincast/issues/1230 : une grille vide semblerait n'avoir rien de prévu.

		Quand la base ne répond plus à l'écran du calendrier
		Et je passe à la semaine suivante à l'écran du calendrier
		Alors l'écran du calendrier est titré « Semaine du lundi 19 au dimanche 25 octobre 2026 »
		Et l'écran du calendrier montre « Matinale » le « 2026-10-19 » et le « 2026-10-22 »
		Et le journal dit « calendrier illisible : connexion perdue »

	Scénario: La navigation reprend à la première lecture qui aboutit
		Quand la base ne répond plus à l'écran du calendrier
		Et je passe à la semaine suivante à l'écran du calendrier
		Et la base répond de nouveau à l'écran du calendrier
		Et je passe à la semaine suivante à l'écran du calendrier
		Alors l'écran du calendrier est titré « Semaine du lundi 26 octobre au dimanche 1er novembre 2026 »
		Et l'écran du calendrier montre « Matinale » le « 2026-10-26 » et le « 2026-10-29 »

	Scénario: Sans la base, la semaine type laisse la semaine à l'écran
		Quand la base ne répond plus à l'écran du calendrier
		Et je choisis la semaine type à l'écran du calendrier
		Alors l'écran du calendrier est titré « Semaine du lundi 19 au dimanche 25 octobre 2026 »
		Et l'écran du calendrier est en vue « Semaine »
		Et l'écran du calendrier montre « Matinale » le « 2026-10-19 » et le « 2026-10-22 »

	Scénario: Une session sautée se rétablit
		Quand je saute la session du « 2026-10-22 » à l'écran du calendrier
		Alors la session du « 2026-10-22 » est sautée à l'écran du calendrier
		Et l'écran du calendrier annonce « Session de « Matinale » du jeudi 22 octobre à 07:00 sautée. »
		Quand je rétablis la session du « 2026-10-22 » à l'écran du calendrier
		Alors la session du « 2026-10-22 » n'est pas sautée à l'écran du calendrier

	Scénario: Une session se décale au moment choisi, de même durée
		Étant donné le moment « 2026-10-23 10:00 », que je choisirai à l'écran du calendrier
		Quand je décale la session du « 2026-10-22 » à l'écran du calendrier
		Alors la session du « 2026-10-22 » est sautée à l'écran du calendrier
		Et la copie « Matinale (session décalée du jeudi 22 octobre) » joue du « 2026-10-23 10:00 » au « 2026-10-23 11:00 »
