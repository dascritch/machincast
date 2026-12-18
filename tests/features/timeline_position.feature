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
