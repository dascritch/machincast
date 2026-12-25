# language: fr
Fonctionnalité: Un plugin choisit l'événement qui joue une occurrence de la grille
	En tant que développeur d'un plugin,
	je veux qu'une occurrence de la grille puisse être jouée par un autre événement que le sien, choisi par le plugin,
	afin que l'antenne, le calendrier, l'intranet et l'affichage public jouent et montrent l'émission effectivement
	diffusée.

	https://github.com/dascritch/machincast/issues/608, ticket enfant de
	https://github.com/dascritch/machincast/issues/606. Chaque lecture de la grille (machincast.shared.grid_repository.GridRepository)
	demande aux plugins abonnés au point « grid.substitutions » leur Substitution : les événements qu'un événement fait
	jouer, hors grille, et celui qui joue chacune de ses occurrences. Ici, « Mercredi soir » fait jouer « Sonia » le
	premier mercredi du mois, « Les ahuris » les autres ; « Sonia » et « Les ahuris » ont aussi leurs propres dates.

	Contexte:
		Étant donné les événements de la grille :
			| nom           | priorité | début            | fin              | jours     |
			| Mercredi soir | show     | 2026-12-02 20:00 | 2026-12-02 21:00 | wednesday |
			| Sonia         | show     | 2026-11-30 10:00 | 2026-11-30 11:00 | monday    |
			| Les ahuris    | show     | 2026-12-01 10:00 | 2026-12-01 11:00 |           |
		Et le plugin « alternance » qui fait jouer « Mercredi soir » par « Sonia » le premier mercredi du mois, par « Les ahuris » sinon

	Scénario: L'occurrence est jouée par l'événement choisi, sur le créneau et avec la priorité de l'événement qui le fait jouer
		Quand la grille est lue
		Alors à « 2026-12-02 20:30 », l'événement actif est « Sonia », de « 2026-12-02 20:00 » à « 2026-12-02 21:00 », de priorité « show »
		Et à « 2026-12-09 20:30 », l'événement actif est « Les ahuris », de « 2026-12-09 20:00 » à « 2026-12-09 21:00 », de priorité « show »

	Scénario: Un événement qu'un autre fait jouer est hors grille : ses propres dates ne jouent pas
		Quand la grille est lue
		Alors à « 2026-12-07 10:30 », aucun événement n'est actif
		Et à « 2026-12-01 10:30 », aucun événement n'est actif
		Et la grille lue n'a que « Mercredi soir »

	Scénario: Le calendrier montre, chaque semaine, l'événement qui joue
		Quand la grille est lue
		Alors le calendrier du « 2026-11-30 » au « 2026-12-14 » montre « Sonia » le « 2026-12-02 20:00 », « Les ahuris » le « 2026-12-09 20:00 »

	Scénario: Sans choix du plugin, l'événement joue lui-même
		Étant donné le plugin « alternance » qui ne choisit rien
		Quand la grille est lue
		Alors à « 2026-12-02 20:30 », l'événement actif est « Mercredi soir », de « 2026-12-02 20:00 » à « 2026-12-02 21:00 », de priorité « show »
		Et à « 2026-12-07 10:30 », l'événement actif est « Sonia », de « 2026-12-07 10:00 » à « 2026-12-07 11:00 », de priorité « show »

	Scénario: Un plugin espace un événement qui revient : il ne joue que les jours que le plugin lui laisse
		https://github.com/dascritch/machincast/issues/661 : Substitution.occurs, ici une semaine sur deux, celles dont
		le numéro est pair. Les autres semaines, son créneau revient à ce qui est en dessous.

		Étant donné le plugin « quinzaine » qui ne fait jouer « Mercredi soir » que les semaines paires
		Quand la grille est lue
		Alors à « 2026-12-02 20:30 », aucun événement n'est actif
		Et à « 2026-12-09 20:30 », l'événement actif est « Les ahuris », de « 2026-12-09 20:00 » à « 2026-12-09 21:00 », de priorité « show »
		Et les sessions de « Mercredi soir » du « 2026-11-30 » au « 2026-12-28 » commencent les « 2026-12-09 20:00 », « 2026-12-23 20:00 »

	# ─── La grille à partir d'un instant (https://github.com/dascritch/machincast/issues/1009) ───

	Scénario: Lue à partir d'un instant, la grille laisse les événements finis depuis deux jours, qui n'y comptent plus
		Une grille garde des années d'événements passés, que la prochaine diffusion n'a pas à lire. Un événement sans fin dure
		un jour au plus, et s'arrête au début du suivant : même fini, celui-ci compte encore.

		Étant donné les événements de la grille :
			| nom               | priorité               | début            | fin              | jours |
			| Fini              | show                   | 2026-11-30 08:00 | 2026-11-30 12:00 |       |
			| Vieux, sans fin   | show                   | 2026-11-30 11:00 |                  |       |
			| Fini récemment    | special                | 2026-11-30 11:00 | 2026-11-30 12:01 |       |
			| Récent, sans fin  | breaking               | 2026-11-30 13:00 |                  |       |
			| À venir           | special                | 2026-12-02 14:00 | 2026-12-02 15:00 |       |
			| Fil musical       | background_programming |                  |                  |       |
		Et le plugin « alternance » qui ne choisit rien
		Quand la grille est lue à partir du « 2026-12-02 12:00 »
		Alors la grille lue n'a que « Mercredi soir », « Sonia », « Les ahuris », « Fini récemment », « Récent, sans fin », « À venir », « Fil musical »

	Scénario: Lue à partir d'un instant, la grille garde les événements passés qu'un plugin peut faire jouer par un autre
		Un plugin désigne par son identifiant, dans les propriétés d'un événement, celui qu'il fait jouer à sa place.

		Étant donné les événements de la grille :
			| nom         | priorité | début            | fin              | jours   |
			| Fini        | show     | 2026-12-01 08:00 | 2026-12-01 09:00 |         |
			| Invité      | show     | 2026-12-01 09:00 | 2026-12-01 10:00 |         |
			| Rediffusion | show     | 2026-12-01 22:00 | 2026-12-01 23:00 |         |
		Et « Mercredi soir » a les propriétés « {"plugin": {"candidates": [{Les ahuris}, {Invité}]}} »
		Et « Rediffusion » a les propriétés « {"plugin": {"source": "2026"}} »
		Et le plugin « alternance » qui ne choisit rien
		Quand la grille est lue à partir du « 2026-12-31 12:00 »
		Alors la grille lue n'a que « Mercredi soir », « Sonia », « Les ahuris », « Invité », « Rediffusion »

	# ─── Une session rejouée (https://github.com/dascritch/machincast/issues/691) ───

	Scénario: Une occurrence rejoue la session d'un autre événement, sur son créneau, avec sa priorité
		Étant donné les événements de la grille :
			| nom         | priorité | début            | fin              | jours   |
			| Rediffusion | special  | 2026-12-01 22:00 | 2026-12-01 23:00 | tuesday |
		Et le plugin « rediffusion » qui fait rejouer à « Rediffusion » la session de « Sonia » de la veille
		Quand la grille est lue
		Alors à « 2026-12-08 22:30 », l'événement actif est « Sonia », de « 2026-12-08 22:00 » à « 2026-12-08 23:00 », de priorité « special »
		Et à « 2026-12-08 22:30 », l'occurrence rejoue la session de « Sonia » du « 2026-12-07 »
		Et à « 2026-12-02 20:30 », l'occurrence ne rejoue aucune session

	Scénario: Rejouer la session d'un créneau en alternance rejoue l'émission que la rotation y a fait jouer
		Étant donné les événements de la grille :
			| nom         | priorité | début            | fin              | jours    |
			| Rediffusion | show     | 2026-12-03 22:00 | 2026-12-03 23:00 | thursday |
		Et le plugin « rediffusion » qui fait rejouer à « Rediffusion » la session de « Mercredi soir » de la veille
		Quand la grille est lue
		Alors à « 2026-12-03 22:30 », l'événement actif est « Sonia », de « 2026-12-03 22:00 » à « 2026-12-03 23:00 », de priorité « show »
		Et à « 2026-12-03 22:30 », l'occurrence rejoue la session de « Sonia » du « 2026-12-02 »
		Et à « 2026-12-03 22:30 », la session rejouée va du « 2026-12-02 20:00 » au « 2026-12-02 21:00 », le créneau de « Mercredi soir »
		Et à « 2026-12-10 22:30 », l'événement actif est « Les ahuris », de « 2026-12-10 22:00 » à « 2026-12-10 23:00 », de priorité « show »
		Et le calendrier du « 2026-12-07 » au « 2026-12-11 » montre « Les ahuris » le « 2026-12-09 20:00 », « Les ahuris » le « 2026-12-10 22:00 »

	Scénario: Une occurrence qui revient ne joue que si la session qu'elle rejoue a eu lieu, ni sautée, ni espacée
		Étant donné les événements de la grille :
			| nom         | priorité | début            | fin              | jours    |
			| Rediffusion | show     | 2026-12-03 22:00 | 2026-12-03 23:00 | thursday |
		Et le plugin « quinzaine » qui ne fait jouer « Mercredi soir » que les semaines paires
		Et le plugin « rediffusion » qui fait rejouer à « Rediffusion » la session de « Mercredi soir » de la veille
		Et la session du « 2026-12-23 » de « Mercredi soir » est sautée
		Quand la grille est lue
		Alors à « 2026-12-03 22:30 », aucun événement n'est actif
		Et à « 2026-12-10 22:30 », l'événement actif est « Les ahuris », de « 2026-12-10 22:00 » à « 2026-12-10 23:00 », de priorité « show »
		Et les sessions de « Rediffusion » du « 2026-11-30 » au « 2027-01-04 » commencent les « 2026-12-10 22:00 »
		Et à « 2026-12-24 22:30 », aucun événement n'est actif

	Scénario: La rediffusion d'une rediffusion rejoue la session d'origine
		Étant donné les événements de la grille :
			| nom          | priorité | début            | fin              | jours     |
			| Rediffusion  | show     | 2026-12-01 22:00 | 2026-12-01 23:00 | tuesday   |
			| Rediffusion2 | show     | 2026-12-03 08:00 | 2026-12-03 09:00 | thursday  |
		Et le plugin « rediffusion » qui fait rejouer à « Rediffusion » la session de « Sonia » de la veille
		Et le plugin « rediffusion » qui fait rejouer à « Rediffusion2 » la session de « Rediffusion » de 2 jours avant
		Quand la grille est lue
		Alors à « 2026-12-10 08:30 », l'événement actif est « Sonia », de « 2026-12-10 08:00 » à « 2026-12-10 09:00 », de priorité « show »
		Et à « 2026-12-10 08:30 », l'occurrence rejoue la session de « Sonia » du « 2026-12-07 »

	Scénario: Une session rejouée d'un événement qui n'est plus en base : l'occurrence qui revient ne joue pas, celle qui ne revient pas se joue elle-même
		Étant donné les événements de la grille :
			| nom         | priorité | début            | fin              | jours   |
			| Rediffusion | show     | 2026-12-01 22:00 | 2026-12-01 23:00 | tuesday |
			| Ponctuelle  | show     | 2026-12-09 08:00 | 2026-12-09 09:00 |         |
		Et le plugin « rediffusion » qui fait rejouer à « Rediffusion » la session d'un événement inconnu
		Et le plugin « rediffusion » qui fait rejouer à « Ponctuelle » la session d'un événement inconnu
		Quand la grille est lue
		Alors à « 2026-12-08 22:30 », aucun événement n'est actif
		Et à « 2026-12-09 08:30 », l'événement actif est « Ponctuelle », de « 2026-12-09 08:00 » à « 2026-12-09 09:00 », de priorité « show »
		Et à « 2026-12-09 08:30 », l'occurrence ne rejoue aucune session

	Scénario: Un plugin qui ne répond pas une Substitution est ignoré, et consigné
		Étant donné le plugin « bavard » qui répond « bonjour » au point « grid.substitutions »
		Quand la grille est lue
		Alors le journal dit « plugin « bavard » : une substitution de la grille est attendue »
		Et à « 2026-12-02 20:30 », l'événement actif est « Sonia », de « 2026-12-02 20:00 » à « 2026-12-02 21:00 », de priorité « show »

	Scénario: Le point « grid.substitutions » est un point du cœur, décrit
		Alors le point « grid.substitutions » est un point du cœur
