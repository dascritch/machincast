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
			| système | bureau     | résultat                                                                                               |
			| 6.10.2  | KDE        | prend les greffons du système                                                                          |
			| 6.10.2  | ubuntu:KDE | prend les greffons du système                                                                          |
			| 6.10.2  | GNOME      | garde les siens                                                                                        |
			| 6.10.2  |            | garde les siens                                                                                        |
			| 6.10.3  | KDE        | garde les siens, et le journal dit « Style de KDE non chargé : Qt 6.10.2 ici, 6.10.3 dans le système » |
			| 6.9.2   | KDE        | garde les siens, et le journal dit « Style de KDE non chargé : Qt 6.10.2 ici, 6.9.2 dans le système »  |
			| absent  | KDE        | garde les siens                                                                                        |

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

	Plan du scénario: Le titre d'une zone dépliable reste à gauche, de la même taille, dépliée ou repliée
		Breeze centre les titres des encarts, et grossit ceux des encarts sans cadre, comme une zone repliée.

		Étant donné un style qui centre les titres des encarts, comme celui de KDE
		Et une zone dépliable « Métadonnées », <état>
		Alors son titre se dessine à gauche, dans la police des autres textes

		Exemples:
			| état    |
			| dépliée |
			| repliée |

	Scénario: Un style qui met les titres à gauche garde les siens
		Étant donné une zone dépliable « Métadonnées », dépliée
		Alors son titre est celui que dessine le style
