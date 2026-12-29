# language: fr
Fonctionnalité: Ajout de fichiers sonores depuis la liste des sonores
	En tant que programmateur de l'antenne,
	je veux ajouter un fichier depuis l'interface,
	afin de programmer un contenu sans passer par un répertoire de banque.

	https://github.com/dascritch/machincast/issues/30, spec § 8.8. La liste des sonores ajoute des fichiers choisis dans
	le sélecteur du poste, ou déposés depuis le navigateur de fichiers. Un fichier est référencé là où il se trouve, sans
	copie, et n'est jamais modifié (https://github.com/dascritch/machincast/issues/96). Il entre en base à l'état
	aperçu, puis passe aussitôt par la vérification de l'indexeur, en tâche de fond. Les fichiers de test sont ceux de
	tests/fichiers-sonores ; un chemin qui commence par « …/ » est dans le répertoire temporaire du scénario.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 19:00:00 »
		Et les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Et le fichier de test « tags.flac » copié en « …/emissions/cafe.flac »
		Et le fichier de test « sain.wav » copié en « …/emissions/jingle.wav »
		Et le fichier « …/emissions/faux.mp3 », qui n'est pas un son

	Scénario: Les fichiers choisis entrent en base, puis l'indexeur les vérifie
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/cafe.flac », « …/emissions/jingle.wav », « …/emissions/faux.mp3 »
		Et la vérification des fichiers ajoutés se termine
		Alors la barre d'état a annoncé « 3 fichiers ajoutés, en cours de vérification. »
		Et la barre d'état annonce « Vérification terminée : Les Gaufres Électriques – Café à minuit, actif ; jingle.wav, actif ; faux.mp3, non supporté. »
		Et les sonores ajoutés sont en base :
			| location               | type | state       | artist                  | title         | duration |
			| …/emissions/cafe.flac  | file | active      | Les Gaufres Électriques | Café à minuit | 0:00:01  |
			| …/emissions/jingle.wav | file | active      | None                    | None          | 0:00:01  |
			| …/emissions/faux.mp3   | file | unsupported | None                    | None          | None     |
		# Les fichiers de test durent un peu moins d'une seconde : la liste ne compte que les secondes pleines.
		Et la liste montre :
			| ⚠️ | Artiste                 | Titre         | Type    | État         | Durée | Emplacement            |
			|    | Les Gaufres Électriques | Café à minuit | fichier | actif        | 0:00  | …/emissions/cafe.flac  |
			|    |                         |               | fichier | actif        | 0:00  | …/emissions/jingle.wav |
			| ⚠️ |                         |               | fichier | non supporté |       | …/emissions/faux.mp3   |
		Et les fichiers déposés sont intacts

	Scénario: Une vérification demandée juste quand le fil de la précédente se termine est faite, et annoncée
		https://github.com/dascritch/machincast/issues/552 : le fil de la vérification a vu sa file vide, et va se
		terminer ; une demande arrive à cet instant. Elle n'est pas perdue, et la vérification ne reste pas en cours.
		Étant donné une vérification demandée juste quand le fil de la précédente se termine
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/cafe.flac »
		Et la vérification des fichiers ajoutés se termine
		Alors les deux vérifications ont été faites, et annoncées

	Scénario: Un fichier ajouté entre en base à l'état aperçu, avant sa vérification
		Étant donné une vérification des fichiers ajoutés qui attend
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Alors la barre d'état annonce « 1 fichier ajouté, en cours de vérification. »
		Et les sonores ajoutés sont en base :
			| location               | type | state   | artist | title | duration |
			| …/emissions/jingle.wav | file | preview | None   | None  | None     |
		Et la liste montre :
			| ⚠️ | Artiste | Titre | Type    | État   | Durée | Emplacement            |
			|    |         |       | fichier | aperçu |       | …/emissions/jingle.wav |
		Quand la vérification attendue reprend, et se termine
		Alors les sonores ajoutés sont en base :
			| location               | type | state  | artist | title | duration |
			| …/emissions/jingle.wav | file | active | None   | None  | 0:00:01  |

	Scénario: Un fichier déjà en base n'est pas ajouté une seconde fois, et ce qui n'est pas un fichier sonore est ignoré
		Étant donné les dossiers « …/emissions/archives » du scénario
		Et les fichiers « …/emissions/notes.txt » du scénario
		Et les sonores :
			| artist | title  | type | state  | duration | location              |
			|        | Ancien | file | active | 1        | …/emissions/cafe.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/cafe.flac », « …/emissions/notes.txt », « …/emissions/archives », « …/emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Alors la barre d'état a annoncé « 1 fichier ajouté, en cours de vérification. Déjà en base : cafe.flac. Ignorés, ce ne sont pas des fichiers sonores : notes.txt, archives. »
		Et les sonores ajoutés sont en base :
			| location               | type | state  | artist | title  | duration |
			| …/emissions/cafe.flac  | file | active | None   | Ancien | 0:00:01  |
			| …/emissions/jingle.wav | file | active | None   | None   | 0:00:01  |

	Scénario: La vérification immédiate ne décode que les fichiers ajoutés
		Étant donné le fichier de test « sain.ogg » copié en « …/attente/autre.ogg »
		Et les sonores :
			| artist | title | type | state   | duration | location            |
			|        | Autre | file | preview |          | …/attente/autre.ogg |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Alors les sonores ajoutés sont en base :
			| location               | type | state   | artist | title | duration |
			| …/attente/autre.ogg    | file | preview | None   | Autre | None     |
			| …/emissions/jingle.wav | file | active  | None   | None  | 0:00:01  |

	Scénario: Renoncer au choix des fichiers n'ajoute rien, et laisse la barre d'état telle qu'elle était
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers aucun
		Alors la barre d'état n'a rien annoncé
		Et le compte de la liste est « aucun sonore »
		Quand j'ajoute les fichiers « …/emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Et j'ajoute les fichiers aucun
		Alors la barre d'état annonce « Vérification terminée : jingle.wav, actif. »

	Scénario: Un fichier déjà en base, seul, ne lance aucune vérification
		Étant donné les sonores :
			| artist | title  | type | state  | duration | location              |
			|        | Ancien | file | active | 1        | …/emissions/cafe.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/cafe.flac »
		Alors la barre d'état annonce « Déjà en base : cafe.flac. »
		Et la vérification des fichiers ajoutés est terminée

	Scénario: Les vérifications demandées passent l'une après l'autre, dans l'ordre
		Étant donné une vérification des fichiers ajoutés qui attend
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et j'ajoute les fichiers « …/emissions/cafe.flac »
		Et j'ajoute les fichiers « …/emissions/faux.mp3 »
		Et la vérification attendue reprend, et se termine
		Alors la barre d'état a annoncé, dans l'ordre, « Vérification terminée : jingle.wav, actif. », « Vérification terminée : Les Gaufres Électriques – Café à minuit, actif. », « Vérification terminée : faux.mp3, non supporté. »
		Et les vérifications ont décodé un fichier à la fois

	Scénario: Le même fichier choisi deux fois n'est ajouté qu'une fois, sous son chemin normalisé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav », « …/emissions/../emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Alors la barre d'état a annoncé « 1 fichier ajouté, en cours de vérification. »
		Et les sonores ajoutés sont en base :
			| location               | type | state  | artist | title | duration |
			| …/emissions/jingle.wav | file | active | None   | None  | 0:00:01  |

	Scénario: Une base injoignable empêche l'ajout, et la barre d'état le dit
		https://github.com/dascritch/machincast/issues/1159
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et la base devient injoignable pour l'interface
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Alors la barre d'état annonce « Ajout impossible : the connection is closed »

	# ─── Dépôt depuis le navigateur de fichiers ────────────────

	Scénario: Des fichiers déposés sur la liste des sonores s'ajoutent comme une copie, sans être touchés
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je dépose sur la liste des sonores « …/emissions/cafe.flac », « …/emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Alors le dépôt est accepté comme une copie
		Et la barre d'état a annoncé « 2 fichiers ajoutés, en cours de vérification. »
		Et les sonores ajoutés sont en base :
			| location               | type | state  | artist                  | title         | duration |
			| …/emissions/cafe.flac  | file | active | Les Gaufres Électriques | Café à minuit | 0:00:01  |
			| …/emissions/jingle.wav | file | active | None                    | None          | 0:00:01  |
		Et les fichiers déposés sont intacts

	Scénario: Un glisser qui ne propose pas la copie est refusé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je dépose sur la liste des sonores « …/emissions/cafe.flac », en ne proposant que le déplacement
		Alors le dépôt est refusé
		Et les sonores ajoutés sont en base :
			| location | type | state | artist | title | duration |

	# ─── Dépôt sur une fiche (https://github.com/dascritch/machincast/issues/1146) ───

	Scénario: Une fiche refusée ne vérifie pas les fichiers qu'on y a déposés
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et je dépose sur les éléments de la fiche « …/emissions/jingle.wav »
		Et l'enregistrement de la fiche est refusé
		Alors la vérification des fichiers ajoutés est terminée
		Et les sonores ajoutés sont en base :
			| location | type | state | artist | title | duration |

	Scénario: La fin d'une vérification se voit sur la fiche ouverte
		Étant donné une vérification des fichiers ajoutés qui attend
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et j'ouvre la fiche du fichier « …/emissions/jingle.wav »
		Alors la fiche ouverte montre l'état « aperçu »
		Quand la vérification attendue reprend, et se termine
		Alors la fiche ouverte montre l'état « actif »

	Scénario: La fin d'une vérification ne touche pas une fiche en cours de modification
		Étant donné une vérification des fichiers ajoutés qui attend
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et je dépose sur les éléments de la fiche « …/emissions/jingle.wav »
		Et j'enregistre la fiche, puis je la rouvre
		Et je dépose sur les éléments de la fiche « …/emissions/cafe.flac »
		Et la vérification attendue reprend, et se termine
		Alors la fiche montre encore ses 2 éléments, sans rien demander
		Et la barre d'état annonce « Vérification terminée : jingle.wav, actif. »

	Scénario: Seule la liste des sonores ajoute des fichiers
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet Sonores » dans le menu « Affichage »
		Et je choisis « Ouvrir l'onglet Feeds » dans le menu « Affichage »
		Alors seule la liste « Sonores » propose « ➕ Ajouter des fichiers… » et accepte les dépôts

	# ─── Vérification ──────────────────────────────────────────

	Scénario: Une vérification impossible est annoncée, et laisse le sonore en aperçu
		Étant donné un indexeur qui ne sait pas décoder les fichiers
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Alors la barre d'état annonce « Vérification impossible : aucun décodeur pour ce format ; la prochaine indexation vérifiera ces fichiers. »
		Et les sonores ajoutés sont en base :
			| location               | type | state   | artist | title | duration |
			| …/emissions/jingle.wav | file | preview | None   | None  | None     |

	Scénario: Fermer la fenêtre abandonne la vérification en cours et celles qui attendent
		https://github.com/dascritch/machincast/issues/1013 : l'examen d'un seul fichier peut durer dix minutes, sur un
		disque réseau bloqué par exemple. Les fichiers restent en aperçu, pour la prochaine indexation.

		Étant donné une vérification des fichiers ajoutés qui attend
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et j'ajoute les fichiers « …/emissions/cafe.flac »
		Et la vérification en est à son premier décodage
		Et je ferme la fenêtre de l'interface
		Alors la fenêtre s'est fermée en moins de 3 secondes
		Et la vérification des fichiers ajoutés est terminée
		Et aucun autre fichier n'a été décodé
		Et le journal dit « interface fermée : vérifications abandonnées ; la prochaine indexation vérifiera ces fichiers. »
		Et l'indexeur n'a laissé aucune transaction ouverte en base
		Et les sonores ajoutés sont en base :
			| location               | type | state   | artist | title | duration |
			| …/emissions/cafe.flac  | file | preview | None   | None  | None     |
			| …/emissions/jingle.wav | file | preview | None   | None  | None     |

	Scénario: Un disque qui ne répond plus ne retient pas la fermeture
		https://github.com/dascritch/machincast/issues/1013 : la vérification attend le système, hors de l'examen d'un
		fichier ; elle est laissée derrière, et s'arrête avec l'interface.

		Étant donné un disque des banques qui ne répond plus
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et la vérification attend le disque
		Et je ferme la fenêtre de l'interface
		Alors la fenêtre s'est fermée en moins de 3 secondes

	Scénario: Fermer la fenêtre sans vérification en cours n'abandonne rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ajoute les fichiers « …/emissions/jingle.wav »
		Et la vérification des fichiers ajoutés se termine
		Et je ferme la fenêtre de l'interface
		Alors le journal ne parle d'aucune vérification abandonnée
