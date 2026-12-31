# language: fr
Fonctionnalité: Les sonores à venir suivent ce que l'équipe vient de corriger sur leur fiche
	En tant que technicien radio,
	je veux qu'un sonore que je viens de corriger soit annoncé et joué corrigé,
	afin de ne pas attendre qu'il passe à l'antenne, ou que la liste soit refaite, pour voir mon changement.

	https://github.com/dascritch/machincast/issues/858. Les sonores à venir sont tirés d'avance, avec ce qu'il faut pour
	les jouer : artiste, titre, durée jouée, points de lecture, crossfades. Quand l'interface demande de relire la
	grille, après l'enregistrement d'une fiche, et que rien de ce qui règle l'antenne n'a changé, le prochain sonore et
	les sonores à venir gardent leur tirage mais relisent ces informations. Les sonores durent une minute, sur un moteur
	simulé qui suit l'horloge du binaire.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge du binaire au « 2026-10-14 20:00:00 »
		Et la socket d'état dans un répertoire temporaire
		Et le fil musical permanent « Continue », avec les sonores « f1 », « f2 », « f3 », « f4 »
		Et chaque sonore dure 60 secondes

	Scénario: Un artiste et un titre corrigés sont annoncés aussitôt, pour le prochain sonore comme pour les suivants
		Quand la diffusion démarre sur un moteur simulé
		Et la diffusion avance de 1 seconde
		Et l'artiste et le titre du sonore « f2 » deviennent « Pierre » et « Corrigé »
		Et l'artiste et le titre du sonore « f3 » deviennent « Paul » et « Aussi »
		Et l'interface demande à Machin player de relire la grille
		Et la diffusion avance de 1 seconde
		Alors le sonore « f2 » est annoncé avec l'artiste « Pierre » et le titre « Corrigé »
		Et le sonore « f3 » est annoncé avec l'artiste « Paul » et le titre « Aussi »
		Et les sonores à venir sont « Aussi », « f4 », « f1 », « Corrigé », « Aussi »

	Scénario: Un point de lecture corrigé change aussitôt la durée annoncée du sonore à venir
		Quand la diffusion démarre sur un moteur simulé
		Et la diffusion avance de 1 seconde
		Et le sonore « f3 » est joué sans ses 10 premières secondes
		Et l'interface demande à Machin player de relire la grille
		Et la diffusion avance de 1 seconde
		Alors le sonore « f3 » est annoncé pour 50 secondes

	Scénario: Des crossfades par défaut changés valent dès le sonore suivant, sans redémarrer la diffusion
		https://github.com/dascritch/machincast/issues/1006
		Étant donné que le sonore « f3 » règle lui-même un crossfade de fin de 1 seconde
		Quand la diffusion démarre sur un moteur simulé
		Et la diffusion avance de 1 seconde
		Et l'interface demande à Machin player des crossfades par défaut de 2 secondes au début et 4 secondes à la fin
		Et la diffusion avance de 1 seconde
		Alors le sonore « f2 » est annoncé avec un crossfade de 2 secondes au début et 4 secondes à la fin
		Et le sonore « f3 » est annoncé avec un crossfade de 2 secondes au début et 1 seconde à la fin
		Et le sonore en cours garde ses crossfades
		Quand la diffusion avance de 61 secondes
		Alors le sonore en cours a un crossfade de 2 secondes au début et 4 secondes à la fin

	Scénario: Le recul des fondus vaut de même dès le sonore suivant
		https://github.com/dascritch/machincast/issues/1287
		Étant donné que le sonore « f2 » se joue sans ses silences, et n'en a pas
		Quand la diffusion démarre sur un moteur simulé
		Et l'interface demande à Machin player des crossfades par défaut de 2 secondes au début et 4 secondes à la fin
		Et la diffusion avance de 1 seconde
		Alors le sonore « f2 » est annoncé avec un crossfade de 0 seconde au début et 0 seconde à la fin
		Quand l'interface lui demande que les fondus reculent « toujours », avec les mêmes durées
		Et la diffusion avance de 1 seconde
		Alors le sonore « f2 » est annoncé avec un crossfade de 2 secondes au début et 4 secondes à la fin
