# language: fr
Fonctionnalité: Le style du bureau KDE (https://github.com/dascritch/machincast/issues/728)
	En tant qu'utilisateur de KDE,
	je veux que MachinCast se dessine et réagisse au survol comme mes autres applications,
	afin de m'y retrouver sans effort.

	KDE dessine ses applications par deux greffons de Qt, son style (Breeze, ou celui choisi) et son thème, que le Qt de
	PySide6 ne cherche pas dans le système. MachinCast les lui montre (machincast.interface.desktop_style), sous KDE, et
	seulement à la même version de Qt, au correctif près : ces greffons se lient à l'ABI interne de Qt, et ceux d'une
	autre version empêchent l'interface de s'ouvrir. Sinon, elle garde le style de Qt, Fusion.

	Plan du scénario: Les greffons du système ne servent que sous KDE, à la même version de Qt
		Étant donné un système au Qt « <système> »
		Quand l'interface, au Qt « 6.10.2 », cherche les greffons du bureau « <bureau> »
		Alors elle <résultat>

		Exemples:
			| système | bureau     | résultat                                                                                      |
			| 6.10.2  | KDE        | prend les greffons du système                                                                 |
			| 6.10.2  | ubuntu:KDE | prend les greffons du système                                                                 |
			| 6.10.2  | GNOME      | garde les siens                                                                               |
			| 6.10.2  |            | garde les siens                                                                               |
			| 6.10.3  | KDE        | garde les siens, et le journal dit « Style de KDE non chargé : le système n'a pas Qt 6.10.2 » |
			| 6.9.2   | KDE        | garde les siens, et le journal dit « Style de KDE non chargé : le système n'a pas Qt 6.10.2 » |
			| absent  | KDE        | garde les siens, et le journal dit « Style de KDE non chargé : le système n'a pas Qt 6.10.2 » |

	Scénario: L'interface connaît les greffons du système avant de créer son application, après les siens
		Étant donné un système au Qt de l'interface
		Quand l'application de l'interface se crée sous KDE, dans un autre processus
		Alors les greffons du système y viennent après ceux de PySide6

	Plan du scénario: Le survol d'un tableau qui se choisit par lignes teinte la ligne entière
		Étant donné un tableau de 3 lignes et 4 colonnes, qui se choisit par <choix>
		Quand la souris survole la cellule 2 de la ligne 1
		Alors les cellules survolées sont <cellules>
		Quand la souris quitte le tableau
		Alors aucune cellule n'est survolée

		Exemples:
			| choix    | cellules                       |
			| lignes   | toutes celles de la ligne 1    |
			| cellules | la cellule 2 de la ligne 1     |

	Scénario: Les tableaux au trait de couleur des événements teintent aussi la ligne entière
		Étant donné un tableau de 3 lignes et 4 colonnes, au trait de couleur des événements
		Quand la souris survole la cellule 2 de la ligne 1
		Alors les cellules survolées sont toutes celles de la ligne 1

	Plan du scénario: Un bloc titré n'a pas de cadre : son titre, à gauche, puis un trait jusqu'au bord
		Comme les sections des applications de KDE. Breeze centrerait les titres des blocs, et grossirait ceux des blocs
		sans cadre.

		Étant donné un bloc « Métadonnées », <état>
		Alors son titre se dessine à gauche, en gras, à la taille des autres textes
		Et un trait va de son titre à son bord droit
		Et il n'a pas de cadre

		Exemples:
			| état           |
			| non dépliable  |
			| déplié         |
			| replié         |

	Plan du scénario: Un bloc dépliable a la flèche du style devant son titre
		Celle des arbres et des listes de KDE, plus visible qu'un caractère de texte.

		Étant donné un bloc « Métadonnées », <état>
		Alors la flèche du style, <sens>, est devant son titre

		Exemples:
			| état   | sens           |
			| déplié | vers le bas    |
			| replié | vers la droite |

	Scénario: Replié, un bloc dit son résumé à la suite de son titre, en maigre
		https://github.com/dascritch/machincast/issues/996

		Étant donné un bloc « Enchainement », replié
		Quand son résumé est « crossfade de fin 2,0 s »
		Alors « Enchainement » se dessine en gras, puis « : crossfade de fin 2,0 s » en maigre
		Et un trait va de son résumé à son bord droit

	Scénario: Le long résumé d'un bloc replié se coupe à sa largeur, sans élargir son écran
		Étant donné un bloc « Métadonnées », replié
		Quand son résumé est plus long que lui
		Alors sa largeur minimale ne change pas
		Et son résumé finit par « … », dans sa largeur

	Scénario: Un bloc dépliable qui a le focus se voit, pour qui navigue au clavier
		Étant donné un bloc « Métadonnées », replié
		Quand la touche Tab donne le focus au bloc
		Alors son titre est souligné

	Plan du scénario: L'onglet ouvert n'est souligné que pour qui navigue au clavier
		Breeze souligne le titre de l'onglet qui a le focus, et la barre d'onglets le reçoit dès l'ouverture d'une fenêtre.

		Étant donné une fenêtre aux onglets « Antenne », « Calendrier »
		Quand sa barre d'onglets reçoit le focus <origine>
		Alors son onglet ouvert <montre> le focus

		Exemples:
			| origine                     | montre        |
			| à l'ouverture de la fenêtre | ne montre pas |
			| par la touche Tab           | montre        |
			| d'un onglet qui se ferme    | ne montre pas |

	Plan du scénario: L'intitulé d'un champ est à la hauteur de son texte
		Qt place un intitulé en haut de sa ligne quand le champ est plus haut que lui, et une case à cocher tout en haut.

		Étant donné un formulaire dont <intitulé> précède <champ>
		Alors l'intitulé est <place>

		Exemples:
			| intitulé          | champ                         | place                     |
			| un texte          | un texte et un bouton         | à la hauteur du champ     |
			| une case à cocher | un nombre                     | à la hauteur du champ     |
			| un texte          | une liste de plusieurs lignes | en haut du champ          |

	Scénario: Les cases à cocher d'un formulaire s'alignent à gauche, l'une sous l'autre
		Étant donné un style qui cale les intitulés à droite, comme celui de KDE
		Et un formulaire aux cases « Début détecté », « Fin »
		Alors ses cases commencent à la même place

	Scénario: Un champ qui a un intitulé ne prend pas toute la largeur de sa ligne
		Qt ne donne pas l'intitulé d'un champ déclaré sur toute la largeur : il ne serait pas mis à sa hauteur.

		Alors aucun écran .ui n'a de champ sur toute la largeur derrière un intitulé
