# language: fr
Fonctionnalité: Textes et contrôles lisibles (https://github.com/dascritch/machincast/issues/978)

	En tant qu'utilisateur de l'interface,
	je veux lire en entier chaque texte et chaque contrôle, sans agrandir la fenêtre ni deviner ce qui manque,
	afin de régler l'antenne sans erreur.

	# tests/legibility.py ouvre les onglets, les fiches, les préférences, les fenêtres et chaque plugin sur la démonstration
	# des captures, en 1280 × 800 et en 1024 × 700, et mesure la place de chaque texte. Chaque langue a son processus.
	Plan du scénario: Aucun texte ni contrôle de l'interface n'est coupé, en <langue>
		Quand je fais le tour des écrans de l'interface en « <code> », avec la police du poste, puis agrandie d'un tiers
		Alors aucun texte ni contrôle n'y est coupé

		Exemples:
			| langue   | code |
			| français | fr   |
			| anglais  | en   |

	Plan du scénario: Le tour des écrans trouve <défaut>
		Étant donné une fenêtre avec <défaut>
		Alors le tour des écrans y trouve « <élément> »

		Exemples:
			| défaut                                  | élément     |
			| une explication dont une ligne manque   | explication |
			| un bouton plus étroit que son texte     | bouton      |
			| un choix plus étroit que son texte      | choix       |
			| une indication plus longue que le champ | champ       |
			| un tableau réduit à ses titres          | tableau     |
			| un nombre écrit à l'anglaise            | nombre      |

	Scénario: Le tour des écrans ne trouve rien dans une fenêtre où tout a sa place
		Étant donné une fenêtre où tous ces éléments ont leur taille
		Alors le tour des écrans n'y trouve rien

	# ─── Un écran plus grand que sa fenêtre ───────────────────

	Scénario: Une page plus haute que sa fenêtre défile, ses textes entiers
		Étant donné une page de réglages qui défile, avec un tableau et une longue explication
		Quand sa fenêtre fait 500 × 150 pixels
		Alors la page défile en hauteur
		Et son explication est entière, et son tableau a au moins 5 lignes

	Plan du scénario: Deux encarts sont <place> dans une page large de <largeur> pixels
		Étant donné une page de réglages qui défile, avec deux encarts de 300 pixels sur une ligne
		Quand sa fenêtre fait <largeur> × 400 pixels
		Alors ses encarts sont <place>

		Exemples:
			| largeur | place              |
			| 800     | côte à côte        |
			| 500     | l'un sous l'autre  |

	Scénario: Un encart qui s'élargit passe sous l'autre, sans que la fenêtre change
		Étant donné une page de réglages qui défile, avec deux encarts de 300 pixels sur une ligne
		Et sa fenêtre fait 800 × 400 pixels
		Quand le premier encart en demande 600
		Alors ses encarts sont l'un sous l'autre

	Plan du scénario: Un trait vertical sépare deux colonnes, tant qu'elles sont côte à côte
		https://github.com/dascritch/machincast/issues/996 : l'une sous l'autre, le trait de leurs titres suffit.

		Étant donné une page de réglages qui défile, avec deux colonnes de 300 pixels
		Et sa fenêtre fait <largeur> × 400 pixels
		Quand la première colonne <état>
		Alors <trait>

		Exemples:
			| largeur | état        | trait                                                     |
			| 800     | est montrée | un trait vertical, de leur hauteur, est entre ses colonnes |
			| 500     | est montrée | la page n'a aucun trait                                   |
			| 800     | est cachée  | la page n'a aucun trait                                   |

	Scénario: Le trait entre deux colonnes n'écarte pas ce qu'elles contiennent
		Qt donne à une disposition l'espacement de la ligne où elle est, plus grand pour y loger le trait.

		Étant donné une page de réglages qui défile, avec deux colonnes de 300 pixels
		Alors ses colonnes ont l'espacement du style

	Scénario: La barre de défilement se dessine sans que Qt signale un dessin hors de propos
		La zone qui défile voit aussi passer les dessins de sa barre : le trait n'est que pour ceux de son contenu.

		Étant donné une page de réglages qui défile, avec deux colonnes de 300 pixels
		Quand sa fenêtre fait 800 × 100 pixels
		Alors la page défile en hauteur
		Et Qt n'a signalé aucun dessin hors de propos

	Scénario: Tab parcourt les champs qui défilent, dans leur ordre, puis les boutons du bas
		Étant donné une fiche qui défile au-dessus de ses boutons, avec les champs « Nom », « Mode » et « Durée », et le bouton « Enregistrer »
		Alors Tab passe par « Nom », « Mode », « Durée » et « Enregistrer »

	Scénario: La molette fait défiler la page, sans changer le réglage qu'elle survole
		Étant donné une page de réglages qui défile, avec un tableau et une longue explication
		Et sa fenêtre fait 500 × 150 pixels
		Quand je tourne la molette sur son choix
		Alors son choix n'a pas changé, et la page a défilé

	Scénario: La molette change le réglage qui a le focus
		Étant donné une page de réglages qui défile, avec un tableau et une longue explication
		Et sa fenêtre fait 500 × 150 pixels
		Quand je tourne la molette sur son choix, qui a le focus
		Alors son choix a changé

	Scénario: La fenêtre d'un plugin grandit quand il montre un formulaire
		Étant donné la fenêtre d'un plugin, qui cache un formulaire de 700 × 400 pixels
		Quand le plugin montre son formulaire
		Alors sa fenêtre le montre entier, sans défiler

	Scénario: Une fenêtre grandit même si le bureau lui rend sa taille d'avant
		https://github.com/dascritch/machincast/issues/1150 : KWin, qui active la fenêtre à ce moment-là, lui redonne la
		taille qu'il connaissait encore.
		Étant donné la fenêtre d'un plugin, qui cache un formulaire de 700 × 400 pixels
		Quand le plugin montre son formulaire
		Et le bureau rend aussitôt à la fenêtre sa taille d'avant
		Alors sa fenêtre le montre entier, sans défiler

	Scénario: Une fenêtre qui a grandi, puis réduite à la main, le reste
		Étant donné la fenêtre d'un plugin, qui cache un formulaire de 700 × 400 pixels
		Quand le plugin montre son formulaire
		Alors sa fenêtre le montre entier, sans défiler
		Quand je réduis la fenêtre du plugin à 200 pixels de haut
		Alors la fenêtre du plugin garde 200 pixels de haut

	# ─── Calendrier ───────────────────────────────────────────

	Plan du scénario: Le nom « <nom> » d'un bloc de <largeur> × <hauteur> pixels s'écrit « <montré> »
		Alors un bloc de <largeur> × <hauteur> pixels montre « <nom> » en « <montré> », à <taille> pixels

		Exemples:
			| nom              | largeur | hauteur | montré           | taille |
			| Direct du marché | 200     | 60      | Direct du marché | 12     |
			| Direct du marché | 60      | 60      | Direct…          | 12     |
			| Le Journal       | 200     | 12      | Le Journal       | 12     |
			| Le Journal       | 200     | 9       | Le Journal       | 9      |

	Scénario: Un bloc trop bas pour un nom lisible n'en a pas
		Alors un bloc de 200 × 5 pixels ne montre rien de « Le Journal »

	Scénario: Un bloc trop bas pour ses deux lignes n'en montre que la première, entière
		Alors un bloc de 200 × 24 pixels ne montre que la première ligne de « Matinale » et « 1 semaine sur 2 »

	Plan du scénario: Le nom d'un bloc se lit en thème <thème>, à l'antenne comme estompé
		Alors sur le fond « <fond> », le nom des blocs de chaque priorité a un contraste d'au moins 4,5

		Exemples:
			| thème  | fond    |
			| clair  | #efefef |
			| sombre | #202326 |

	# ─── Voyants de l'antenne ─────────────────────────────────

	Plan du scénario: Le voyant « <voyant> » se lit, éteint comme allumé
		Alors allumé en « <teinte> », le texte du voyant « <voyant> » a un contraste d'au moins 4,5
		Et éteint, il a la couleur des textes de l'écran
		Et sa taille suit celle de la police de l'écran

		Exemples:
			| voyant     | teinte  |
			| Blanc      | #e0a020 |
			| Saturation | #d03030 |

	# ─── Fenêtres refermées (https://github.com/dascritch/machincast/issues/1029) ───

	Scénario: Des fenêtres ouvertes puis refermées laissent l'écran du poste à Qt
		PySide détruisait l'écran avec les fenêtres qui le lui avaient demandé, quand le ramasse-miettes de Python les
		effaçait ensemble ; la fenêtre suivante plantait l'interface.
		Quand des fenêtres s'ouvrent à la taille de leur contenu, puis se referment, dans une application à part
		Alors l'écran du poste existe toujours, et une autre fenêtre s'ouvre
