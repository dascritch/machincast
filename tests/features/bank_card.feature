# language: fr
Fonctionnalité: Fiche d'une banque
	En tant que programmateur de l'antenne,
	je veux gérer une banque et la liste de ses sonores,
	afin de contrôler ce que la banque peut diffuser et dans quel ordre.

	https://github.com/dascritch/machincast/issues/31, spec § 8.4. La fiche s'ouvre dans un onglet qui se ferme, depuis
	la liste des banques ; ses modifications ne partent en base qu'au clic sur « Enregistrer ». Les fenêtres de dialogue
	(choix d'un répertoire ou de sonores, questions) sont remplacées par les réponses du scénario, qui note chaque
	question posée. Un chemin qui commence par « …/ » est dans le répertoire temporaire du scénario.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-16 20:00:30 »
		Et les sonores :
			| artist      | title         | type | state  | duration | location                      |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/jingles/hiver/cafe.flac  |
			| Aube        | Matin clair   | file | active | 200      | /srv/jingles/hiver/matin.flac |
			|             | Jingle        | file | active | 8        | /srv/habillage/jingle.flac    |
			|             | Spot          | file | active | 30       | /srv/pubs/spot.flac           |
		Et la banque « Jingles », séquentielle, de nom public « Radio Thune », marquée « ne pas répéter », avec « Café à minuit », « Matin clair »
		Et les répertoires « /srv/jingles/hiver » de la banque « Jingles »
		Et la banque « Jingles » applique à défaut 1 seconde de crossfade de fin
		Et la grille a un événement borné

	# ─── Ouverture et fermeture ────────────────────────────────

	Scénario: La fiche d'une banque s'ouvre dans un onglet, depuis la liste des banques
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et j'ouvre la ligne « Jingles »
		Alors l'onglet ouvert est « Banque : Jingles »
		Et la fiche montre le nom interne « Jingles », le nom public « Radio Thune », le mode « ordre descendant du tableau des sonores », le masquage « hérité du sonore » et « ne pas répéter » coché
		Et la fiche montre les répertoires « /srv/jingles/hiver »
		Et la fiche montre les sonores :
			| Sonore                      | Durée | État  | Emplacement                   |
			| Les Gaufres – Café à minuit | 3:34  | actif | /srv/jingles/hiver/cafe.flac  |
			| Aube – Matin clair          | 3:20  | actif | /srv/jingles/hiver/matin.flac |
		Et les encarts de la fiche précédés d'un trait vertical sont « Sonores »
		Et l'écran de détail de banque « Jingles » est demandé

	Scénario: Le masquage dit ce qui remplace l'artiste et le titre
		https://github.com/dascritch/machincast/issues/328

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors le choix du masquage de la fiche propose « Hérité du sonore », « Masqué par le nom public de la banque », « Affichés »

	# ─── Avertissement en haut de la fiche (https://github.com/dascritch/machincast/issues/328) ─────

	Scénario: Une banque sans sonore actif le dit en haut de sa fiche, et s'enregistre quand même
		Étant donné la banque « Pubs », aléatoire, sans nom public, avec « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Alors la fiche n'avertit pas en haut
		Quand je retire le sonore « Spot »
		Alors la fiche avertit en haut « Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. »
		Quand j'enregistre la fiche, puis je la rouvre
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs
		Et la fiche avertit en haut « Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. »

	Scénario: Une banque dont un sonore est erroné ou non supporté le dit en haut de sa fiche
		Étant donné les sonores :
			| artist | title | type | state       | duration | location        |
			|        | Abîmé | file | corrupt     | 8        | /srv/abime.flac |
			|        | Image | file | unsupported | 8        | /srv/image.png  |
		Et la banque « Pubs », aléatoire, sans nom public, avec « Spot », « Abîmé », « Image »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Pubs »
		Alors la fiche avertit en haut « Banque avec 2 sonores erronés ou non supportés : la diffusion ne les joue pas. »
		Quand je retire le sonore « Image »
		Alors la fiche avertit en haut « Banque avec 1 sonore erroné ou non supporté : la diffusion ne le joue pas. »
		Quand je retire le sonore « Spot »
		Alors la fiche avertit en haut « Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. »
		Quand je retire le sonore « Abîmé »
		Alors la fiche avertit en haut « Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. »

	# ─── Ouvrir un sonore (https://github.com/dascritch/machincast/issues/115) ─────

	Scénario: Un double-clic sur un sonore de la banque ouvre sa fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ouvre le sonore « Aube – Matin clair » de la banque
		Alors l'onglet ouvert est « Sonore : Matin clair »
		Et la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Banque : Jingles », « Sonore : Matin clair », « Incidents »

	Scénario: Entrée sur le sonore choisi ouvre aussi sa fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je choisis le sonore « Les Gaufres – Café à minuit » de la banque, puis j'appuie sur Entrée
		Alors l'onglet ouvert est « Sonore : Café à minuit »

	Scénario: Ouvrir un sonore laisse la banque modifiée telle quelle
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « Jingles du soir »
		Et j'ouvre le sonore « Aube – Matin clair » de la banque
		Et j'ouvre l'onglet « Banque : Jingles »
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont actifs
		Et aucune question n'a été posée

	Scénario: Un fichier déposé, pas encore enregistré, n'a pas encore de fiche
		Étant donné les fichiers « …/nouveau.ogg » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les sonores de la fiche « …/nouveau.ogg »
		Et j'ouvre le sonore « nouveau.ogg » de la banque
		Alors l'onglet ouvert est « Banque : Jingles »

	Scénario: Un sonore sans durée ou sans titre le montre, un fichier pas encore décodé par son nom
		Étant donné les sonores :
			| artist | title         | type   | state   | duration | location                    |
			|        | Direct studio | stream | active  |          | https://flux.exemple/direct |
			|        | Nouveau       | file   | preview |          | /srv/jingles/nouveau.flac   |
			|        |               | stream | active  |          | https://flux.exemple/autre  |
			| Aube   |               | file   | active  | 60       | /srv/jingles/aube.flac      |
			|        |               | file   | preview |          | /srv/jingles/brut.flac      |
		Et la banque « Tubes », aléatoire, sans nom public, avec « Direct studio », « Nouveau »
		Et les sonores sans titre « https://flux.exemple/autre », « /srv/jingles/aube.flac », « /srv/jingles/brut.flac » sont dans la banque « Tubes »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Alors la fiche montre les sonores :
			| Sonore        | Durée    | État   | Emplacement                 |
			| Direct studio | inconnue | actif  | https://flux.exemple/direct |
			| Nouveau       |          | aperçu | /srv/jingles/nouveau.flac   |
			| (sans titre)  | inconnue | actif  | https://flux.exemple/autre  |
			| Aube          | 1:00     | actif  | /srv/jingles/aube.flac      |
			| brut.flac     |          | aperçu | /srv/jingles/brut.flac      |

	Scénario: Une fiche déjà ouverte revient au premier plan, sans second onglet
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ouvre l'onglet « Antenne »
		Et j'ouvre la fiche de la banque « Jingles »
		Alors l'onglet ouvert est « Banque : Jingles »
		Et la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Banque : Jingles », « Incidents »

	Scénario: Chaque clic sur « Nouvelle banque » ouvre une nouvelle fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Nouvelle banque », « Nouvelle banque », « Incidents »

	Scénario: Seuls les onglets des fiches se ferment, pas ceux de l'onglet Antenne et des listes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors seul l'onglet « Banque : Jingles » a un bouton de fermeture

	Scénario: Une fiche sans modification se ferme sans question
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je ferme l'onglet « Banque : Jingles »
		Alors aucune question n'a été posée
		Et la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Et la fiche fermée est libérée

	Plan du scénario: Fermer une fiche modifiée demande quoi faire de ses modifications
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « Jingles du soir »
		Et je réponds « <reponse> » à la question de fermeture
		Et je ferme l'onglet « Banque : Jingles »
		Alors la question de fermeture a nommé « Banque : Jingles »
		Et la fenêtre <a ou non> d'onglet de fiche
		Et la banque « <nom> » est en base : nom public « Radio Thune », séquentielle, masquage « hérité du sonore », avec « ne pas répéter »

		Exemples:
			| reponse     | a ou non  | nom             |
			| Enregistrer | n'a plus  | Jingles du soir |
			| Abandonner  | n'a plus  | Jingles         |
			| Continuer l'édition | a encore  | Jingles         |

	Plan du scénario: Fermer la fenêtre demande aussi quoi faire des fiches modifiées
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « Jingles du soir »
		Et je réponds « <reponse> » à la question de fermeture
		Et je ferme la fenêtre de l'interface
		Alors la fenêtre de l'interface est <etat>
		Et la banque « <nom> » est en base : nom public « Radio Thune », séquentielle, masquage « hérité du sonore », avec « ne pas répéter »

		Exemples:
			| reponse     | etat     | nom             |
			| Enregistrer | fermée   | Jingles du soir |
			| Abandonner  | fermée   | Jingles         |
			| Continuer l'édition | ouverte  | Jingles         |

	# ─── Modification ──────────────────────────────────────────

	Scénario: Les champs modifiés partent en base à l'enregistrement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « Jingles d'été »
		Et je saisis le nom public « Radio Thune, l'été »
		Et je choisis le mode « aléatoire »
		Et je choisis le masquage « masqué par le nom public de la banque »
		Et je décoche « ne pas répéter »
		Alors la banque « Jingles » est en base : nom public « Radio Thune », séquentielle, masquage « hérité du sonore », avec « ne pas répéter »
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles d'été » est en base : nom public « Radio Thune, l'été », aléatoire, masquage « masqués », sans « ne pas répéter »
		Et l'onglet ouvert est « Banque : Jingles d'été »

	Plan du scénario: Le masquage a trois valeurs, dont « hérité du sonore », qui laisse décider le sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je choisis le masquage « masqué par le nom public de la banque »
		Et j'enregistre la fiche, puis je la rouvre
		Et je choisis le masquage « <choix> »
		Et j'enregistre la fiche
		Alors la banque « Jingles » est en base : nom public « Radio Thune », séquentielle, masquage « <masquage> », avec « ne pas répéter »

		Exemples:
			| choix                                 | masquage         |
			| hérité du sonore                      | hérité du sonore |
			| masqué par le nom public de la banque | masqués          |
			| affichés                              | affichés         |

	Plan du scénario: Cocher une durée des sonores d'une grande banque ne gèle pas la fiche
		https://github.com/dascritch/machincast/issues/194 : chaque marque posée ou effacée faisait recalculer la largeur de
		toute la colonne, et cocher la durée maximale, encore à 0:00:00, marquait d'un coup tous les sonores.

		Étant donné 3000 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 5000 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je coche la durée <borne> des sonores
		Alors la fiche a marqué hors des durées <marques> sonores en moins de 2 secondes

		Exemples:
			| borne    | marques |
			| maximale | 3002    |
			| minimale | 0       |

	Scénario: Enregistrer une grande banque ne relit pas toutes ses lignes à chaque ligne
		https://github.com/dascritch/machincast/issues/383 : la relecture de la fiche, après l'enregistrement, vidait la
		liste ligne à ligne, et chaque retrait relisait les états de toutes les lignes restantes ; 30 000 sonores prenaient
		472 secondes.

		Étant donné 3000 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 5000 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom public « Les jingles »
		Et je compte les lectures de toutes les lignes de la fiche
		Et j'enregistre la fiche
		Alors la fiche a lu toutes ses lignes au plus 10 fois
		Quand j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre 3002 sonores

	Scénario: Retirer d'un coup la plupart des sonores d'une grande banque ne relit pas toutes ses lignes à chaque ligne
		Étant donné 3000 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 5000 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je choisis les 2500 derniers sonores de la fiche
		Et je compte les lectures de toutes les lignes de la fiche
		Et je retire les sonores choisis
		Alors la fiche a lu toutes ses lignes au plus 10 fois
		Et la fiche montre 502 sonores

	Scénario: Des milliers de sonores choisis se retirent et s'enregistrent sans refaire les boutons à chaque ligne
		https://github.com/dascritch/machincast/issues/780 : chaque ligne choisie retirée de la liste recomptait les lignes
		choisies ; désactiver 12 000 sonores d'une banque s'enregistrait en 34 secondes, et les retirer en prenait 40.

		Étant donné 3000 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 5000 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je compte les mises à jour des boutons de la fiche
		Et je choisis d'un coup les 1500 derniers sonores de la fiche
		Et je retire les sonores choisis
		Et je choisis d'un coup les 1000 derniers sonores de la fiche
		Et j'enregistre la fiche
		Alors la fiche a mis à jour ses boutons au plus 12 fois
		Quand j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre 1502 sonores

	# ─── Pages (https://github.com/dascritch/machincast/issues/383) ─────────────────

	Scénario: Une grande banque ne montre d'abord que sa première page, dans l'ordre de la banque
		Étant donné 250 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre 100 sonores
		Et la liste des sonores de la fiche a pour titre « Sonores : 100 montrés sur 252, la suite se charge en descendant »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Descendre au bas de la liste charge la page suivante, jusqu'au dernier sonore
		Étant donné 250 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je descends au bas de la liste des sonores de la fiche
		Alors la fiche montre 200 sonores
		Quand je descends au bas de la liste des sonores de la fiche
		Alors la fiche montre 252 sonores
		Et la liste des sonores de la fiche a pour titre « Sonores »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Après la page suivante de la liste des sonores, ce que la fiche enregistre est aussitôt en base
		https://github.com/dascritch/machincast/issues/560 : la page suivante lue hors d'une transaction laissait la
		connexion de l'interface dans une transaction jamais validée, jusqu'à sa fermeture.
		Étant donné 250 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je descends au bas de la table de la liste
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom public « Les jingles »
		Et j'enregistre la fiche
		Alors une autre connexion voit la banque « Jingles » de nom public « Les jingles »

	Scénario: L'avertissement d'une banque compte aussi ses sonores pas encore montrés
		Étant donné 250 sonores de 3:00 de plus dans la banque « Jingles »
		Et le dernier sonore de la banque « Jingles » est à l'état « erroné »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre 100 sonores
		Et la fiche avertit en haut « Banque avec 1 sonore erroné ou non supporté : la diffusion ne le joue pas. »

	Scénario: Enregistrer une banque sans toucher à ses sonores ne les réécrit pas
		Étant donné les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je compte les réécritures des sonores de la banque
		Et je saisis le nom public « Les jingles »
		Et j'enregistre la fiche
		Alors la fiche a réécrit les sonores de la banque 0 fois

	Scénario: Retirer un sonore d'une banque lue en partie garde, dans leur ordre, ceux qui ne sont pas encore montrés
		Étant donné 250 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je réponds « ➖ Retirer quand même » à l'avertissement de réintégration
		Et je retire le sonore « Matin clair »
		Et j'enregistre la fiche
		Alors en base, la banque « Jingles » a 251 sonores dans l'ordre de la fiche, « Café à minuit » d'abord

	Scénario: Ajouter un sonore à une banque lue en partie la lit d'abord en entier, et l'ajoute à la fin
		Étant donné 250 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 100 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute les sonores « Spot »
		Alors la fiche montre 253 sonores
		Et la liste des sonores de la fiche a pour titre « Sonores »
		Quand j'enregistre la fiche
		Alors en base, la banque « Jingles » a 253 sonores dans l'ordre de la fiche, « Spot » en dernier

	# ─── Détection de silence (https://github.com/dascritch/machincast/issues/146) ─────────────────

	Scénario: Une nouvelle banque n'active pas la détection de silence
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors la case « détection de silence » de la fiche est décochée

	Scénario: La détection de silence d'une banque part en base à l'enregistrement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la case « détection de silence » de la fiche est décochée
		Quand je coche « détection de silence »
		Alors la banque « Jingles » n'active pas la détection de silence
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » active la détection de silence
		Quand je décoche « détection de silence »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » n'active pas la détection de silence

	# ─── Crossfades (https://github.com/dascritch/machincast/issues/143) ─────────────────────────

	Scénario: Une banque laisse d'abord ses sonores décider de leurs crossfades
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors la fiche montre les crossfades :
			| côté  | règle                   | durée | durée modifiable |
			| début | Garder ceux des sonores | 0,0 s | non              |
			| fin   | Garder ceux des sonores | 0,0 s | non              |
		Et le crossfade de début se règle parmi « Garder ceux des sonores », « Appliquer si le sonore n'en a pas », « Imposer à tous les sonores »

	Scénario: Les règles et les durées des crossfades partent en base à l'enregistrement, chaque côté la sienne
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je choisis pour le crossfade de début la règle « Imposer à tous les sonores »
		Et je saisis 1,5 seconde de crossfade de début dans la fiche
		Et je choisis pour le crossfade de fin la règle « Appliquer si le sonore n'en a pas »
		Et je saisis 2,2 seconde de crossfade de fin dans la fiche
		Alors la fiche montre les crossfades :
			| côté  | règle                             | durée  | durée modifiable |
			| début | Imposer à tous les sonores        | 1,5 s  | oui              |
			| fin   | Appliquer si le sonore n'en a pas | 2,2 s  | oui              |
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » a en base les crossfades « forced » 1,5 seconde au début, et « default » 2,2 secondes à la fin
		Quand je choisis pour le crossfade de début la règle « Garder ceux des sonores »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » a en base les crossfades « sound » 1,5 seconde au début, et « default » 2,2 secondes à la fin
		Et la fiche montre les crossfades :
			| côté  | règle                             | durée  | durée modifiable |
			| début | Garder ceux des sonores           | 1,5 s  | non              |
			| fin   | Appliquer si le sonore n'en a pas | 2,2 s  | oui              |

	Scénario: L'enchainement des sonores est dans un encart replié à l'ouverture de la fiche
		https://github.com/dascritch/machincast/issues/728 : la fiche s'allège de cinq lignes ;
		l'encart a le nom de celui de la fiche d'un sonore.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors les encarts repliés de la fiche sont « Enchainement »
		Et les encarts dépliés de la fiche sont « Répertoires indexés », « Sonores »
		Et l'encart « Enchainement » a les champs « Détection de silence : les sonores sont joués sans leurs silences détectés », « Crossfade de début », « Crossfade de fin », « Fade-in près d'une crête », « Fade-out près d'une crête »

	Scénario: L'encart « Enchainement » déplié le reste sur les fiches de banque suivantes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je clique sur le titre de l'encart « Enchainement »
		Alors les encarts dépliés de la fiche sont « Enchainement », « Répertoires indexés », « Sonores »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs
		Quand la fenêtre de l'interface se ferme, puis s'ouvre de nouveau
		Et j'ouvre la fiche de la banque « Jingles »
		Alors les encarts dépliés de la fiche sont « Enchainement », « Répertoires indexés », « Sonores »

	Scénario: Replié, l'encart « Enchainement » résume ce que la banque règle elle-même
		https://github.com/dascritch/machincast/issues/728 : la fiche dit d'un coup d'œil si la banque change
		l'enchainement de ses sonores ; déplié, l'encart montre ses champs, et son titre seul.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors l'encart « Enchainement » a pour titre « Enchainement : crossfade de fin 1,0 s »
		Quand je clique sur le titre de l'encart « Enchainement »
		Alors l'encart « Enchainement » a pour titre « Enchainement »
		Quand je choisis pour le crossfade de début la règle « Imposer à tous les sonores »
		Et je saisis 2,5 seconde de crossfade de début dans la fiche
		Et je choisis le fade-in « Forcer » et le fade-out « Interdire » de la fiche
		Et je coche « détection de silence »
		Et je clique sur le titre de l'encart « Enchainement »
		Alors l'encart « Enchainement » a pour titre « Enchainement : sans les silences · crossfade de début imposé 2,5 s · crossfade de fin 1,0 s · fade-in forcé · fade-out interdit »

	Scénario: Sans réglage propre à la banque, l'encart « Enchainement » replié n'a que son titre
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors l'encart « Enchainement » a pour titre « Enchainement »

	# ─── Fade-in et fade-out près d'une crête (https://github.com/dascritch/machincast/issues/823) ───────────────

	Scénario: Une banque force, interdit, ou laisse au sonore et aux réglages globaux son fade-in et son fade-out ; les règles partent dans ses propriétés
		https://github.com/dascritch/machincast/issues/823 : sans règle, le seuil de crête du sonore, ou celui des
		paramètres du service, décide ; la banque n'a pas de seuil ni de position à elle.

		Étant donné la banque « Jingles » a en propriété « couleur » la valeur « bleu »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre le fade-in « Selon les réglages du sonore et globaux » et le fade-out « Selon les réglages du sonore et globaux »
		Quand je choisis le fade-in « Forcer » et le fade-out « Interdire » de la fiche
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et la banque « Jingles » a en base les règles : fade-in « force », fade-out « forbid »
		Et la banque « Jingles » garde en propriété « couleur » la valeur « bleu »
		Et la fiche montre le fade-in « Forcer » et le fade-out « Interdire »
		Quand je choisis le fade-in « Selon les réglages du sonore et globaux » et le fade-out « Selon les réglages du sonore et globaux » de la fiche
		Et j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » n'a pas de règle de fade en base
		Et la banque « Jingles » garde en propriété « couleur » la valeur « bleu »

	# ─── Durées des sonores (https://github.com/dascritch/machincast/issues/147) ───────────────────

	Scénario: Les durées minimale et maximale des sonores sont facultatives, et partent en base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre les durées des sonores : minimale aucune, maximale aucune
		Quand je fixe la durée minimale des sonores à « 0:03:00 »
		Et je fixe la durée maximale des sonores à « 0:06:30 »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et la banque « Jingles » a en base les durées des sonores de 180 à 390 secondes
		Quand je retire la durée minimale des sonores
		Et j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » a en base les durées des sonores d'aucune à 390 secondes
		Et la fiche montre les durées des sonores : minimale aucune, maximale « 0:06:30 »

	Scénario: Une durée minimale plus longue que la maximale n'est pas enregistrée, et dit pourquoi
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je fixe la durée minimale des sonores à « 0:05:00 »
		Et je fixe la durée maximale des sonores à « 0:04:00 »
		Et j'enregistre la fiche
		Alors la fiche signale « La durée minimale des sonores dépasse la durée maximale. »
		Et l'erreur est en haut de la fiche, sur un liseré rouge de 4 pixels
		Et les champs signalés par ⚠️ sont « Durée minimale des sonores », « Durée maximale des sonores »
		Et la banque « Jingles » a en base les durées des sonores d'aucune à aucune secondes

	Scénario: Un sonore hors des durées de la banque est signalé dans sa liste, avant que l'indexation l'en retire
		https://github.com/dascritch/machincast/issues/147 : le signalement est permissif ; il suit les durées de la fiche, avant même
		l'enregistrement. Un sonore de durée inconnue n'est pas signalé.

		Étant donné les sonores :
			| artist | title   | type | state   | duration | location                        |
			|        | Inconnu | file | preview |          | /srv/jingles/hiver/inconnu.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors les durées de la banque ont pour infobulle « Facultative : un sonore de la banque qui en sort est signalé ici, et la prochaine indexation l'en retire. Son fichier n'est pas touché. »
		Quand j'ajoute les sonores « Inconnu »
		Alors la fiche ne marque aucun sonore hors des durées
		Quand je fixe la durée minimale des sonores à « 0:03:20 »
		Et je fixe la durée maximale des sonores à « 0:03:34 »
		Alors la fiche ne marque aucun sonore hors des durées
		Quand je retire la durée maximale des sonores
		Et je fixe la durée minimale des sonores à « 0:03:30 »
		Alors la fiche marque hors des durées les sonores :
			| sonore             | infobulle                                                    |
			| Aube – Matin clair | 3:20 : plus court que le minimum de la banque, 3:30.         |
		Quand je fixe la durée maximale des sonores à « 0:03:30 »
		Alors la fiche marque hors des durées les sonores :
			| sonore                      | infobulle                                            |
			| Les Gaufres – Café à minuit | 3:34 : plus long que le maximum de la banque, 3:30.  |
			| Aube – Matin clair          | 3:20 : plus court que le minimum de la banque, 3:30. |
		Quand j'ajoute les sonores « Jingle »
		Alors la fiche marque hors des durées les sonores :
			| sonore                      | infobulle                                            |
			| Les Gaufres – Café à minuit | 3:34 : plus long que le maximum de la banque, 3:30.  |
			| Aube – Matin clair          | 3:20 : plus court que le minimum de la banque, 3:30. |
			| Jingle                      | 0:08 : plus court que le minimum de la banque, 3:30. |
		Quand j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et la banque « Jingles » a en base les durées des sonores de 210 à 210 secondes
		Quand je retire la durée minimale des sonores
		Et je retire la durée maximale des sonores
		Alors la fiche ne marque aucun sonore hors des durées

	Scénario: Les durées en base marquent les sonores dès l'ouverture, et changer une durée déjà fixée modifie la fiche
		Étant donné la banque « Jingles » veut des sonores d'au plus 3:30
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre les durées des sonores : minimale aucune, maximale « 0:03:30 »
		Et la fiche marque hors des durées les sonores :
			| sonore                      | infobulle                                           |
			| Les Gaufres – Café à minuit | 3:34 : plus long que le maximum de la banque, 3:30. |
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs
		Quand je fixe la durée maximale des sonores à « 0:20:00 »
		Alors la fiche ne marque aucun sonore hors des durées
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs

	Scénario: Un sonore hors des durées d'une autre banque n'est pas signalé dans celle-ci
		https://github.com/dascritch/machincast/issues/210 : chaque banque ne signale que ses propres durées.

		Étant donné la banque « Pubs », aléatoire, sans nom public, avec « Café à minuit », « Spot »
		Et la banque « Pubs » veut des sonores d'au moins 0:10 et d'au plus 1:00
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche ne marque aucun sonore hors des durées
		Quand j'ouvre la fiche de la banque « Pubs »
		Alors la fiche marque hors des durées les sonores :
			| sonore                      | infobulle                                           |
			| Les Gaufres – Café à minuit | 3:34 : plus long que le maximum de la banque, 1:00. |

	Scénario: Les noms sont enregistrés sans les espaces qui les entourent, et un nom public vide n'en est pas un
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne «  Jingles du soir  »
		Et je saisis le nom public «   »
		Et j'enregistre la fiche
		Alors la banque « Jingles du soir » est en base : sans nom public, séquentielle, masquage « hérité du sonore », avec « ne pas répéter »

	Plan du scénario: Une fiche invalide n'est pas enregistrée, et dit pourquoi
		Étant donné la banque « Tubes », aléatoire, sans nom public, avec « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « <nom> »
		Et je saisis le nom public « Autre nom »
		Et j'enregistre la fiche
		Alors la fiche signale « <message> »
		Et la banque « Jingles » est en base : nom public « Radio Thune », séquentielle, masquage « hérité du sonore », avec « ne pas répéter »
		Et l'onglet ouvert est « Banque : Jingles »

		Exemples:
			| nom   | message                                    |
			|       | Le nom interne est obligatoire.            |
			| Tubes | Une autre banque s'appelle déjà « Tubes ». |

	Scénario: Un nom interne fait d'espaces est vide, donc refusé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne «    »
		Et j'enregistre la fiche
		Alors la fiche signale « Le nom interne est obligatoire. »
		Et les champs signalés par ⚠️ sont « Nom interne »

	Scénario: Le message d'une fiche invalide s'efface à l'enregistrement suivant
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne «  »
		Et j'enregistre la fiche
		Et je saisis le nom interne « Jingles du soir »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien

	Scénario: Une base injoignable à l'enregistrement est signalée, et la fiche garde ses modifications
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « Jingles du soir »
		Et la base devient injoignable pour l'interface
		Et j'enregistre la fiche
		Alors la fiche signale un enregistrement impossible
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs
		Et la banque « Jingles » est en base : nom public « Radio Thune », séquentielle, masquage « hérité du sonore », avec « ne pas répéter »

	Scénario: « Annuler » remet la fiche telle qu'elle est en base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne « Autre nom »
		Et je saisis le nom public « Autre »
		Et je choisis le mode « aléatoire »
		Et je choisis le masquage « affichés »
		Et je décoche « ne pas répéter »
		Et j'ajoute le répertoire « /srv/jingles/automne »
		Et je descends le sonore « Café à minuit »
		Et j'annule les modifications de la fiche
		Alors la fiche montre le nom interne « Jingles », le nom public « Radio Thune », le mode « ordre descendant du tableau des sonores », le masquage « hérité du sonore » et « ne pas répéter » coché
		Et la fiche montre les répertoires « /srv/jingles/hiver »
		Et la fiche montre les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair »
		Quand je ferme l'onglet « Banque : Jingles »
		Alors aucune question n'a été posée

	Plan du scénario: Toute modification de la fiche rend « Enregistrer » et « Annuler » actifs
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je réponds « ➖ Retirer quand même » à l'avertissement de réintégration
		Et <modification>
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont actifs

		Exemples:
			| modification                                                                                  |
			| je saisis le nom interne « Jingles du soir »                                                  |
			| je saisis le nom public « Radio Thune, le soir »                                              |
			| je choisis le mode « aléatoire »                                                              |
			| je choisis le masquage « masqué par le nom public de la banque »                                                            |
			| je décoche « ne pas répéter »                                                                 |
			| je choisis pour le crossfade de début la règle « Imposer à tous les sonores »                 |
			| je choisis pour le crossfade de fin la règle « Garder ceux des sonores »                      |
			| je saisis 2 seconde de crossfade de fin dans la fiche                                         |
			| je fixe la durée minimale des sonores à « 0:01:00 »                                           |
			| je fixe la durée maximale des sonores à « 0:10:00 »                                           |
			| j'ajoute le répertoire « /srv/jingles/automne »                                               |
			| je retire le répertoire « /srv/jingles/hiver »                                                |
			| j'ajoute les sonores « Spot »                                                                 |
			| je retire le sonore « Café à minuit »                                                         |
			| je descends le sonore « Café à minuit »                                                       |
			| je monte le sonore « Matin clair »                                                            |

	Scénario: Les boutons « Enregistrer » et « Annuler » ne servent qu'à une fiche modifiée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs
		Quand je coche « ne pas répéter »
		Et je décoche « ne pas répéter »
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont actifs
		Quand j'enregistre la fiche, puis je la rouvre
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	# ─── Enregistrement (https://github.com/dascritch/machincast/issues/382) ───
	# Pendant l'enregistrement, toute la fiche est grisée, pour montrer que l'application y travaille. Réussi par
	# « Enregistrer », il ferme l'onglet d'une banque, comme d'un événement, d'une séquence ou d'un sonore ; refusé, la
	# fiche se dégrise et reste ouverte.

	Scénario: Pendant l'enregistrement, la fiche est grisée, et son onglet se ferme quand il a réussi
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom public « Les jingles »
		Et je note si la fiche est grisée pendant son enregistrement
		Et j'enregistre la fiche
		Alors la fiche était grisée pendant son enregistrement
		Et l'onglet « Banque : Jingles » est fermé
		Et la banque « Jingles » est en base : nom public « Les jingles », séquentielle, masquage « hérité du sonore », avec « ne pas répéter »

	Scénario: Un enregistrement refusé dégrise la fiche, qui reste ouverte et dit pourquoi
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je saisis le nom interne «  »
		Et je note si la fiche est grisée pendant son enregistrement
		Et j'enregistre la fiche
		Alors la fiche était grisée pendant son enregistrement
		Et la fiche n'est plus grisée
		Et l'onglet ouvert est « Banque : Jingles »
		Et la fiche signale « Le nom interne est obligatoire. »

	# ─── Enregistrement long (https://github.com/dascritch/machincast/issues/780) ───
	# L'enregistrement tient le fil de l'interface. Au-delà d'une seconde, un encadré au milieu de la fiche, grisée, dit le
	# traitement en cours, avec une barre de progression ; les sonores s'écrivent par tranches pour qu'elle avance. Dans
	# ces scénarios, l'horloge n'avance que de la durée donnée à chaque écriture.

	Scénario: Un enregistrement de plus d'une seconde montre sa progression, sur la fiche
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Et la liste d'une banque s'écrit par 1 sonore à la fois, en 0,6 seconde
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je choisis le sonore « Spot »
		Et je clique sur « ↥ Monter »
		Et j'enregistre la fiche
		Alors la barre de progression a montré, au milieu de la fiche :
			| traitement                              | part  |
			| Enregistrement de la liste des sonores… | 50 %  |
			| Enregistrement de la liste des sonores… | 75 %  |
			| Vérification de la fiche…               | 100 % |
			| Relecture de la fiche…                  | 100 % |
		Et la barre de progression n'est plus là
		Et l'onglet « Banque : Tubes » est fermé
		Et les sonores de la banque « Tubes » sont, dans l'ordre, « Café à minuit », « Matin clair », « Spot », « Jingle »

	Scénario: Un enregistrement d'une seconde au plus ne montre pas de barre de progression
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Et la liste d'une banque s'écrit par 2 sonore à la fois, en 0,4 seconde
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je choisis le sonore « Spot »
		Et je clique sur « ↥ Monter »
		Et j'enregistre la fiche
		Alors aucune barre de progression ne s'est montrée
		Et l'onglet « Banque : Tubes » est fermé

	Scénario: Un enregistrement long que la base refuse retire la barre de progression, et la fiche dit pourquoi
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Et la liste d'une banque s'écrit par 1 sonore à la fois, en 0,6 seconde
		Et la base refuse le sonore à la position 4 d'une banque
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je choisis le sonore « Spot »
		Et je clique sur « ↥ Monter »
		Et j'enregistre la fiche
		Alors la barre de progression a montré, au milieu de la fiche :
			| traitement                              | part |
			| Enregistrement de la liste des sonores… | 50 % |
			| Enregistrement de la liste des sonores… | 75 % |
		Et la barre de progression n'est plus là
		Et la fiche n'est plus grisée
		Et la fiche signale « Enregistrement impossible : disque plein »
		Et les sonores de la banque « Tubes » sont, dans l'ordre, « Café à minuit », « Matin clair », « Jingle », « Spot »

	Scénario: La fenêtre ne se ferme pas au milieu d'un enregistrement
		Étant donné la fenêtre demande à se fermer pendant que la liste d'une banque s'écrit
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je choisis le sonore « Matin clair »
		Et je clique sur « ↥ Monter »
		Et j'enregistre la fiche
		Alors la fenêtre de l'interface est ouverte
		Et l'onglet « Banque : Jingles » est fermé
		Et les sonores de la banque « Jingles » sont, dans l'ordre, « Matin clair », « Café à minuit »

	Scénario: Des fichiers déposés entrent en base ensemble, et non un par un
		12 000 fichiers demandaient 24 000 requêtes.
		Étant donné les fichiers « …/a.ogg », « …/b.ogg », « …/c.ogg » du scénario
		Et la banque « Tubes », séquentielle, sans nom public, avec « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je dépose sur les sonores de la fiche « …/a.ogg », « …/b.ogg », « …/c.ogg »
		Et l'indexation enregistre le fichier « …/b.ogg »
		Et je compte les requêtes qui cherchent ou créent des sonores par leur fichier
		Et j'enregistre la fiche
		Alors 2 requêtes ont cherché ou créé des sonores par leur fichier
		Et les sonores de la banque « Tubes » sont, dans l'ordre, « Spot », le fichier « …/a.ogg », le fichier « …/b.ogg », le fichier « …/c.ogg »

	Scénario: Des fichiers déposés qui entrent en base en plusieurs fois gardent leur ordre
		Étant donné les fichiers « …/a.ogg », « …/b.ogg », « …/c.ogg » du scénario
		Et la banque « Tubes », séquentielle, sans nom public, avec « Spot »
		Et la liste d'une banque s'écrit par 1 sonore à la fois, en 0,1 seconde
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je dépose sur les sonores de la fiche « …/a.ogg », « …/b.ogg », « …/c.ogg »
		Et j'enregistre la fiche
		Alors les sonores de la banque « Tubes » sont, dans l'ordre, « Spot », le fichier « …/a.ogg », le fichier « …/b.ogg », le fichier « …/c.ogg »

	# ─── Nouvelle banque ───────────────────────────────────────

	Scénario: Une nouvelle banque se crée depuis la liste des banques
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors l'onglet ouvert est « Nouvelle banque »
		Et la fiche montre le nom interne «  », le nom public «  », le mode « ordre descendant du tableau des sonores », le masquage « hérité du sonore » et « ne pas répéter » décoché
		Quand je saisis le nom interne « Habillage »
		Et j'ajoute le répertoire « /srv/habillage/ »
		Et j'enregistre la fiche
		Alors la banque « Habillage » est en base : sans nom public, séquentielle, masquage « hérité du sonore », sans « ne pas répéter »
		Et les répertoires de la banque « Habillage » sont « /srv/habillage » en base
		Et la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Quand j'ouvre l'onglet « Banques »
		Alors la liste montre :
			| ⚠️ | Nom       | Nom public  | Mode         | Ne pas répéter | Répertoire         |
			| ⚠️ | Habillage |             | ordre descendant du tableau des sonores | non            | /srv/habillage     |
			|    | Jingles   | Radio Thune | ordre descendant du tableau des sonores | oui            | /srv/jingles/hiver |
		Quand j'ouvre la ligne « Habillage »
		Alors l'onglet ouvert est « Banque : Habillage »
		Et la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Banque : Habillage », « Incidents »

	# ─── Répertoires ───────────────────────────────────────────

	Scénario: Une banque a plusieurs répertoires, qui s'ajoutent et se retirent
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute le répertoire « /srv/jingles/automne »
		Et j'ajoute le répertoire « /srv/jingles/printemps »
		Et j'ajoute le répertoire « /srv/jingles/automne »
		Et je retire le répertoire « /srv/jingles/hiver »
		Alors la fiche montre les répertoires « /srv/jingles/automne », « /srv/jingles/printemps »
		Quand j'enregistre la fiche
		Alors les répertoires de la banque « Jingles » sont « /srv/jingles/automne », « /srv/jingles/printemps » en base

	Scénario: Les répertoires sont rangés dans l'ordre de leurs caractères
		Étant donné les répertoires « /srv/jingles/printemps », « /srv/jingles/automne » de la banque « Jingles »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors la fiche montre les répertoires « /srv/jingles/automne », « /srv/jingles/hiver », « /srv/jingles/printemps »
		Quand j'ajoute le répertoire « /srv/jingles/bis »
		Alors la fiche montre les répertoires « /srv/jingles/automne », « /srv/jingles/bis », « /srv/jingles/hiver », « /srv/jingles/printemps »

	Scénario: Un répertoire déjà présent n'est pas ajouté de nouveau
		Étant donné les dossiers « …/jingles/automne » du scénario
		Et les répertoires « …/jingles/automne » de la banque « Jingles »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute le répertoire « /srv/jingles/hiver/ »
		Et je dépose sur les répertoires de la fiche « …/jingles/automne »
		Alors la fiche montre les répertoires « /srv/jingles/hiver », « …/jingles/automne »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Renoncer au choix d'un répertoire ne change rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je renonce à choisir un répertoire
		Alors la fiche montre les répertoires « /srv/jingles/hiver »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	# ─── Sonores ───────────────────────────────────────────────

	Scénario: Les sonores se réordonnent, et l'ordre part en base
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je choisis le sonore « Café à minuit »
		Et je clique sur « ↧ Descendre »
		Et je clique sur « ↧ Descendre »
		Et je choisis le sonore « Matin clair »
		Et je clique sur « ↥ Monter »
		Alors la fiche montre les sonores « Aube – Matin clair », « Jingle », « Les Gaufres – Café à minuit »
		Quand j'enregistre la fiche
		Alors les sonores de la banque « Tubes » sont, dans l'ordre, « Matin clair », « Jingle », « Café à minuit »

	Plan du scénario: Enregistrer une banque n'écrit que les sonores ajoutés, retirés ou déplacés
		https://github.com/dascritch/machincast/issues/780 : toute la liste était effacée, puis réécrite une ligne à la fois ;
		déplacer un seul sonore parmi 50 000 s'enregistrait en 3 secondes.
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je note les lignes des sonores de la banque « Tubes » en base
		Et je choisis le sonore « <sonore> »
		Et je clique sur « <bouton> »
		Et je compte les écritures dans les listes de sonores des banques
		Et j'enregistre la fiche
		Alors les sonores de la banque « Tubes » sont, dans l'ordre, <ordre>
		Et les lignes réécrites de la banque « Tubes » sont celles de <réécrits>
		Et 2 requêtes ont écrit dans les listes de sonores des banques

		Exemples:
			| sonore        | bouton              | ordre                                                   | réécrits                         |
			| Jingle        | ↥ Monter            | « Café à minuit », « Jingle », « Matin clair », « Spot » | « Jingle », « Matin clair »      |
			| Spot          | ➖ Retirer le sonore | « Café à minuit », « Matin clair », « Jingle »           | aucun sonore                     |
			| Café à minuit | ➖ Retirer le sonore | « Matin clair », « Jingle », « Spot »                    | « Jingle », « Matin clair », « Spot » |

	Scénario: Plusieurs sonores choisis montent et descendent ensemble, en gardant leur ordre
		# https://github.com/dascritch/machincast/issues/527 : « ↥ Monter » et « ↧ Descendre » bougent toutes les lignes
		# choisies, qui restent choisies ; un choix déjà au bord ne bouge plus de ce côté.
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je sélectionne les sonores « Aube – Matin clair », « Jingle » de la fiche
		Et je clique sur « ↥ Monter »
		Alors la fiche montre les sonores « Aube – Matin clair », « Jingle », « Les Gaufres – Café à minuit », « Spot »
		Et les boutons de ligne actifs de la fiche sont « ➖ Retirer le sonore », « ↧ Descendre »
		Quand je clique sur « ↧ Descendre »
		Et je clique sur « ↧ Descendre »
		Alors la fiche montre les sonores « Les Gaufres – Café à minuit », « Spot », « Aube – Matin clair », « Jingle »
		Et les boutons de ligne actifs de la fiche sont « ➖ Retirer le sonore », « ↥ Monter »
		Quand j'enregistre la fiche
		Alors les sonores de la banque « Tubes » sont, dans l'ordre, « Café à minuit », « Spot », « Matin clair », « Jingle »

	Scénario: « Enregistrer » a son texte en gras, sans liseré, même grisé
		https://github.com/dascritch/machincast/issues/996 : il ne change donc pas de taille en devenant actif.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors « Enregistrer » de la fiche est grisé, son texte en gras et en entier
		Quand je décoche « ne pas répéter »
		Alors « Enregistrer » de la fiche est actif, son texte en gras et en entier
		Et « Enregistrer » de la fiche a la taille qu'il a grisé

	Scénario: Les boutons d'une ligne ne servent qu'à une ligne choisie, et « ↥ Monter » et « ↧ Descendre » pas aux extrémités
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Café à minuit », « Matin clair », « Jingle »
		Et les répertoires « /srv/jingles/hiver », « /srv/habillage » de la banque « Tubes »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Alors les boutons de ligne actifs de la fiche sont aucun
		Quand je choisis le répertoire « /srv/habillage »
		Et je choisis le sonore « Café à minuit »
		Alors les boutons de ligne actifs de la fiche sont « ➖ Retirer le répertoire », « ➖ Retirer le sonore », « ↧ Descendre »
		Quand je choisis le sonore « Matin clair »
		Alors les boutons de ligne actifs de la fiche sont « ➖ Retirer le répertoire », « ➖ Retirer le sonore », « ↥ Monter », « ↧ Descendre »
		Quand je clique sur « ↧ Descendre »
		Alors les boutons de ligne actifs de la fiche sont « ➖ Retirer le répertoire », « ➖ Retirer le sonore », « ↥ Monter »
		Quand je clique sur « ➖ Retirer le répertoire »
		Et je clique sur « ➖ Retirer le répertoire »
		Et je réponds « ➖ Retirer quand même » à l'avertissement de réintégration
		Et je clique sur « ➖ Retirer le sonore »
		Alors la fiche montre les répertoires aucun
		Et la fiche montre les sonores « Les Gaufres – Café à minuit », « Jingle »
		Et les boutons de ligne actifs de la fiche sont « ➖ Retirer le sonore », « ↥ Monter »
		Quand j'ajoute les sonores « Spot »
		Alors les boutons de ligne actifs de la fiche sont « ➖ Retirer le sonore », « ↥ Monter », « ↧ Descendre »

	Scénario: Une ligne de sonore ne se dépose pas dans une autre
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors aucune ligne de sonore de la fiche n'accepte qu'on y dépose une autre

	Plan du scénario: Le glisser-déposer et les boutons pour réordonner ne servent que dans l'ordre du tableau
		Étant donné la banque « Tubes », <mode depart>, sans nom public, avec « Spot », « Jingle », « Café à minuit »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je choisis le sonore « Jingle »
		Alors les sonores de la fiche <verdict depart> se réordonner
		Et les répertoires et les sonores de la fiche acceptent les dépôts
		Quand je choisis le mode « <mode> »
		Alors les sonores de la fiche <verdict> se réordonner
		Et les répertoires et les sonores de la fiche acceptent les dépôts

		Exemples:
			| mode depart  | verdict depart | mode                                   | verdict        |
			| séquentielle | peuvent        | aléatoire                              | ne peuvent pas |
			| aléatoire    | ne peuvent pas | Ordre descendant du tableau des sonores | peuvent        |
			| aléatoire    | ne peuvent pas | Ordre ascendant du tableau des sonores  | peuvent        |
			| séquentielle | peuvent        | A→Z du nom de fichier                  | ne peuvent pas |
			| séquentielle | peuvent        | Z→A du nom de fichier                  | ne peuvent pas |

	Plan du scénario: Le mode d'une banque peut remonter le tableau de ses sonores, ou suivre l'ordre de leur nom de fichier
		https://github.com/dascritch/machincast/issues/454 : la rotation se prépare en nommant les fichiers ;
		https://github.com/dascritch/machincast/issues/535 : ou en remontant le tableau, du dernier sonore au premier.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Alors le choix du mode propose « Ordre descendant du tableau des sonores », « Ordre ascendant du tableau des sonores », « Aléatoire », « A→Z du nom de fichier », « Z→A du nom de fichier »
		Quand je choisis le mode « <mode> »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la banque « Jingles » est en base : nom public « Radio Thune », <mode>, masquage « hérité du sonore », avec « ne pas répéter »

		Exemples:
			| mode                                   |
			| Ordre ascendant du tableau des sonores |
			| A→Z du nom de fichier                  |
			| Z→A du nom de fichier                  |

	Scénario: Des sonores déjà en base s'ajoutent, y compris hors des répertoires de la banque
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute les sonores « Jingle », « Spot », « Café à minuit »
		Alors le choix a précisé « Un sonore qui est déjà dans la banque n'y est pas ajouté une seconde fois. »
		Et la fiche montre les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair », « Jingle », « Spot »
		Quand j'enregistre la fiche
		Alors les sonores de la banque « Jingles » sont, dans l'ordre, « Café à minuit », « Matin clair », « Jingle », « Spot »

	Scénario: Un sonore effacé de la base pendant son choix n'est pas ajouté
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute les sonores « Jingle », « Spot », en effaçant « Jingle » de la base pendant le choix
		Alors la fiche montre les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair », « Spot »

	Scénario: Un sonore effacé de la base pendant la modification n'est pas enregistré
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute les sonores « Jingle », « Spot »
		Et le sonore « Jingle » est effacé de la base
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les sonores de la banque « Jingles » sont, dans l'ordre, « Café à minuit », « Matin clair », « Spot »

	Scénario: Retirer un sonore placé hors des répertoires de la banque ne demande rien
		Étant donné les sonores :
			| artist | title         | type   | state  | duration | location                    |
			|        | Direct studio | stream | active |          | https://flux.exemple/direct |
		Et la banque « Tubes », aléatoire, sans nom public, avec « Spot », « Café à minuit », « Direct studio »
		Et les répertoires « /srv/jingles/hiver », « /srv/pub » de la banque « Tubes »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je retire le sonore « Spot »
		Et je retire le sonore « Direct studio »
		Alors aucune question n'a été posée
		Quand j'enregistre la fiche
		Alors les sonores de la banque « Tubes » sont, dans l'ordre, « Café à minuit »

	Plan du scénario: Retirer un sonore issu d'un répertoire de la banque prévient qu'il sera réintégré
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je réponds « <reponse> » à l'avertissement de réintégration
		Et je retire le sonore « Café à minuit »
		Alors l'avertissement de réintégration nomme « Les Gaufres – Café à minuit », le répertoire « /srv/jingles/hiver » et la prochaine indexation
		Et la fiche montre les sonores <sonores>
		Et le navigateur de fichiers a ouvert <dossier>

		Exemples:
			| reponse              | sonores                                                 | dossier                |
			| ➖ Retirer quand même | « Aube – Matin clair »                                  | aucun dossier          |
			| Ouvrir le dossier    | « Les Gaufres – Café à minuit », « Aube – Matin clair » | « /srv/jingles/hiver » |
			| Annuler le retrait   | « Les Gaufres – Café à minuit », « Aube – Matin clair » | aucun dossier          |

	Scénario: L'avertissement vaut aussi pour un sonore d'un sous-répertoire, et pour un répertoire pas encore enregistré
		Étant donné les sonores :
			| artist | title | type | state  | duration | location                             |
			|        | Neige | file | active | 12       | /srv/jingles/automne/neige/neige.ogg |
		Et la banque « Tubes », aléatoire, sans nom public, avec « Neige »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et j'ajoute le répertoire « /srv/jingles/automne »
		Et je réponds « Ouvrir le dossier » à l'avertissement de réintégration
		Et je retire le sonore « Neige »
		Alors l'avertissement de réintégration nomme « Neige », le répertoire « /srv/jingles/automne » et la prochaine indexation
		Et le navigateur de fichiers a ouvert « /srv/jingles/automne/neige »

	Scénario: Le retrait d'un sonore part en base à l'enregistrement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je réponds « ➖ Retirer quand même » à l'avertissement de réintégration
		Et je retire le sonore « Café à minuit »
		Et j'enregistre la fiche
		Alors les sonores de la banque « Jingles » sont, dans l'ordre, « Matin clair »
		Et le sonore « Café à minuit » est toujours en base

	Scénario: Les sonores qu'une indexation rattache pendant la modification sont gardés, en fin de liste
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je descends le sonore « Café à minuit »
		Et l'indexation rattache le sonore « Jingle » à la banque « Jingles »
		Et j'enregistre la fiche, puis je la rouvre
		Alors les sonores de la banque « Jingles » sont, dans l'ordre, « Matin clair », « Café à minuit », « Jingle »
		Et la fiche montre les sonores « Aube – Matin clair », « Les Gaufres – Café à minuit », « Jingle »

	Scénario: Un sonore ajouté à la fiche, et qu'une indexation rattache aussi pendant la modification, n'y est qu'une fois
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et j'ajoute les sonores « Jingle »
		Et l'indexation rattache le sonore « Jingle » à la banque « Jingles »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les sonores de la banque « Jingles » sont, dans l'ordre, « Café à minuit », « Matin clair », « Jingle »

	# ─── Dépôt depuis le navigateur de fichiers ────────────────

	Scénario: Des dossiers déposés sur les répertoires s'y ajoutent, et un fichier est ignoré
		Étant donné les dossiers « …/jingles/automne », « …/jingles/printemps » du scénario
		Et les fichiers « …/notes.txt » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les répertoires de la fiche « …/jingles/printemps/ », « …/notes.txt », « …/jingles/automne », « …/jingles/printemps »
		Alors le dépôt est accepté comme une copie
		Et la fiche montre les répertoires « /srv/jingles/hiver », « …/jingles/automne », « …/jingles/printemps »
		Et la fiche signale « Ignorés, ce ne sont pas des répertoires : notes.txt. »
		Quand j'enregistre la fiche, puis je la rouvre
		Et je dépose sur les répertoires de la fiche « …/jingles/automne/../printemps/ »
		Alors la fiche ne signale rien
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs
		Alors les répertoires de la banque « Jingles » sont « /srv/jingles/hiver », « …/jingles/automne », « …/jingles/printemps » en base

	Scénario: Des fichiers sonores déposés sur les sonores s'ajoutent, en base ou non, et le reste est ignoré
		Étant donné les dossiers « …/nouveaux », « …/album.flac » du scénario
		Et les fichiers « …/jingles/neige.flac », « …/notes.txt » du scénario
		Et le fichier de test « sain.mp3 » copié en « …/nouveaux/Gros titre.MP3 »
		Et les sonores :
			| artist | title | type | state  | duration | location             |
			|        | Neige | file | active | 12       | …/jingles/neige.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les sonores de la fiche « …/nouveaux/Gros titre.MP3 », « …/nouveaux/../jingles/neige.flac », « …/notes.txt », « …/nouveaux », « …/album.flac », « …/nouveaux/Gros titre.MP3 »
		Alors le dépôt est accepté comme une copie
		Et la fiche montre les sonores :
			| Sonore                      | Durée | État   | Emplacement                   |
			| Les Gaufres – Café à minuit | 3:34  | actif  | /srv/jingles/hiver/cafe.flac  |
			| Aube – Matin clair          | 3:20  | actif  | /srv/jingles/hiver/matin.flac |
			| Gros titre.MP3              |       | aperçu | …/nouveaux/Gros titre.MP3     |
			| Neige                       | 0:12  | actif  | …/jingles/neige.flac          |
		Et la fiche signale « Ignorés, ce ne sont pas des fichiers sonores : notes.txt, nouveaux, album.flac. Un dossier se dépose sur les répertoires indexés. »
		Et le fichier « …/nouveaux/Gros titre.MP3 » n'est pas en base
		Quand j'enregistre la fiche, puis je la rouvre
		Alors les sonores de la banque « Jingles » sont, dans l'ordre, « Café à minuit », « Matin clair », le fichier « …/nouveaux/Gros titre.MP3 », « Neige »
		Et le fichier « …/nouveaux/Gros titre.MP3 » est vérifié aussitôt, et devient actif
		Et les fichiers déposés sont intacts
		# La fiche ouverte montre le résultat, sans la rouvrir.
		Et la fiche montre les sonores :
			| Sonore                      | Durée | État  | Emplacement                   |
			| Les Gaufres – Café à minuit | 3:34  | actif | /srv/jingles/hiver/cafe.flac  |
			| Aube – Matin clair          | 3:20  | actif | /srv/jingles/hiver/matin.flac |
			| Gros titre.MP3              | 0:01  | actif | …/nouveaux/Gros titre.MP3     |
			| Neige                       | 0:12  | actif | …/jingles/neige.flac          |

	Scénario: Un fichier sonore déjà dans la fiche, déposé de nouveau, n'y est qu'une fois
		Étant donné les fichiers « …/jingles/neige.flac », « …/a.ogg », « …/b.ogg » du scénario
		Et les sonores :
			| artist | title | type | state  | duration | location             |
			|        | Neige | file | active | 12       | …/jingles/neige.flac |
		Et la banque « Tubes », aléatoire, sans nom public, avec « Neige »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je dépose sur les sonores de la fiche « …/jingles/neige.flac »
		Alors la fiche montre les sonores « Neige »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs
		Quand je dépose sur les sonores de la fiche « …/a.ogg », « …/b.ogg »
		Alors la fiche montre les sonores « Neige », « a.ogg », « b.ogg »
		Quand je dépose sur les sonores de la fiche « …/b.ogg », « …/a.ogg »
		Alors la fiche montre les sonores « Neige », « a.ogg », « b.ogg »
		Et la fiche ne signale rien

	Scénario: Les boutons de ligne suivent les sonores déposés
		Étant donné les fichiers « …/nouveau.ogg » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je choisis le sonore « Matin clair »
		Alors les boutons de ligne actifs de la fiche sont « ➖ Retirer le sonore », « ↥ Monter »
		Quand je dépose sur les sonores de la fiche « …/nouveau.ogg »
		Alors les boutons de ligne actifs de la fiche sont « ➖ Retirer le sonore », « ↥ Monter », « ↧ Descendre »

	Scénario: Un glisser abandonné avant le dépôt ne change rien
		Étant donné les dossiers « …/jingles/automne » du scénario
		Et les fichiers « …/nouveau.ogg » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je glisse sans les déposer sur les répertoires de la fiche « …/jingles/automne »
		Et je glisse sans les déposer sur les sonores de la fiche « …/nouveau.ogg »
		Alors la fiche montre les répertoires « /srv/jingles/hiver »
		Et la fiche montre les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair »
		Et la fiche ne signale rien
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: Un fichier déposé, enregistré par une indexation avant l'enregistrement de la fiche, est repris
		Étant donné les fichiers « …/nouveau.ogg » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les sonores de la fiche « …/nouveau.ogg »
		Et l'indexation enregistre le fichier « …/nouveau.ogg »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et les sonores de la banque « Jingles » sont, dans l'ordre, « Café à minuit », « Matin clair », le fichier « …/nouveau.ogg »

	Scénario: Un fichier déposé puis annulé n'entre pas en base
		Étant donné les fichiers « …/nouveau.ogg » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les sonores de la fiche « …/nouveau.ogg »
		Et j'annule les modifications de la fiche
		Alors la fiche montre les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair »
		Et le fichier « …/nouveau.ogg » n'est pas en base

	Plan du scénario: Un glisser qui ne propose pas la copie est refusé : la fiche ne déplace jamais un fichier
		Étant donné les dossiers « …/jingles/automne » du scénario
		Et les fichiers « …/nouveau.ogg » du scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les <liste> de la fiche « <chemin> », en ne proposant que le déplacement
		Alors le dépôt est refusé
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

		Exemples:
			| liste       | chemin             |
			| répertoires | …/jingles/automne  |
			| sonores     | …/nouveau.ogg      |

	Plan du scénario: Un glisser sans fichier local n'est pas pris par la fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je dépose sur les <liste> de la fiche <quoi>
		Alors le dépôt est refusé
		Et la fiche ne signale rien
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

		Exemples:
			| liste       | quoi                               |
			| répertoires | un texte                           |
			| sonores     | un texte                           |
			| répertoires | « https://exemple.org/hiver/ »     |
			| sonores     | « https://exemple.org/neige.flac » |

	# ─── Choix des sonores à ajouter ───────────────────────────

	Scénario: Le choix des sonores à ajouter se filtre, et en prend plusieurs à la fois
		Quand j'ouvre le choix des sonores
		Et je tape « srv/jingles » dans le filtre du choix des sonores
		Et je sélectionne toutes les lignes du choix des sonores
		Alors le choix des sonores donne « Matin clair », « Café à minuit »

	Scénario: Le choix des sonores les donne dans l'ordre de la liste, quel que soit l'ordre des clics
		Quand j'ouvre le choix des sonores
		Et je sélectionne les lignes « Spot », puis « Café à minuit » du choix des sonores
		Alors le choix des sonores donne « Café à minuit », « Spot »

	Scénario: Ouvrir une ligne du choix des sonores la choisit
		Quand j'ouvre le choix des sonores
		Et j'ouvre la ligne « Spot » du choix des sonores
		Alors le choix des sonores est validé
		Et le choix des sonores donne « Spot »

	Scénario: Le choix des sonores abandonné arrête la lecture de sa liste
		https://github.com/dascritch/machincast/issues/1005 : la liste se lit hors du fil de l'interface.

		Quand la base fait attendre les recherches
		Et j'ouvre le choix des sonores, sans attendre sa liste
		Alors la base a 1 recherche en cours
		Quand j'abandonne le choix des sonores
		Alors la base a 0 recherche en cours

	# ─── Filtre et tri des sonores (https://github.com/dascritch/machincast/issues/393) ───

	Scénario: Le filtre ne montre que les sonores dont une colonne contient le texte, sans majuscules ni accents
		Étant donné la banque « Habillages », aléatoire, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillages »
		Et je tape « CAFE » dans le filtre des sonores de la fiche
		Alors la fiche montre seulement les sonores « Les Gaufres – Café à minuit »
		Et la liste des sonores de la fiche a pour titre « Sonores : 1 affichés sur 4 »
		Quand je tape « jingles/hiver » dans le filtre des sonores de la fiche
		Alors la fiche montre seulement les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair »
		Quand je vide le filtre des sonores de la fiche
		Alors la fiche montre seulement les sonores « Les Gaufres – Café à minuit », « Aube – Matin clair », « Jingle », « Spot »
		Et la liste des sonores de la fiche a pour titre « Sonores »

	Scénario: Pendant un filtre, l'ordre d'une banque séquentielle ne se change pas
		Étant donné la banque « Tubes », séquentielle, sans nom public, avec « Spot », « Jingle », « Café à minuit »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Tubes »
		Et je choisis le sonore « Jingle »
		Et je tape « jingle » dans le filtre des sonores de la fiche
		Alors les sonores de la fiche ne peuvent pas se réordonner
		Quand je vide le filtre des sonores de la fiche
		Alors les sonores de la fiche peuvent se réordonner

	Scénario: Le filtre porte sur toute la banque, même les sonores pas encore lus
		Étant donné 30 sonores de 3:00 de plus dans la banque « Jingles »
		Et les fiches chargent leurs tableaux par 10 lignes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Jingles »
		Et je tape « grande/25.flac » dans le filtre des sonores de la fiche
		Alors la fiche montre seulement les sonores « 25.flac »

	Scénario: En mode aléatoire, les sonores se trient par colonne, la durée dans l'ordre des durées
		Étant donné la banque « Habillages », aléatoire, sans nom public, avec « Café à minuit », « Matin clair », « Jingle », « Spot »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillages »
		Et je clique sur le titre « Durée » des sonores de la fiche
		Alors la fiche montre les sonores « Jingle », « Spot », « Aube – Matin clair », « Les Gaufres – Café à minuit »
		Quand je clique sur le titre « Sonore » des sonores de la fiche
		Alors la fiche montre les sonores « Aube – Matin clair », « Jingle », « Les Gaufres – Café à minuit », « Spot »

	Scénario: En mode séquentiel, les sonores ne se trient pas, et passer en séquentiel rend l'ordre d'avant le tri
		Étant donné la banque « Habillages », aléatoire, sans nom public, avec « Spot », « Café à minuit », « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillages »
		Et je clique sur le titre « Sonore » des sonores de la fiche
		Alors la fiche montre les sonores « Jingle », « Les Gaufres – Café à minuit », « Spot »
		Quand je choisis le mode « Ordre descendant du tableau des sonores »
		Alors la fiche montre les sonores « Spot », « Les Gaufres – Café à minuit », « Jingle »
		Quand je clique sur le titre « Sonore » des sonores de la fiche
		Alors la fiche montre les sonores « Spot », « Les Gaufres – Café à minuit », « Jingle »
		Quand j'enregistre la fiche, puis je la rouvre
		Alors les sonores de la banque « Habillages » sont, dans l'ordre, « Spot », « Café à minuit », « Jingle »
