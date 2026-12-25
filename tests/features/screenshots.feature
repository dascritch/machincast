# language: fr
Fonctionnalité: Captures d'écran du guide utilisateur
	En tant qu'utilisateur de l'interface graphique,
	je veux voir dans le guide les écrans dont il parle, dans la langue du guide,
	afin de m'y retrouver avant même d'ouvrir l'interface.

	https://github.com/dascritch/machincast/issues/128. « Machin dev-screenshots » ouvre l'interface hors de l'écran, sur
	une base de démonstration écrite dans la base de test, jamais dans celle de production, et enregistre chaque
	écran en PNG. https://github.com/dascritch/machincast/issues/766 : il le fait dans chaque langue du guide,
	doc/fr/captures en français et doc/en/captures en anglais, avec la démonstration dans cette langue. Le guide de
	chaque langue les cite toutes, et seulement elles.

	Plan du scénario: Chaque capture produite est dans doc/<langue>/captures et citée par le guide utilisateur dans cette langue, et réciproquement
		Alors chaque capture de Machin dev-screenshots est une image de doc/<langue>/captures
		Et chaque image de doc/<langue>/captures est une capture de Machin dev-screenshots
		Et chaque capture de Machin dev-screenshots est citée par le guide utilisateur de doc/<langue>
		Et chaque image citée par le guide utilisateur de doc/<langue> est dans doc/<langue>/captures

		Exemples:
			| langue |
			| fr     |
			| en     |

	Scénario: Machin dev-screenshots enregistre une image par capture et par langue, à la taille de la fenêtre
		Quand je produis les captures dans un répertoire temporaire
		Alors chaque sous-répertoire de langue contient une image PNG par capture, et rien d'autre
		Et la capture « accueil » fait 1280 × 800 pixels dans chaque langue
		Et aucune capture n'est d'une couleur unie
		Et la capture « accueil » en anglais n'est pas celle en français
		Et le sous-répertoire « plugins » contient chaque capture de plugin, en français et en anglais, aucune d'une couleur unie

	Scénario: Un écran qui ne finit pas de se remplir arrête les captures, plutôt que d'en donner une incomplète
		https://github.com/dascritch/machincast/issues/975 : les formes d'onde se calculent l'une après l'autre ; sur un poste
		lent, la capture de l'onglet Antenne partait avec une forme d'onde coupée, sans rien dire.
		Quand une capture attend un écran qui ne se remplit jamais
		Alors l'attente échoue en disant « écran pas rempli »

	Scénario: Dans une image annotée, le numéro d'un bloc titré suit son titre, sans le couvrir
		https://github.com/dascritch/machincast/issues/728 : son titre est au bord gauche de la fenêtre.
		Quand une image annote un bloc « Répertoires indexés », contre le bord gauche de sa fenêtre
		Alors le numéro est juste après le titre du bloc, à sa hauteur

	Scénario: Dans une image annotée, le numéro d'un champ est sur son coin, sans couvrir son intitulé
		https://github.com/dascritch/machincast/issues/728 : KDE cale les intitulés contre leur champ, et une case à
		cocher n'a pas de coin libre.
		Quand une image annote un champ et une case à cocher
		Alors le numéro du champ est centré sur son coin, en haut à gauche
		Et le numéro de la case à cocher est à sa gauche, sans la couvrir

	Scénario: La démonstration a sa version anglaise
		Alors chaque texte de la démonstration a sa traduction anglaise
		Et la démonstration en anglais n'a aucun nom de sonore, de banque ni d'événement de la démonstration en français, sauf « Garonne »

	Scénario: Chaque plugin qui change l'interface graphique a ses captures dans son répertoire, dans chaque langue
		https://github.com/dascritch/machincast/issues/940 : « Machin dev-screenshots » les refait après celles du guide ;
		l'onglet « Plugins » les montre à la hauteur de l'icône.
		Alors chaque plugin livré qui s'accroche à l'interface graphique a une capture
		Et les captures des plugins sont celles de Machin dev-screenshots, en français et en anglais
		Et chaque capture d'un plugin a deux fois la hauteur de l'icône, et la première tient à côté d'elle
