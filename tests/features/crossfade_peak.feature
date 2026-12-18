# language: fr
Fonctionnalité: Pas de crossfade là où le sonore est en crête
	En tant que programmateur d'antenne,
	je veux qu'un sonore n'ait pas de crossfade quand sa crête dépasse un seuil dans la zone où il fond,
	afin qu'un morceau qui commence ou finit fort ne soit pas écrasé par le sonore voisin.

	https://github.com/dascritch/machincast/issues/823. L'audit complet mesure la crête de chacune des dix premières et
	dix dernières secondes d'un sonore (properties → loudness → start_peaks et end_peaks). Si la crête d'une des secondes que couvre
	son crossfade de début, ou de fin, dépasse le seuil, ce crossfade vaut 0 : pas de fading de ce côté. Le seuil est celui du sonore (properties →
	crossfade_peak_limit), sinon celui de sa banque, sinon celui de la configuration (crossfades.peak_limit, −10 dB par défaut).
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

	Plan du scénario: Le seuil est celui du sonore, sinon celui de sa banque, sinon celui de la configuration
		Étant donné <banque>
		Et <sonore>
		Et <configuration>
		Et ses crêtes de début de -8, -8 dB et de fin de -8, -8 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors son crossfade de début est de <debut> et son crossfade de fin de <debut>

		Exemples:
			| banque                       | sonore                         | configuration                  | debut      |
			| aucune banque                | aucun seuil propre             | le seuil par défaut            | 0 seconde  |
			| aucune banque                | aucun seuil propre             | un seuil de configuration de -6 dB  | 2 secondes |
			| aucune banque                | aucun seuil propre             | un seuil de configuration de -12 dB | 0 seconde |
			| une banque au seuil de -6 dB | aucun seuil propre             | un seuil de configuration de -12 dB | 2 secondes |
			| une banque au seuil de -12 dB | aucun seuil propre            | le seuil par défaut            | 0 seconde  |
			| une banque au seuil de -12 dB | un seuil propre de -6 dB      | le seuil par défaut            | 2 secondes |
			| une banque au seuil de -6 dB | un seuil propre de -12 dB      | le seuil par défaut            | 0 seconde  |
