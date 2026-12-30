# language: fr
Fonctionnalité: Point de fade propre à un sonore
	En tant que programmateur d'antenne,
	je veux déplacer le point autour duquel tombe le fade-in ou le fade-out d'un sonore,
	afin de caler un fondu sur un autre instant que son silence détecté.

	https://github.com/dascritch/machincast/issues/823. Le point du fade-in se compte depuis le début du fichier, celui
	du fade-out depuis sa fin (properties → fade_in_point et fade_out_point, en secondes, sans nouvelle colonne). Sans
	point propre, le fondu se place autour du silence détecté ; avec, autour de ce point, selon la position du fondu
	(fade_position_sound.feature), même pour un sonore joué en entier.

	Contexte:
		Étant donné un sonore de 60 secondes, aux silences détectés de 3 secondes au début et 4 à la fin, joué sans eux, avec des crossfades de 2 secondes

	Plan du scénario: Le fade-in se place autour de son point propre, sinon du début détecté
		Étant donné <propre>
		Et un fade-in propre « <position> »
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture commence à <debut> secondes du fichier

		Exemples:
			| propre                     | position | debut |
			| aucun point propre         | ends     | 1     |
			| un point de fade-in à 10 s | ends     | 8     |
			| un point de fade-in à 10 s | starts   | 10    |
			| un point de fade-in à 10 s | ongoing  | 9     |
			| un point de fade-in à 0 s  | starts   | 0     |

	Plan du scénario: Le fade-out se place autour de son point propre, compté depuis la fin du fichier
		Étant donné <propre>
		Et un fade-out propre « <position> »
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture dure <duree> secondes

		Exemples:
			| propre                     | position | duree |
			| aucun point propre         | starts   | 57    |
			| un point de fade-out à 6 s | starts   | 55    |
			| un point de fade-out à 6 s | ends     | 53    |
			| un point de fade-out à 6 s | ongoing  | 54    |

	Scénario: Un point propre vaut aussi pour un sonore joué en entier
		Étant donné un sonore de 60 secondes, sans silence détecté, joué en entier, avec des crossfades de 2 secondes
		Et un point de fade-in à 10 s
		Et un fade-in propre « ends »
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture commence à 8 secondes du fichier
