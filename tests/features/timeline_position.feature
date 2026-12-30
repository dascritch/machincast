# language: fr
Fonctionnalité: La frise d'un sonore suit la position de ses fondus
	En tant que programmateur d'antenne,
	je veux que la frise de l'écran d'accueil place les fondus comme la diffusion le fait,
	afin de voir ce qui sera joué.

	https://github.com/dascritch/machincast/issues/823, https://github.com/dascritch/machincast/issues/230. Les positions
	du fade-in et du fade-out sont celles du sonore (properties → fade_in_position et fade_out_position), sinon celles
	des paramètres du service.

	Plan du scénario: La frise suit la position propre du sonore, sinon celle des paramètres du service
		Étant donné un sonore de 60 secondes, aux silences détectés de 3 secondes au début et 4 à la fin, joué sans eux, avec des crossfades de 2 secondes
		Et <propre>
		Quand la frise du sonore se lit en base, avec les positions de service « <service> » et « <service_sortie> »
		Alors la frise montre le fade-in de <a> à <b> s et le fade-out de <c> à <d> s

		Exemples:
			| propre                                                  | service | service_sortie | a | b | c | d |
			| aucune position propre                                  | ends    | starts         | 1     | 3          | 56           | 58  |
			| un fade-in propre « starts »                            | ends    | starts         | 3     | 5          | 56           | 58  |
			| un fade-out propre « ends »                             | ends    | starts         | 1     | 3          | 54           | 56  |

	Scénario: La frise place le fade-in avant le premier pic, comme la diffusion
		https://github.com/dascritch/machincast/issues/823 : la fin du silence du début est à 3 secondes, le premier pic à 4 secondes.

		Étant donné un sonore de 60 secondes, aux silences détectés de 3 secondes au début et 4 à la fin, joué sans eux, avec des crossfades de 2 secondes
		Et son premier pic à 4 secondes
		Quand la frise du sonore se lit en base, avec les positions de service « starts » et « ends »
		Alors la frise montre le fade-in de 2 à 4 s et le fade-out de 54 à 56 s

	Scénario: La frise place le fade-out après le dernier pic, comme la diffusion
		La fin du son est à 56 secondes, le dernier pic à 5 secondes de la fin du fichier : le fade-out a lieu de 55 à 57 secondes.

		Étant donné un sonore de 60 secondes, aux silences détectés de 3 secondes au début et 4 à la fin, joué sans eux, avec des crossfades de 2 secondes
		Et son dernier pic à 5 secondes de la fin
		Quand la frise du sonore se lit en base, avec les positions de service « starts » et « ends »
		Alors la frise montre le fade-in de 3 à 5 s et le fade-out de 55 à 57 s

	Scénario: La frise garde le fade qu'une banque force, malgré le pic, et supprime celui qu'elle interdit
		Étant donné un sonore de 60 secondes, aux silences détectés de 3 secondes au début et 4 à la fin, joué sans eux, avec des crossfades de 2 secondes
		Et son premier pic à 4 secondes
		Et son dernier pic à 5 secondes de la fin
		Et une banque dont le fade-in est « force » et le fade-out « interdit »
		Quand la frise du sonore se lit en base, avec les positions de service « starts » et « ends »
		Alors la frise montre le fade-in de 3 à 5 s et aucun fade-out
