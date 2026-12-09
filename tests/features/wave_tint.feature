# language: fr
Fonctionnalité: La forme d'onde d'un fichier, teintée par un plugin selon les fréquences qu'il contient
	En tant que technicien radio,
	je veux qu'un plugin puisse colorer chaque colonne de la forme d'onde d'après les fréquences du son,
	afin de distinguer d'un coup d'œil un son grave d'un son aigu.

	https://github.com/dascritch/machincast/issues/807. Le point « interface.wave_tint » est demandé à la
	construction de chaque forme d'onde : le plugin répond les bandes de fréquences dont il veut le niveau, en hertz, et
	la couleur qu'il donne à une colonne d'après ses niveaux. La forme d'onde mesure alors, en plus de ses crêtes et de
	son niveau moyen, le niveau de chaque bande de chaque mesure, par FFT (élément « spectrum » de GStreamer, 62,5 Hz par
	bande) ; la frise dessine chaque colonne de la couleur du plugin, avec les opacités de ses deux courbes. Sans plugin,
	rien ne change : la forme d'onde ne mesure aucune bande, et se dessine en gris.

	Plan du scénario: La forme d'onde mesure le niveau de chaque bande par FFT
		Étant donné un plugin qui teinte la forme d'onde d'après les bandes de 0 à 250 Hz, de 250 Hz à 4 kHz et de 4 à 20 kHz
		Et la forme d'onde d'un son pur de <hauteur> Hz, de 1 seconde, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la forme d'onde a le niveau de chaque bande de chaque mesure
		Et la bande la plus forte de la forme d'onde est la bande <bande>

		Exemples:
			| hauteur | bande |
			| 100     | 1     |
			| 1000    | 2     |
			| 8000    | 3     |

	Scénario: Sans plugin, la forme d'onde ne mesure aucune bande
		Étant donné la forme d'onde d'un son pur de 1000 Hz, de 1 seconde, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la forme d'onde n'a mesuré aucune bande
		Et dessinée sur une frise de 300 points, la forme d'onde reste grise

	Scénario: La frise colore chaque colonne de la couleur que le plugin donne à ses niveaux
		Étant donné un plugin qui teinte la forme d'onde d'après les bandes de 0 à 250 Hz, de 250 Hz à 4 kHz et de 4 à 20 kHz
		Et la forme d'onde de sons purs de 1 seconde chacun, de 100 Hz, de 1000 Hz puis de 8000 Hz, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors dessinée sur une frise de 300 points, la forme d'onde est rouge de 0 à 1 seconde, verte de 1 à 2 secondes, puis bleue de 2 à 3 secondes
		Et la frise de cette forme d'onde teintée dessine le niveau moyen par-dessus les crêtes, plus foncé

	Scénario: Une réponse qui n'est pas une teinte est laissée, la forme d'onde reste grise
		Étant donné un plugin qui répond « arc-en-ciel » au point des teintes de la forme d'onde
		Et la forme d'onde d'un son pur de 1000 Hz, de 1 seconde, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la forme d'onde n'a mesuré aucune bande
