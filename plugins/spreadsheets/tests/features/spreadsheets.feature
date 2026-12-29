# language: fr
Fonctionnalité: Les exports en tableurs LibreOffice et Excel
	En tant que responsable de la programmation,
	je veux exporter un tableau, l'historique de diffusion ou une simulation dans mon tableur,
	afin de trier, de compter et d'additionner sans régler l'import d'un CSV.

	https://github.com/dascritch/machincast/issues/391. Le plugin écrit les deux formats avec la seule bibliothèque
	standard de Python. Les scénarios relisent les fichiers en XML ; ils ont été ouverts dans LibreOffice le
	29 décembre 2026.

	Scénario: Le plugin offre ses deux formats, dans la langue de l'interface
		Quand Machin interface charge le plugin
		Alors il offre « Tableur LibreOffice (*.ods) », « Tableur Excel (*.xlsx) »

	Plan du scénario: Un classeur garde les titres, les dates, les durées et la couleur des événements
		Quand le plugin écrit en « <format> » le tableau « airplay » :
			| Début               | Durée    | Titre         | Événement        |
			| 2026-10-16 20:00:00 | 0:03:34  | Café à minuit | Direct (#aa3366) |
			| 2026-10-16 21:00:00 | 26:00:05 | Nuit          | Fil              |
		Alors la feuille s'appelle « airplay »
		Et ses titres « Début », « Durée », « Titre », « Événement » sont en gras, et restent affichés
		Et ses cellules sont :
			| date 2026-10-16 20:00:00 | durée 00:03:34 | texte Café à minuit | texte Direct, blanc sur #aa3366 |
			| date 2026-10-16 21:00:00 | durée 26:00:05 | texte Nuit          | texte Fil                       |

		Exemples:
			| format |
			| .ods   |
			| .xlsx  |

	Plan du scénario: Un texte reste ce qu'il est : ni formule, ni nombre, ni espace perdue
		Quand le plugin écrit en « <format> » le texte « <texte> »
		Alors la cellule relue est le texte « <relu> »

		Exemples:
			| format | texte                  | relu                   |
			| .ods   | =1+1                   | =1+1                   |
			| .xlsx  | =1+1                   | =1+1                   |
			| .ods   | 0639980012             | 0639980012             |
			| .xlsx  | 0639980012             | 0639980012             |
			| .ods   | Rock & "Roll" <live>   | Rock & "Roll" <live>   |
			| .xlsx  | Rock & "Roll" <live>   | Rock & "Roll" <live>   |
			| .ods   | deux␣␣espaces␣         | deux␣␣espaces␣         |
			| .xlsx  | deux␣␣espaces␣         | deux␣␣espaces␣         |
			| .ods   | ligne 1⏎ligne 2        | ligne 1⏎ligne 2        |
			| .xlsx  | ligne 1⏎ligne 2        | ligne 1⏎ligne 2        |
			| .ods   | étiquette abîmée ␇     | étiquette abîmée �     |
			| .xlsx  | étiquette abîmée ␇     | étiquette abîmée �     |

	Plan du scénario: Une cellule vide reste à sa place, sans rien
		Quand le plugin écrit en « <format> » une ligne de trois cellules, dont la deuxième est vide
		Alors la ligne relue est « a », vide, « c »

		Exemples:
			| format |
			| .ods   |
			| .xlsx  |

	Plan du scénario: Le nom d'une feuille perd ce que les tableurs refusent, et tient en 31 caractères
		Quand le plugin écrit en « <format> » le tableau vide « Planning du 30/11/2026 au 27/12/2026 »
		Alors la feuille s'appelle « Planning du 30-11-2026 au 27-12 »

		Exemples:
			| format |
			| .ods   |
			| .xlsx  |

	Plan du scénario: Le même tableau donne toujours le même fichier
		Quand le plugin écrit deux fois en « <format> » le même tableau
		Alors les deux fichiers sont identiques

		Exemples:
			| format |
			| .ods   |
			| .xlsx  |
