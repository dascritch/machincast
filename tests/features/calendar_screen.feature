# language: fr
Fonctionnalité: Écran du calendrier, sans base de données
	En tant que programmateur de l'antenne,
	je veux voir que le calendrier est illisible quand la base ne répond plus,
	afin de ne pas prendre une panne pour une grille où rien n'est prévu.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit la grille et les passages par un port,
	machincast.interface.calendar_repository, et écrit les sessions par un autre,
	machincast.interface.event_sessions_repository : ces scénarios lui en donnent les doublures. L'onglet, dans la fenêtre de
	l'interface et sur la base de test, est dans calendar.feature.

	Contexte:
		Étant donné le calendrier du mardi « 2026-10-20 16:40 », et l'émission « Matinale » du lundi et du jeudi à 07:00, d'une heure

	Scénario: Une base perdue met une erreur bloquante à la place de la grille
		Alors l'écran du calendrier montre « Matinale » le « 2026-10-19 » et le « 2026-10-22 »
		Quand la base ne répond plus à l'écran du calendrier
		Et je passe à la semaine suivante à l'écran du calendrier
		Alors l'écran du calendrier dit « Calendrier illisible : connexion perdue », dans le cadre rouge d'une erreur, sans grille
		Et le journal dit « Calendrier illisible : connexion perdue »

	Scénario: La grille revient à la première relecture qui aboutit
		Quand la base ne répond plus à l'écran du calendrier
		Et je passe à la semaine suivante à l'écran du calendrier
		Et la base répond de nouveau à l'écran du calendrier
		Et l'écran du calendrier se relit
		Alors l'écran du calendrier montre « Matinale » le « 2026-10-26 » et le « 2026-10-29 »
		Et l'écran du calendrier n'a plus d'erreur

	Scénario: La semaine type sans la base est illisible aussi
		Quand la base ne répond plus à l'écran du calendrier
		Et je choisis la semaine type à l'écran du calendrier
		Alors l'écran du calendrier dit « Calendrier illisible : connexion perdue », dans le cadre rouge d'une erreur, sans grille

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
