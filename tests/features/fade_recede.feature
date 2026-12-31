# language: fr
Fonctionnalité: Un fondu recule dans le son quand le silence est trop court
	En tant que responsable de la programmation,
	je veux choisir si un fondu recule dans le son quand le silence où il se joue est trop court,
	afin de ne pas perdre le crossfade des sonores joués sans leurs silences.

	https://github.com/dascritch/machincast/issues/1287. Le sonore dure 60 secondes, et se joue sans ses silences ; son
	fade-out de 3 secondes commence à la fin détectée, son fade-in de 2 secondes se termine au début détecté.

	Plan du scénario: Le fade-out recule de ce qui lui manque, et garde sa durée
		Étant donné un sonore dont le silence de fin dure <silence> s
		Et ce sonore a, réglé à la main à la fin : <main>
		Quand la diffusion et l'interface placent ses fondus, qui reculent « <recul> »
		Alors son fade-out va de <début> à <fin> s, à l'antenne comme à l'écran

		Exemples:
			| recul                  | silence | main                       | début | fin |
			| jamais                 | 0,3     | rien                       | 59,7  | 60  |
			| sauf édition manuelle  | 0,3     | rien                       | 57    | 60  |
			| toujours               | 0,3     | rien                       | 57    | 60  |
			| toujours               | 0       | rien                       | 57    | 60  |
			| toujours               | 2       | rien                       | 57    | 60  |
			| toujours               | 6       | rien                       | 54    | 57  |
			| sauf édition manuelle  | 0,3     | la position « commence »   | 59,7  | 60  |
			| toujours               | 0,3     | la position « commence »   | 57    | 60  |
			| sauf édition manuelle  | 0,3     | le point du fondu à 1 s    | 59    | 60  |
			| toujours               | 0,3     | le point du fondu à 1 s    | 57    | 60  |
			| toujours               | 2       | la lecture                 | 55    | 58  |

	Scénario: Coupé à la main, un sonore n'a pas de fade-out sans recul
		Étant donné un sonore dont le silence de fin dure 2 s
		Et ce sonore a, réglé à la main à la fin : la lecture
		Quand la diffusion et l'interface placent ses fondus, qui reculent « sauf édition manuelle »
		Alors il n'a pas de fade-out, à l'antenne comme à l'écran

	Plan du scénario: Le fade-in recule de même
		Étant donné un sonore dont le silence de début dure <silence> s
		Et ce sonore a, réglé à la main au début : <main>
		Quand la diffusion et l'interface placent ses fondus, qui reculent « <recul> »
		Alors son fade-in va de <début> à <fin> s, à l'antenne comme à l'écran

		Exemples:
			| recul                  | silence | main                        | début | fin |
			| jamais                 | 0,3     | rien                        | 0     | 0,3 |
			| sauf édition manuelle  | 0,3     | rien                        | 0     | 2   |
			| toujours               | 0,3     | rien                        | 0     | 2   |
			| toujours               | 6       | rien                        | 4     | 6   |
			| sauf édition manuelle  | 0,3     | la position « se termine »  | 0     | 0,3 |
			| toujours               | 0,3     | la position « se termine »  | 0     | 2   |
			| toujours               | 1       | la lecture                  | 1     | 3   |

	Scénario: Ce qui est réglé à la main d'un côté laisse reculer le fondu de l'autre
		Étant donné un sonore dont le silence de fin dure 0,3 s
		Et ce sonore a, réglé à la main au début : la position « se termine »
		Quand la diffusion et l'interface placent ses fondus, qui reculent « sauf édition manuelle »
		Alors son fade-out va de 57 à 60 s, à l'antenne comme à l'écran

	Scénario: Même reculé, un fondu ne recouvre pas un pic au-dessus du seuil de crête
		Étant donné un sonore dont le silence de fin dure 0,3 s
		Et un pic à 1,3 s de sa fin
		Quand la diffusion et l'interface placent ses fondus, qui reculent « toujours »
		Alors son fade-out va de 58,7 à 60 s, à l'antenne comme à l'écran
