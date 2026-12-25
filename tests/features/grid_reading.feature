# language: fr
Fonctionnalité: La grille gardée en mémoire par Machin player
	En tant que responsable technique,
	je veux que Machin player ne relise la grille que si elle a changé,
	afin que la diffusion charge moins le poste, sans jamais jouer une grille périmée.

	https://github.com/dascritch/machincast/issues/1014 : un pas de la diffusion, vingt fois par seconde, demande la grille
	au moins une fois, et jusqu'à quinze au début d'un sonore. PostgresRepository.grid demande d'abord sa version
	(queries.GRID_VERSION), et ne la relit que si elle a changé. Tout ce que la grille lit compte dans la version : chaque
	événement, par sa date de modification, et chaque session sautée. Sur le moteur simulé, un pas dure une seconde : « la
	diffusion avance de 1 seconde » est le premier pas qui suit le changement. Le 14 octobre 2026 est un mercredi.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge du binaire au « 2026-10-14 20:00:00 »
		Et le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et l'émission « Flash » de 21:00:00 à 21:30:00, avec les sonores « m1 », « m2 »
		Et l'émission « Direct » de 20:00:03 à 20:30:00, avec les sonores « d1 », « d2 »
		Et l'émission « Direct » revient chaque mercredi et chaque jeudi
		Et la session du 2026-10-14 de l'événement « Direct » est sautée
		Et chaque sonore dure 60 secondes
		Quand la diffusion démarre sur un moteur simulé
		Et la diffusion avance de 5 secondes
		Et je compte les relectures de la grille en base

	Scénario: Une grille inchangée ne se relit pas, ni pendant un sonore, ni au début du suivant
		Quand la diffusion avance de 120 secondes
		Alors la grille a été relue 0 fois en base
		Et l'airplay montre les passages « f1 », « f2 », « f1 »

	Plan du scénario: Un changement de la grille vaut dès le pas suivant, sans demande de l'interface
		Quand <changement>
		Et la diffusion avance de 1 seconde
		Alors l'airplay montre les passages « f1 », « <sonore> »
		Et la grille a été relue 1 fois en base

		Exemples:
			| changement                                                                    | sonore |
			| l'événement « Flash » commence en base à 20:00:03                             | m1     |
			| la session du 2026-10-14 de l'événement « Direct » est rétablie en base       | d1     |
			| la session sautée de l'événement « Direct » passe du 2026-10-14 au 2026-10-15 | d1     |

	Scénario: Un imprévu créé pendant un sonore coupe l'antenne dès le pas suivant, et la rend à sa fin sans rien relire
		Quand l'imprévu « Alerte » est créé en base de 20:00:04 à 20:01:00, avec le sonore « a1 »
		Et la diffusion avance de 1 seconde
		Alors l'airplay montre les passages « f1 », « a1 »
		Quand la diffusion avance de 61 secondes
		Alors l'airplay montre les passages « f1 », « a1 », « f2 »
		Et la grille a été relue 1 fois en base

	Scénario: Un événement supprimé pendant qu'il joue rend l'antenne à la fin de son sonore
		Quand l'événement « Flash » commence en base à 20:00:03
		Et la diffusion avance de 5 secondes
		Et l'événement « Flash » est supprimé en base
		Et la diffusion avance de 60 secondes
		Alors l'airplay montre les passages « f1 », « m1 », « f2 »
		Et la grille a été relue 2 fois en base

	Scénario: Un changement annulé avant d'être validé ne fait rien relire
		Quand un changement de l'événement « Flash » est annulé avant d'être validé
		Et la diffusion avance de 10 secondes
		Alors la grille a été relue 0 fois en base
