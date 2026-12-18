# language: fr
Fonctionnalité: Pas de crossfade là où le sonore est en crête
	En tant que programmateur d'antenne,
	je veux qu'un sonore n'ait pas de crossfade quand sa crête dépasse un seuil dans la zone où il fond,
	afin qu'un morceau qui commence ou finit fort ne soit pas écrasé par le sonore voisin.

	https://github.com/dascritch/machincast/issues/823. L'audit complet mesure la crête de chacune des dix premières et
	dix dernières secondes d'un sonore (properties → loudness → start_peaks et end_peaks). Si la crête d'une des secondes que couvre
	son crossfade de début, ou de fin, dépasse le seuil, ce crossfade vaut 0 : pas de fading de ce côté. Le seuil est celui du sonore (properties →
	crossfade_peak_limit), sinon celui de la configuration (crossfades.peak_limit, −10 dB par défaut). Une banque règle seulement son fade-in et son
	fade-out (properties → fade_in_rule et fade_out_rule) : « force » garde le crossfade quelle que soit la crête, « interdit »
	(valeur « forbid ») le supprime, et sans règle (« défaut ») le sonore et la configuration décident.
	Un sonore dont la crête n'est pas mesurée garde ses crossfades. Les crêtes sont celles du fichier, sans le gain d'un
	plugin de normalisation.

	Contexte:
		Étant donné un sonore de 60 secondes, avec des crossfades de 2 secondes au début et 2 à la fin

	Scénario: Un sonore qui commence en crête n'a pas de crossfade de début
		Étant donné ses crêtes de début de -3, -30, -30 dB et de fin de -30, -30, -30 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de 0 seconde et son crossfade de fin de 2 secondes

	Scénario: Un sonore qui finit en crête n'a pas de crossfade de fin
		Étant donné ses crêtes de début de -30, -30, -30 dB et de fin de -30, -2, -30 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de 2 secondes et son crossfade de fin de 0 seconde

	Scénario: Une crête au-delà de la zone du crossfade ne compte pas
		Étant donné ses crêtes de début de -30, -30, -3 dB et de fin de -30, -30, -3 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de 2 secondes et son crossfade de fin de 2 secondes

	Scénario: Un crossfade qui ne couvre qu'une partie d'une seconde couvre cette seconde entière
		Étant donné un sonore de 60 secondes, avec des crossfades de 1,5 seconde au début et 1,5 à la fin
		Et ses crêtes de début de -30, -3, -30 dB et de fin de -30, -3, -30 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de 0 seconde et son crossfade de fin de 0 seconde

	Scénario: Une crête exactement au seuil permet le crossfade
		Étant donné ses crêtes de début de -10, -10 dB et de fin de -10, -10 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de 2 secondes et son crossfade de fin de 2 secondes

	Scénario: Un sonore dont la crête n'est pas mesurée garde ses crossfades
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de 2 secondes et son crossfade de fin de 2 secondes

	Plan du scénario: Le seuil est celui du sonore, sinon celui de la configuration
		Étant donné <sonore>
		Et <configuration>
		Et ses crêtes de début de -8, -8 dB et de fin de -8, -8 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de <debut> et son crossfade de fin de <debut>

		Exemples:
			| sonore                    | configuration                       | debut      |
			| aucun seuil propre        | le seuil par défaut                 | 0 seconde  |
			| aucun seuil propre        | un seuil de configuration de -6 dB  | 2 secondes |
			| aucun seuil propre        | un seuil de configuration de -12 dB | 0 seconde  |
			| un seuil propre de -6 dB  | le seuil par défaut                 | 2 secondes |
			| un seuil propre de -12 dB | un seuil de configuration de -6 dB  | 0 seconde  |

	Plan du scénario: Une banque force ou interdit le fade-in et le fade-out de ses sonores, ou s'en remet au sonore et à la configuration
		Les crêtes de ce sonore dépassent le seuil par défaut, au début comme à la fin.

		Étant donné ses crêtes de début de -3, -3 dB et de fin de -3, -3 dB
		Et une banque dont le fade-in est « <entree> » et le fade-out « <sortie> »
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de <debut> et son crossfade de fin de <fin>

		Exemples:
			| entree  | sortie  | debut      | fin        |
			| défaut  | défaut  | 0 seconde  | 0 seconde  |
			| force   | défaut  | 2 secondes | 0 seconde  |
			| défaut  | force   | 0 seconde  | 2 secondes |
			| force   | force   | 2 secondes | 2 secondes |

	Plan du scénario: Une banque qui interdit un fade l'interdit même quand la crête le permet
		Les crêtes de ce sonore sont sous le seuil par défaut.

		Étant donné ses crêtes de début de -30, -30 dB et de fin de -30, -30 dB
		Et une banque dont le fade-in est « <entree> » et le fade-out « <sortie> »
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de <debut> et son crossfade de fin de <fin>

		Exemples:
			| entree  | sortie  | debut      | fin        |
			| défaut  | défaut  | 2 secondes | 2 secondes |
			| interdit | défaut  | 0 seconde  | 2 secondes |
			| défaut  | interdit | 2 secondes | 0 seconde  |
			| interdit | interdit | 0 seconde  | 0 seconde  |
