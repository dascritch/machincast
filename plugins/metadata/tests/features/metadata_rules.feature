# language: fr
Fonctionnalité: Les règles des métadonnées, sans base
	En tant que responsable d'antenne,
	je veux régler les champs, et donner ses liens, ses textes et ses images à chaque émission,
	afin de proposer une expérience plus complète de nos émissions à nos auditeurs.

	https://github.com/dascritch/machincast/issues/915 : le catalogue, l'encadré de la fiche et la fenêtre du plugin, sur
	des métadonnées en mémoire. metadata.feature les montre dans MachinCast, sur la base de test.

	Contexte:
		Étant donné des métadonnées en mémoire
		Et les événements en mémoire :
			| nom      | priorité               |
			| Matinale | show                   |
			| Le débat | show                   |
			| Musiques | background_programming |

	# ─── Le catalogue ──────────────────────────────────────

	Scénario: Une émission a ses valeurs, sinon celle de la radio pour un champ qui la prend ; un fil musical n'en a pas
		Étant donné les champs :
			| nom      | type  | radio si manquante | valeur de la radio              |
			| podcast  | url   | oui                | https://radio.example/podcasts  |
			| facebook | url   | non                | https://facebook.example/radio  |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale", "facebook": "https://facebook.example/matinale"}
		Et les métadonnées de « Musiques » : {"podcast": "https://radio.example/musiques"}
		Quand le catalogue est lu
		Alors le catalogue donne à « Matinale » {"podcast": "https://radio.example/matinale", "facebook": "https://facebook.example/matinale"}
		Et le catalogue donne à « Le débat » {"podcast": "https://radio.example/podcasts"}
		Et le catalogue donne à « Musiques » {}
		Et le catalogue donne, sans événement, {"podcast": "https://radio.example/podcasts", "facebook": "https://facebook.example/radio"}

	Scénario: Le catalogue répond de mémoire, et relit la base après 30 secondes ou un enregistrement
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| sponsor | text | non                |                    |
		Et les métadonnées de « Matinale » : {"sponsor": "Boulangerie"}
		Quand le catalogue est lu
		Et les métadonnées de « Matinale » deviennent {"sponsor": "Librairie"}
		Alors le catalogue donne à « Matinale » {"sponsor": "Boulangerie"}
		Quand 30 secondes passent
		Alors le catalogue donne à « Matinale » {"sponsor": "Librairie"}
		Quand les métadonnées de « Matinale » deviennent {"sponsor": "Cinéma"}
		Et le catalogue apprend un enregistrement
		Alors le catalogue donne à « Matinale » {"sponsor": "Cinéma"}

	Scénario: Une base injoignable laisse le catalogue tel qu'il était, et il réessaie à la réponse suivante
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| sponsor | text | non                |                    |
		Et les métadonnées de « Matinale » : {"sponsor": "Boulangerie"}
		Quand le catalogue est lu
		Et les métadonnées de « Matinale » deviennent {"sponsor": "Librairie"}
		Et la base devient injoignable et que 30 secondes passent
		Alors le catalogue donne à « Matinale » {"sponsor": "Boulangerie"}
		Quand la base répond de nouveau
		Alors le catalogue donne à « Matinale » {"sponsor": "Librairie"}

	# ─── L'encadré de la fiche ─────────────────────────────

	Scénario: L'encadré de la fiche montre un champ par ligne, et enregistre leurs valeurs
		Étant donné les champs :
			| nom     | type  | radio si manquante | valeur de la radio             |
			| podcast | url   | oui                | https://radio.example/podcasts |
			| sponsor | text  | non                |                                |
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Alors il a les lignes « podcast », « sponsor »
		Et « podcast » montre, grisée, « Valeur de la radio : https://radio.example/podcasts »
		Quand je saisis « https://radio.example/matinale » dans « podcast »
		Et je saisis « Boulangerie du coin » dans « sponsor »
		Alors la fiche est modifiée
		Quand l'encadré s'enregistre
		Alors les valeurs de « Matinale » sont {"podcast": "https://radio.example/matinale", "sponsor": "Boulangerie du coin"}

	Scénario: L'encadré montre les valeurs déjà enregistrées de l'émission, sans modifier la fiche
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio             |
			| podcast | url  | oui                | https://radio.example/podcasts |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale"}
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Alors « podcast » contient « https://radio.example/matinale »
		Et la fiche n'est pas modifiée

	Scénario: Un lien ou une adresse e-mail invalide est refusé
		Étant donné les champs :
			| nom     | type  | radio si manquante | valeur de la radio |
			| podcast | url   | non                |                    |
			| contact | email | non                |                    |
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je saisis « radio.example/matinale » dans « podcast »
		Alors l'encadré refuse l'enregistrement : « « radio.example/matinale » n'est pas un lien : il commence par http:// ou https://. »
		Quand je saisis « https://radio.example/matinale » dans « podcast »
		Et je saisis « matinale(at)radio » dans « contact »
		Alors l'encadré refuse l'enregistrement : « « matinale(at)radio » n'est pas une adresse e-mail. »

	Scénario: Vider un champ retire sa valeur
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| podcast | url  | non                |                    |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale"}
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je saisis « » dans « podcast »
		Et l'encadré s'enregistre
		Alors les valeurs de « Matinale » sont {}

	Scénario: Une image choisie est copiée dans le répertoire des documents, l'original intact, et inscrite comme créée
		Étant donné les champs :
			| nom  | type  | radio si manquante | valeur de la radio |
			| logo | image | non                |                    |
		Et le répertoire des documents réglé
		Et la liste des fichiers créés par MachinCast
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je choisis l'image « logo-matinale.png » pour « logo »
		Et l'encadré s'enregistre
		Alors « Matinale » a pour « logo » la copie « logo-<Matinale>.png » du répertoire des documents
		Et la copie est identique à l'image choisie, qui n'a pas changé
		Et la copie est dans la liste des fichiers créés par MachinCast

	Scénario: Sans répertoire des documents, une image est refusée
		Étant donné les champs :
			| nom  | type  | radio si manquante | valeur de la radio |
			| logo | image | non                |                    |
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je choisis l'image « logo-matinale.png » pour « logo »
		Alors l'encadré refuse l'enregistrement : « Choisissez le répertoire des documents dans la fenêtre du plugin des métadonnées, avant une image. »

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre règle les champs, la valeur de la radio et le répertoire des documents
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « podcast », de type « Lien », qui prend la valeur de la radio « https://radio.example/podcasts »
		Et j'ajoute le champ « sponsor », de type « Texte », sans valeur de la radio
		Et je choisis le répertoire des documents
		Et j'enregistre la fenêtre des métadonnées
		Alors la fenêtre dit « Enregistré. »
		Et les champs enregistrés sont :
			| nom     | type | radio si manquante | valeur de la radio             |
			| podcast | url  | oui                | https://radio.example/podcasts |
			| sponsor | text | non                |                                |
		Et le répertoire des documents est enregistré

	Scénario: « Enregistrer » est grisé tant qu'un champ n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Quand j'ouvre la fenêtre des métadonnées
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est grisé
		Quand j'ajoute le champ « sponsor », de type « Texte », sans valeur de la radio
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est disponible
		Quand j'enregistre la fenêtre des métadonnées
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est grisé
		Quand je retire le champ « sponsor »
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est disponible

	Plan du scénario: La fenêtre refuse un nom interne invalide ou en double, et une valeur de la radio invalide
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « <premier> », de type « <type> », qui prend la valeur de la radio « <valeur> »
		Et j'ajoute le champ « <second> », de type « Texte », sans valeur de la radio
		Et j'enregistre la fenêtre des métadonnées
		Alors la fenêtre dit « <message> »
		Et aucun champ n'est enregistré

		Exemples:
			| premier | second  | type  | valeur                | message                                                                                                                 |
			| Podcast | sponsor | Lien  | https://radio.example | Champ « Podcast » : un nom interne n'a que des lettres minuscules sans accent, des chiffres et _, et commence par une lettre. |
			| podcast | podcast | Lien  | https://radio.example | Deux champs s'appellent « podcast ».                                                                                    |
			| contact | sponsor | Adresse e-mail | contact | « contact » n'est pas une adresse e-mail.                                                                     |

	Scénario: Retirer un champ le retire des émissions qui avaient une valeur pour lui
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| podcast | url  | non                |                    |
			| sponsor | text | non                |                    |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale", "sponsor": "Boulangerie"}
		Et les métadonnées de « Le débat » : {"podcast": "https://radio.example/debat"}
		Quand j'ouvre la fenêtre des métadonnées
		Et je retire le champ « podcast »
		Et j'enregistre la fenêtre des métadonnées
		Alors les valeurs de « Matinale » sont {"sponsor": "Boulangerie"}
		Et les valeurs de « Le débat » sont {}

	Scénario: Une image de la radio est copiée dans le répertoire des documents
		Étant donné le répertoire des documents réglé
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « logo », de type « Image », sans valeur de la radio
		Et je choisis l'image « logo-radio-source.png » pour la radio
		Et j'enregistre la fenêtre des métadonnées
		Alors le champ « logo » a pour valeur de la radio la copie « logo-radio.png » du répertoire des documents

	Scénario: Sans base à l'ouverture, la fenêtre le dit
		Quand j'ouvre la fenêtre des métadonnées, sans base
		Alors la fenêtre dit « Sans base : connexion refusée »
		Et le bouton « Enregistrer » de la fenêtre des métadonnées est grisé

	Scénario: Une base perdue avant l'enregistrement se dit, et les champs saisis restent à enregistrer
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « sponsor », de type « Texte », sans valeur de la radio
		Et la fenêtre des métadonnées perd la base
		Et j'enregistre la fenêtre des métadonnées
		Alors la fenêtre dit « Sans base : connexion refusée »
		Et le bouton « Enregistrer » de la fenêtre des métadonnées est disponible
		Et aucun champ n'est enregistré
