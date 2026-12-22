# language: fr
Fonctionnalité: Documentation par public
	En tant qu'utilisateur de l'interface graphique, administrateur du poste ou développeur,
	je veux une documentation qui ne s'adresse qu'à moi, claire et sans superflu,
	afin de comprendre très vite ce qui me concerne.

	https://github.com/dascritch/machincast/issues/74, https://github.com/dascritch/machincast/issues/128. Trois
	dossiers, un par public : doc/fr/utilisateur, le métier de l'antenne et l'interface graphique, que le menu
	« Aide → Documentation » ouvre ; doc/fr/administration, avec INSTALL.md, les commandes, la configuration et la
	maintenance ; doc/fr/developpement, la spécification, les règles et le poste de développement. doc/fr/utilisation.md,
	l'ancien guide, n'est plus qu'un index qui renvoie à chacun. Ces scénarios vérifient que chaque guide couvre ce
	que les programmes exposent : un ajout au code sans documentation les fait échouer.

	# ─── Organisation ──────────────────────────────────────────

	Scénario: README.md mène à chaque public, et INSTALL.md au guide d'administration, chacun dans sa langue
		Alors README.fr.md contient un lien vers doc/fr/utilisateur/README.md
		Et README.fr.md contient un lien vers doc/fr/administration/README.md
		Et README.fr.md contient un lien vers doc/fr/developpement/README.md
		Et INSTALL.fr.md contient un lien vers doc/fr/administration/README.md
		Et README.md contient un lien vers doc/en/utilisateur/README.md
		Et README.md contient un lien vers doc/en/administration/README.md
		Et README.md contient un lien vers doc/en/developpement/README.md
		Et INSTALL.md contient un lien vers doc/en/administration/README.md

	Scénario: L'ancien guide d'utilisation renvoie à chaque public
		Alors doc/fr/utilisation.md contient un lien vers utilisateur/README.md
		Et doc/fr/utilisation.md contient un lien vers administration/README.md
		Et doc/fr/utilisation.md contient un lien vers developpement/README.md

	Plan du scénario: Chaque page d'un guide figure dans son sommaire
		Alors chaque page de doc/<dossier> est liée depuis doc/<dossier>/README.md

		Exemples:
			| dossier           |
			| fr/utilisateur    |
			| fr/administration |
			| fr/developpement  |
			| en/utilisateur    |
			| en/administration |

	Scénario: Le guide utilisateur ne fait taper aucune commande
		Alors aucune page du guide utilisateur n'a de bloc de commandes à taper

	# ─── Couverture ────────────────────────────────────────────

	Scénario: Le wrapper est entièrement documenté dans le guide d'administration
		Alors chaque binaire du wrapper est documenté dans le guide d'administration
		Et chaque option du wrapper est documentée dans le guide d'administration
		Et la commande « Machin logs » est documentée dans le guide d'administration

	Plan du scénario: Chaque option d'un binaire est documentée dans le guide d'administration
		Alors chaque option de l'aide de « <executable> » est documentée dans le guide d'administration

		Exemples:
			| executable        |
			| Machin_player    |
			| Machin_indexer |
			| Machin_interface  |

	Scénario: Les états des sonores et les verdicts de la vérification sont documentés dans le guide utilisateur
		Alors chaque état d'un sonore est documenté dans le guide utilisateur
		Et chaque verdict de la vérification d'un fichier est documenté dans le guide utilisateur

	Scénario: Les métadonnées lues dans les tags sont documentées dans le guide d'administration
		Le guide de l'antenne nomme les champs de la fiche, sans leur nom technique
		(https://github.com/dascritch/machincast/issues/975).
		Alors chaque clé de métadonnées musicales tenue par l'indexeur est documentée dans le guide d'administration

	# ─── Liens ─────────────────────────────────────────────────

	Scénario: Les liens relatifs et les ancres de la documentation mènent quelque part
		Alors chaque lien relatif de la documentation mène à un fichier du dépôt
		Et chaque ancre citée par la documentation mène à un titre du fichier visé
