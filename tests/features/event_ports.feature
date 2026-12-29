# language: fr
Fonctionnalité: Fiche d'un événement, sans base de données
	En tant que programmateur de l'antenne,
	je veux que la fiche refuse ce qui casserait la grille ou un secours, sans rien écrire à moitié,
	afin de corriger un événement sans risquer l'antenne.

	https://github.com/dascritch/machincast/issues/1159. La fiche lit et écrit la base par ses ports,
	machincast.interface.events_repository, event_sessions_repository, items_repository, elements_repository et la
	grille : ces scénarios lui en donnent les doublures. La fiche, dans la fenêtre de l'interface et sur la base de test,
	est dans event_card.feature et event_card_skipped_session.feature.

	Contexte:
		Étant donné il est en mémoire le mardi 29 décembre 2026 à 10:00
		Et en mémoire, le secours « Panne »
		Et en mémoire, l'émission « Journal », le lundi de 19:00 à 20:00, qui finit sur le secours « Panne »

	Scénario: Enregistrer la fiche sans rien y changer laisse l'événement tel qu'il était
		Quand la fiche en mémoire de l'événement « Journal » s'ouvre
		Et j'enregistre la fiche en mémoire de l'événement
		Alors l'événement « Journal » n'a pas changé en mémoire

	Scénario: Une copie laisse les dates et les jours de l'original, et garde sa fin de liste
		Quand la fiche en mémoire copie l'événement « Journal »
		Et je programme la fiche en mémoire du « 2026-12-30 10:00 » au « 2026-12-30 11:00 »
		Et j'enregistre la fiche en mémoire de l'événement
		Alors l'événement « Journal (copie) » a en mémoire le début « 2026-12-30 10:00 », la fin « 2026-12-30 11:00 », aucun jour, et le secours « Panne »
		Et l'événement « Journal » n'a pas changé en mémoire

	Scénario: Un événement qui revient peut finir le lendemain de son début
		Quand la fiche en mémoire de l'événement « Journal » s'ouvre
		Et je fais finir la fiche en mémoire à « 00:30 »
		Alors la fiche en mémoire dit « le lendemain »
		Quand j'enregistre la fiche en mémoire de l'événement
		Alors l'événement « Journal » a en mémoire le début « 2026-12-28 19:00 », la fin « 2026-12-29 00:30 », le jour « monday », et le secours « Panne »

	Scénario: Un chevauchement est refusé, et rien ne reste écrit
		Quand une fiche en mémoire s'ouvre pour l'événement « Flash », du « 2027-01-04 19:30 » au « 2027-01-04 19:45 »
		Et j'enregistre la fiche en mémoire de l'événement
		Alors la fiche en mémoire de l'événement dit en erreur « Chevauche l'événement « Journal », de même priorité, le 04/01/2027 à 19:30. »
		Et les événements en mémoire sont « Panne », « Journal »

	Scénario: Un secours qu'un événement désigne garde sa priorité
		Quand la fiche en mémoire de l'événement « Panne » s'ouvre
		Et je choisis la priorité « fil musical » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire de l'événement
		Alors la fiche en mémoire de l'événement dit en erreur « Des événements ont cet événement pour secours : « Journal ». Il reste de priorité « Secours ». »
		Et l'événement « Panne » n'a pas changé en mémoire

	Scénario: Un secours que des streams désignent garde sa priorité
		Étant donné en mémoire, le secours « Rechange », des streams « Direct » et « https://flux.exemple/direct »
		Quand la fiche en mémoire de l'événement « Rechange » s'ouvre
		Et je choisis la priorité « fil musical » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire de l'événement
		Alors la fiche en mémoire de l'événement dit en erreur « Des streams ont cet événement pour secours : « Direct », « https://flux.exemple/direct ». Il reste de priorité « Secours ». »

	Scénario: Le secours d'un stream tombé ne se choisit que pour un stream de la liste elle-même
		Étant donné en mémoire, le stream « Direct », et la banque « Directs » qui en a un
		Quand la fiche en mémoire de l'événement « Journal » s'ouvre
		Et j'ajoute en mémoire la banque « Directs » à la liste de l'événement
		Alors le secours d'un stream tombé ne se choisit pas dans la fiche en mémoire
		Quand j'ajoute en mémoire le stream « Direct » à la liste de l'événement
		Alors le secours d'un stream tombé se choisit dans la fiche en mémoire

	Scénario: Un secours qui appelle un stream par une banque est signalé
		Étant donné en mémoire, le stream « Direct », et la banque « Directs » qui en a un
		Quand la fiche en mémoire de l'événement « Panne » s'ouvre
		Et j'ajoute en mémoire la banque « Directs » à la liste de l'événement
		Alors la fiche en mémoire de l'événement avertit qu'une perte du réseau tairait le secours

	Scénario: Une session sautée s'annonce, et se rétablit sans toucher au reste de la fiche
		Étant donné en mémoire, la session du 2027-01-04 de « Journal » est sautée
		Quand la fiche en mémoire de l'événement « Journal » s'ouvre
		Alors la fiche en mémoire annonce la session du « lundi 4 janvier 2027 à 19:00 »
		Quand je nomme l'événement « Journal du soir » dans la fiche en mémoire
		Et je rétablis la session depuis la fiche en mémoire
		Alors aucune session n'est sautée en mémoire
		Et la fiche en mémoire n'annonce plus de session
		Et l'événement « Journal » n'a pas changé en mémoire

	Scénario: La base perdue, la fiche dit pourquoi elle n'enregistre pas, et garde la saisie
		Quand la fiche en mémoire de l'événement « Journal » s'ouvre
		Et je nomme l'événement « Journal du soir » dans la fiche en mémoire
		Et la base en mémoire des événements ne répond plus, « connexion perdue »
		Et j'enregistre la fiche en mémoire de l'événement
		Alors la fiche en mémoire de l'événement dit en erreur « Enregistrement impossible : connexion perdue »
		Et la fiche en mémoire a toujours le nom « Journal du soir »
