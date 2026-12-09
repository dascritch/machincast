# language: fr
Fonctionnalité: Les formes d'onde arc-en-ciel : chaque colonne de la forme d'onde prend la couleur de ses fréquences
	En tant que technicien radio,
	je veux voir dans la forme d'onde d'un sonore, d'un coup d'œil, où sont ses graves, ses médiums et ses aigus,
	afin de repérer un morceau sourd, un passage criard ou un changement de timbre sans l'écouter.

	https://github.com/dascritch/machincast/issues/807. Le plugin répond au point « interface.wave_tint » de Machin
	interface : il demande le niveau de trois bandes de fréquences, de 0 à 250 Hz, de 250 Hz à 4 kHz et de 4 à 20 kHz,
	et donne à chaque colonne de la forme d'onde la teinte et la saturation qui en viennent, les graves en rouge, les
	médiums en vert et les aigus en bleu. La luminosité reste celle des deux courbes, crêtes et niveau moyen : la
	couleur prend leurs opacités. Une colonne sans dominante, ou silencieuse, garde le gris de la forme d'onde.

	Contexte:
		Étant donné le plugin des formes d'onde arc-en-ciel, chargé dans Machin interface

	Scénario: Le plugin ne s'accroche qu'à Machin interface, au point des teintes de la forme d'onde
		Alors le plugin s'abonne au point « interface.wave_tint » dans Machin interface
		Et il ne s'abonne à aucun point dans Machin player

	Scénario: Il demande les graves jusqu'à 250 Hz, les médiums jusqu'à 4 kHz et les aigus jusqu'à 20 kHz
		Alors les bandes demandées sont de 0 à 250 Hz, de 250 Hz à 4 kHz et de 4 à 20 kHz

	Plan du scénario: La couleur d'une colonne a la teinte de ses niveaux, et la part de couleur pleine de leur saturation
		La teinte vient du rapport des niveaux, graves, médiums et aigus étant le rouge, le vert et le bleu ; la
		saturation est ce que le plus faible des trois laisse au plus fort : à zéro, la colonne est grise, à cent pour
		cent, d'une couleur pleine.

		Quand les niveaux d'une colonne sont <graves>, <mediums> et <aigus>
		Alors la colonne est de teinte <teinte> degrés, pour <part> % de couleur pleine et le reste de la couleur du texte

		Exemples:
			| graves | mediums | aigus | teinte | part |
			| 1      | 0       | 0     | 0      | 100  |
			| 0,2    | 0       | 0     | 0      | 100  |
			| 0      | 1       | 0     | 120    | 100  |
			| 0      | 0       | 1     | 240    | 100  |
			| 1      | 1       | 0     | 60     | 100  |
			| 0      | 1       | 1     | 180    | 100  |
			| 1      | 0       | 1     | 300    | 100  |
			| 1      | 0,5     | 0,5   | 0      | 50   |

	Plan du scénario: Une colonne silencieuse, ou sans dominante, garde la couleur du dessin sans plugin
		Quand les niveaux d'une colonne sont <graves>, <mediums> et <aigus>
		Alors la colonne est de la couleur du texte

		Exemples:
			| graves | mediums | aigus |
			| 0      | 0       | 0     |
			| 1      | 1       | 1     |
			| 0,3    | 0,3     | 0,3   |

	Scénario: Dans la frise, les graves sont rouges, les médiums verts et les aigus bleus, avec les opacités des deux courbes
		Étant donné la forme d'onde de sons purs de 1 seconde chacun, de 100 Hz, de 1000 Hz puis de 8000 Hz, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors dessinée sur une frise de 300 points, la forme d'onde est rouge de 0 à 1 seconde, verte de 1 à 2 secondes, puis bleue de 2 à 3 secondes
		Et la frise de cette forme d'onde teintée dessine le niveau moyen par-dessus les crêtes, plus foncé

	Scénario: Un son qui mêle graves et médiums est jaune
		Étant donné la forme d'onde d'un fichier de deux sons purs mêlés, de 100 Hz et de 1000 Hz, de 1 seconde, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors dessinée sur une frise de 300 points, la forme d'onde est jaune
