# language: fr
Fonctionnalité: La semaine type exportée montre l'alternance, et s'imprime en police réduite
	En tant que responsable de la grille,
	je veux que l'export de la semaine type garde la moitié du créneau à une émission qui ne passe qu'une fois toutes les 4 semaines,
	afin que l'alternance se voie, et que le PDF reste lisible avec la police réduite dans les créneaux.

	https://github.com/dascritch/machincast/issues/856, de l'epic https://github.com/dascritch/machincast/issues/819.
	Une émission qui passe une fois toutes les 4 semaines n'occupe, seule sur son créneau, que la moitié de la case de
	son jour : l'autre moitié reste libre pour celles qui y passent les autres semaines. Un bloc qui en côtoie déjà
	un autre garde sa place, et une émission qui passe plus souvent a la pleine largeur.

	Contexte:
		Étant donné la semaine type exportée, du lundi « 2026-11-30 »

	Plan du scénario: Seule sur son créneau, une émission occupe la moitié ou la totalité de la case de son jour selon son rythme
		Quand « Matinale » est exportée le mardi de 07:00 à 09:00, avec <rythme>
		Alors le bloc de « Matinale » commence à <début> de la grille et occupe <largeur>

		Exemples:
			| rythme                         | début   | largeur  |
			| une fois toutes les 4 semaines | 14.2857 | 7.1429   |
			| une fois toutes les 3 semaines | 14.2857 | 14.2857  |
			| une fois toutes les 2 semaines | 14.2857 | 14.2857  |
			| aucun cycle                    | 14.2857 | 14.2857  |

	Scénario: Un bloc qui en côtoie un autre garde sa place, même d'une fois toutes les 4 semaines
		Quand « Matinale » est exportée le mardi de 07:00 à 09:00, avec une fois toutes les 4 semaines
		Et « Sonia » est exportée le mardi de 08:00 à 10:00, avec aucun cycle
		Alors le bloc de « Matinale » commence à 14.2857 de la grille et occupe 7.1429
		Et le bloc de « Sonia » commence à 21.4286 de la grille et occupe 7.1429

	Scénario: La police des blocs est réduite à l'impression seulement
		Alors la police des blocs est de « 0.78rem » à l'écran et de « 0.62rem » à l'impression
