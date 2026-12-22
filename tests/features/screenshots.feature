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

	Scénario: Un écran qui ne finit pas de se remplir arrête les captures, plutôt que d'en donner une incomplète
		https://github.com/dascritch/machincast/issues/975 : les formes d'onde se calculent l'une après l'autre ; sur un poste
		lent, la capture de l'onglet Antenne partait avec une forme d'onde coupée, sans rien dire.
		Quand une capture attend un écran qui ne se remplit jamais
		Alors l'attente échoue en disant « écran pas rempli »

	Scénario: La démonstration a sa version anglaise
		Alors chaque texte de la démonstration a sa traduction anglaise
		Et la démonstration en anglais n'a aucun nom de sonore, de banque ni d'événement de la démonstration en français, sauf « Garonne »
