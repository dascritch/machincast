# language: fr
Fonctionnalité: Un crossfade ne recouvre pas un pic de dynamique
	En tant que programmateur d'antenne,
	je veux que le fade-in finisse avant le premier pic de dynamique d'un sonore, et que son fade-out commence après le dernier,
	afin qu'un morceau qui attaque ou finit fort ne soit pas écrasé par le sonore voisin.

	https://github.com/dascritch/machincast/issues/823. L'audit complet range la crête de chacune des dix secondes qui suivent
	le silence du début, et de celles qui précèdent le silence de la fin (properties → loudness : start_peaks, start_from,
	end_peaks, end_from) : on ne cherche pas de pic plus loin, aucun fade n'est aussi long en radio. Le premier pic est la
	première de ces secondes dont la crête dépasse le seuil, celui du sonore (properties → crossfade_peak_limit), sinon celui
	de la configuration (crossfades.peak_limit, −10 dB par défaut). Le fade-in finit avant lui et le fade-out commence après
	le dernier, sans changer de durée : la part du fondu qui sort ainsi du silence est jouée en entier quand le silence est
	détecté automatiquement, et ne l'est pas quand il est réglé à la main, le fondu commençant alors au volume qu'il aurait
	à cet instant. Un sonore dont la crête n'est pas mesurée n'a pas de pic. Une banque ne règle que son fade-in et son
	fade-out (properties → fade_in_rule et fade_out_rule) : « force » ignore les pics, « forbid » (« interdit ») supprime le
	crossfade, et sans règle (« défaut ») le sonore et la configuration décident. Les crossfades sont de 2 secondes, le
	fade-in commence au début détecté et le fade-out finit à la fin détectée.

	Contexte:
		Étant donné un sonore de 60 secondes, avec des crossfades de 2 secondes au début et 2 à la fin
		Et les fondus placés à l'intérieur des silences détectés

	Scénario: Un sonore qui commence en crête n'a pas de fade-in
		Étant donné son premier pic à 0 seconde
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de 0 seconde, qui part de 100 % du volume

	Scénario: Un sonore qui finit en crête n'a pas de fade-out
		Étant donné son dernier pic à 0 seconde de la fin
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-out de 0 seconde, qui finit à 100 % du volume

	Scénario: Un sonore sans pic mesuré garde ses fondus
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de 2 secondes, qui part de 0 % du volume
		Et la lecture a un fade-out de 2 secondes, qui finit à 0 % du volume

	Scénario: Une très longue montée : le fade-in garde sa place, le pic est trop loin pour être cherché
		La fin du silence du début est à 10 secondes, le premier pic à 20 secondes.

		Étant donné ses silences détectés de 10 secondes au début et 4 à la fin, joués sans eux
		Et son premier pic à 20 secondes
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture commence à 10 secondes du fichier
		Et la lecture a un fade-in de 2 secondes, qui part de 0 % du volume

	Scénario: Un silence détecté automatiquement : le fade-in finit au pic, et la lecture commence plus tôt pour le jouer en entier
		La fin du silence du début est à 10 secondes, le premier pic à 11 secondes : le fade-in a lieu de 9 à 11 secondes.

		Étant donné ses silences détectés de 10 secondes au début et 4 à la fin, joués sans eux
		Et son premier pic à 11 secondes
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture commence à 9 secondes du fichier
		Et la lecture a un fade-in de 2 secondes, qui part de 0 % du volume

	Scénario: Un silence réglé à la main : la lecture commence au silence, et le fade-in part du volume qu'il aurait
		La fin du silence du début est réglée à 10 secondes, le premier pic est à 11 secondes : le fade-in a lieu de 9 à 11
		secondes, mais la lecture commence à 10 secondes, à la moitié du fade-in.

		Étant donné ses silences détectés de 10 secondes au début et 4 à la fin, joués sans eux, le début étant réglé à la main
		Et son premier pic à 11 secondes
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture commence à 10 secondes du fichier
		Et la lecture a un fade-in de 1 seconde, qui part de 50 % du volume

	Scénario: Le dernier pic fait commencer le fade-out plus tard, et la lecture se prolonge pour le jouer en entier
		La fin du son est à 56 secondes, le dernier pic à 5 secondes de la fin du fichier : le fade-out a lieu de 55 à 57 secondes.

		Étant donné ses silences détectés de 10 secondes au début et 4 à la fin, joués sans eux
		Et son dernier pic à 5 secondes de la fin
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture finit à 57 secondes du fichier
		Et la lecture a un fade-out de 2 secondes, qui finit à 0 % du volume

	Scénario: Un silence de fin réglé à la main : la lecture s'arrête au silence, et le fade-out finit au volume qu'il aurait
		Étant donné ses silences détectés de 10 secondes au début et 4 à la fin, joués sans eux, la fin étant réglée à la main
		Et son dernier pic à 5 secondes de la fin
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture finit à 56 secondes du fichier
		Et la lecture a un fade-out de 1 seconde, qui finit à 50 % du volume

	Plan du scénario: Le seuil est celui du sonore, sinon celui de la configuration
		Les crêtes du pic sont à -8 dB, à 0 seconde du début.

		Étant donné <sonore>
		Et <configuration>
		Et son premier pic à 0 seconde, à -8 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de <fade> qui part de <volume> du volume

		Exemples:
			| sonore                    | configuration                       | fade       | volume |
			| aucun seuil propre        | le seuil par défaut                 | 0 seconde  | 100 %  |
			| aucun seuil propre        | un seuil de configuration de -6 dB  | 2 secondes | 0 %    |
			| aucun seuil propre        | un seuil de configuration de -12 dB | 0 seconde  | 100 %  |
			| un seuil propre de -6 dB  | le seuil par défaut                 | 2 secondes | 0 %    |
			| un seuil propre de -12 dB | un seuil de configuration de -6 dB  | 0 seconde  | 100 %  |

	Plan du scénario: Le seuil se compte après le gain que le plugin de normalisation applique au sonore
		Le gain appliqué est rangé par le plugin dans les propriétés du sonore (properties → applied_gain, en dB) ; la crête
		jouée est la crête mesurée plus ce gain, comparée au seuil. Le seuil est celui par défaut, de −10 dB.

		Étant donné <gain>
		Et son premier pic à 0 seconde, à <crete> dB
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de <fade> qui part de <volume> du volume

		Exemples:
			| gain                         | crete | fade       | volume |
			| aucun gain appliqué          | -14   | 2 secondes | 0 %    |
			| un gain appliqué de 6 dB     | -14   | 0 seconde  | 100 %  |
			| un gain appliqué de -6 dB    | -8    | 2 secondes | 0 %    |
			| un gain appliqué de 4 dB     | -14   | 2 secondes | 0 %    |
			| un gain appliqué de 4,5 dB   | -14   | 0 seconde  | 100 %  |

	Scénario: Une crête exactement au seuil n'est pas un pic
		Étant donné son premier pic à 0 seconde, à -10 dB
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de 2 secondes, qui part de 0 % du volume

	Plan du scénario: Une banque force ou interdit le fade-in et le fade-out de ses sonores, ou s'en remet au sonore et à la configuration
		Le sonore commence et finit en crête, au-delà du seuil par défaut.

		Étant donné son premier pic à 0 seconde
		Et son dernier pic à 0 seconde de la fin
		Et une banque dont le fade-in est « <entree> » et le fade-out « <sortie> »
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de <fade_entree> secondes
		Et la lecture a un fade-out de <fade_sortie> secondes

		Exemples:
			| entree   | sortie   | fade_entree | fade_sortie |
			| défaut   | défaut   | 0           | 0           |
			| force    | défaut   | 2           | 0           |
			| défaut   | force    | 0           | 2           |
			| interdit | force    | 0           | 2           |
			| force    | interdit | 2           | 0           |

	Plan du scénario: Une banque qui interdit un fade l'interdit même sans pic
		Étant donné une banque dont le fade-in est « <entree> » et le fade-out « <sortie> »
		Quand la diffusion lit ses paramètres de lecture
		Alors la lecture a un fade-in de <fade_entree> secondes
		Et la lecture a un fade-out de <fade_sortie> secondes

		Exemples:
			| entree   | sortie   | fade_entree | fade_sortie |
			| défaut   | défaut   | 2           | 2           |
			| interdit | défaut   | 0           | 2           |
			| défaut   | interdit | 2           | 0           |
			| interdit | interdit | 0           | 0           |
