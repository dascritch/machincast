# language: fr
Fonctionnalité: La couleur d'une banque, qu'un plugin donne aux tableaux et à la frise de l'antenne
	En tant que technicien radio,
	je veux reconnaître une banque à sa couleur dans tous les tableaux,
	afin de m'y retrouver quand je prends le direct.

	https://github.com/dascritch/machincast/issues/1312. Le point du cœur « interface.bank_colour » est demandé avec « bank »,
	le nom interne de la banque, et « timeline ». Le plugin des scénarios répond « #2040c0 » pour « Jingles ».

	Plan du scénario: La cellule d'une banque prend sa couleur dans chaque tableau, avec un texte lisible
		Étant donné un plugin qui colore la banque « Jingles » en « #2040c0 »
		Quand <tableau> montre les banques « Jingles » et « Disques »
		Alors la cellule « Jingles » est peinte en « #2040c0 », son texte en « #ffffff »
		Et la cellule « Disques » garde les couleurs du tableau
		Et aucune autre cellule du tableau n'est colorée

		Exemples:
			| tableau                                  |
			| l'onglet Antenne                         |
			| l'onglet Airplay                         |
			| l'onglet Simulation                      |
			| l'onglet des incidents                   |
			| la liste des banques                     |
			| la recherche                             |
			| la colonne « Banques » des sonores       |

	Scénario: Sans plugin, aucune cellule n'est colorée
		Quand la liste des banques montre les banques « Jingles » et « Disques »
		Alors la cellule « Jingles » garde les couleurs du tableau

	Scénario: Un sonore de plusieurs banques n'en prend aucune couleur
		Étant donné un plugin qui colore la banque « Jingles » en « #2040c0 »
		Quand la colonne « Banques » des sonores montre les banques « Disques, Jingles » et « Disques »
		Alors la cellule « Disques, Jingles » garde les couleurs du tableau

	Scénario: Un événement du même nom ne prend pas la couleur de la banque
		Étant donné un plugin qui colore la banque « Jingles » en « #2040c0 »
		Quand la recherche trouve l'événement « Jingles »
		Alors la cellule « Jingles » garde les couleurs du tableau

	# ─── La frise de l'onglet Antenne ───

	Scénario: La frise de l'antenne prend la couleur de la banque du sonore en cours
		Étant donné un plugin qui colore la banque « Jingles » en « #2040c0 », frise comprise
		Quand l'antenne joue un sonore de la banque « Jingles »
		Alors la frise du sonore en cours est au ton « #2040c0 »
		Quand l'antenne joue un sonore de la banque « Disques »
		Alors la frise du sonore en cours est au ton « »
		Quand l'antenne joue un sonore sans banque
		Alors la frise du sonore en cours est au ton « »

	Scénario: Un plugin qui ne colore que les cellules laisse la frise
		Étant donné un plugin qui colore la banque « Jingles » en « #2040c0 »
		Quand l'antenne joue un sonore de la banque « Jingles »
		Alors la frise du sonore en cours est au ton « »

	Scénario: La forme d'onde se dessine dans ce ton
		Étant donné la forme d'onde d'un son pur de 500 Hz, de 1 seconde, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors au ton « #ff0000 », la forme d'onde est rouge

	Scénario: Un plugin qui teinte la forme d'onde garde la main
		Étant donné un plugin qui teinte la forme d'onde en vert
		Et la forme d'onde d'un son pur de 500 Hz, de 1 seconde, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors au ton « #ff0000 », la forme d'onde est vert
