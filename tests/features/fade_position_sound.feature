# language: fr
Fonctionnalité: Position du fade propre à un sonore
	En tant que programmateur d'antenne,
	je veux choisir où tombent les fondus d'un sonore par rapport à ses silences détectés,
	afin qu'un morceau à l'attaque franche ne soit pas fondu comme une ambiance.

	https://github.com/dascritch/machincast/issues/823, https://github.com/dascritch/machincast/issues/234. La position du
	fade-in (au début détecté) et celle du fade-out (à la fin détectée) sont celles du sonore (properties →
	fade_in_position et fade_out_position, sans nouvelle colonne), sinon celles de la configuration
	(crossfades.fade_in_position et fade_out_position). Une valeur inconnue est ignorée. Une banque n'a pas de position :
	elle ne règle que ses fades en les forçant ou en les interdisant (crossfade_peak.feature).

	Contexte:
		Étant donné un sonore de 60 secondes, aux silences détectés de 3 secondes au début et 4 à la fin, joué sans eux, avec des crossfades de 2 secondes

	Plan du scénario: Le fade-in se place selon le sonore, sinon selon la configuration
		Étant donné <propre>
		Et la position de configuration « <configuration> » pour le fade-in
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture commence à <debut> secondes du fichier

		Exemples:
			| propre                        | configuration | debut |
			| aucune position propre        | ends          | 1     |
			| aucune position propre        | ongoing       | 2     |
			| aucune position propre        | starts        | 3     |
			| un fade-in propre « starts »  | ends          | 3     |
			| un fade-in propre « ongoing » | starts        | 2     |
			| un fade-in propre « inconnu » | starts        | 3     |

	Plan du scénario: Le fade-out se place selon le sonore, sinon selon la configuration
		Étant donné <propre>
		Et la position de configuration « <configuration> » pour le fade-out
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture dure <duree> secondes

		Exemples:
			| propre                      | configuration | duree |
			| aucune position propre      | starts        | 57    |
			| aucune position propre      | ongoing       | 56    |
			| aucune position propre      | ends          | 55    |
			| un fade-out propre « ends » | starts        | 55    |
			| un fade-out propre « inconnu » | ends       | 55    |
