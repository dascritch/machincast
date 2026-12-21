# language: fr
Fonctionnalité: La semaine type exportée laisse à un bloc la part de son créneau que lui donne un plugin, et s'imprime en police réduite
	En tant que développeur d'un plugin,
	je veux dire quelle part de la largeur de son créneau prend le bloc d'une émission dans la semaine type exportée,
	afin que l'export montre ce que le plugin sait, sans que le cœur connaisse ses règles.

	https://github.com/dascritch/machincast/issues/856, de l'epic https://github.com/dascritch/machincast/issues/819.
	Le cœur ne décide de rien : un bloc seul sur son créneau prend la part de la largeur de la case de son jour que lui
	donne `Exported.share`, la moitié pour 0.5, toute sans part. Un bloc qui en côtoie déjà un autre garde sa place. Les
	règles qui donnent une part sont celles des plugins, comme les 4 semaines du plugin d'alternance
	(plugins/alternation/tests/features/alternation.feature).

	Contexte:
		Étant donné la semaine type exportée, du lundi « 2026-11-30 »

	Plan du scénario: Seul sur son créneau, un bloc occupe la part de la case de son jour que lui donne le plugin
		Quand « Matinale » est exportée le mardi de 07:00 à 09:00, avec la part <part>
		Alors le bloc de « Matinale » commence à 0.0000 de sa colonne et occupe <largeur>

		Exemples:
			| part   | largeur |
			| 0.5    | 50.0000 |
			| 0.25   | 25.0000 |
			| aucune | 100.0000 |

	Scénario: Un bloc qui en côtoie un autre garde sa place, même avec une part
		Quand « Matinale » est exportée le mardi de 07:00 à 09:00, avec la part 0.5
		Et « Sonia » est exportée le mardi de 08:00 à 10:00, avec la part aucune
		Alors le bloc de « Matinale » commence à 0.0000 de sa colonne et occupe 50.0000
		Et le bloc de « Sonia » commence à 50.0000 de sa colonne et occupe 50.0000

	Scénario: La police des blocs est réduite à l'impression seulement
		Alors la police des blocs est de « 0.78rem » à l'écran et de « 0.62rem » à l'impression
