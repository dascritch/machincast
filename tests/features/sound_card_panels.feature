# language: fr
Fonctionnalité: Encarts dépliables et vérification complète dans la fiche d'un sonore
	En tant que programmateur musical,
	je veux une fiche de sonore plus compacte, et vérifier un fichier en entier depuis elle,
	afin de voir l'essentiel d'un coup d'œil, et de contrôler un fichier douteux sans auditer toute la discothèque.

	https://github.com/dascritch/machincast/issues/190 et https://github.com/dascritch/machincast/issues/223, spec § 8.3.
	Les encarts « Métadonnées », « Diffusion », « Enchainement », « Relations » et « Fichier » sont repliés à la première
	ouverture d'une fiche ; un clic sur leur titre les déplie, et les fiches de sonore suivantes les déplient de même.
	« Derniers passages », sous les autres encarts, est déplié, et se replie de même
	(https://github.com/dascritch/machincast/issues/728).
	« Vérification complète », à côté de « Pré-écoute… », fait l'audit complet du fichier du sonore, en tâche de fond :
	le bouton attend la fin, puis une question propose de rafraîchir la fiche. Le décodage peut être retenu par le
	scénario, pour observer l'attente. Le fichier de test n'a pas de tags : l'audit complet efface le titre « Neige », que
	la fiche n'a pas marqué saisi à la main, et le sonore se nomme ensuite par son fichier. Un chemin qui commence par « …/ » est dans le répertoire temporaire du scénario.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et le fichier de test « sain.flac » copié en « …/jingles/neige.flac »
		Et les sonores :
			| artist | title  | type   | state  | duration | location                    |
			|        | Neige  | file   | active | 10       | …/jingles/neige.flac        |
			|        | Direct | stream | active |          | https://flux.exemple/direct |
		Et les événements :
			| name        | public_name | priority               | starts_at | ends_at | days |
			| Fil de jour |             | background_programming |           |         |      |
		Et la grille a un événement borné

	# ─── Encarts ───────────────────────────────────────────────

	Scénario: Les encarts secondaires d'un fichier sont repliés à l'ouverture de sa fiche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors les encarts repliés de la fiche sont « Métadonnées », « Fichier », « Diffusion », « Enchainement », « Relations »
		Et les encarts dépliés de la fiche sont « Sonore », « Derniers passages »
		Et l'encart « Fichier » a pour titre « Fichier », et cache la dernière vérification complète

	Scénario: Un clic sur le titre d'un encart le déplie, un autre le replie
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur le titre de l'encart « Fichier »
		Alors les encarts repliés de la fiche sont « Métadonnées », « Diffusion », « Enchainement », « Relations »
		Et l'encart « Fichier » a pour titre « Fichier », et montre la dernière vérification complète
		Et la fiche montre la dernière vérification complète « jamais »
		Quand je clique dans l'encart « Fichier », sous son titre
		Alors les encarts repliés de la fiche sont « Métadonnées », « Diffusion », « Enchainement », « Relations »
		Quand je clique sur le titre de l'encart « Fichier »
		Alors les encarts repliés de la fiche sont « Métadonnées », « Fichier », « Diffusion », « Enchainement », « Relations »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: La fiche d'un stream n'a ni « Fichier » ni « Enchainement », et replie les autres
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Direct »
		Alors les encarts repliés de la fiche sont « Métadonnées », « Diffusion », « Relations »
		Et les encarts dépliés de la fiche sont « Sonore », « Stream », « Derniers passages »

	Scénario: Les encarts dépliés sont retenus, et dépliés sur les fiches de sonore suivantes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur le titre de l'encart « Métadonnées »
		Et je clique sur le titre de l'encart « Enchainement »
		Et j'ouvre la fiche du sonore « Direct »
		Alors les encarts dépliés de la fiche sont « Sonore », « Stream », « Métadonnées », « Derniers passages »
		Quand je clique sur le titre de l'encart « Métadonnées »
		Et la fenêtre de l'interface se ferme, puis s'ouvre de nouveau
		Et j'ouvre la fiche du sonore « Neige »
		Alors les encarts dépliés de la fiche sont « Sonore », « Enchainement », « Derniers passages »

	Scénario: Les encarts sont sur deux colonnes, au-dessus des derniers passages, sur toute la largeur
		https://github.com/dascritch/machincast/issues/728 : à gauche, ce qu'est le sonore ; à droite, comment il passe à
		l'antenne.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la colonne de gauche de la fiche a les encarts « Sonore », « Métadonnées », « Fichier »
		Et la colonne de droite de la fiche a les encarts « Diffusion », « Enchainement », « Relations »
		Et l'encart « Derniers passages » est sous les deux colonnes, aussi large qu'elles
		Et les encarts de la fiche précédés d'un trait vertical sont « Diffusion », « Enchainement » et « Relations »

	Scénario: Les derniers passages se replient, et le restent sur les fiches de sonore suivantes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur le titre de l'encart « Derniers passages »
		Alors les encarts dépliés de la fiche sont « Sonore »
		Et l'encart « Derniers passages » replié est juste sous les deux colonnes
		Quand la fenêtre de l'interface se ferme, puis s'ouvre de nouveau
		Et j'ouvre la fiche du sonore « Direct »
		Alors les encarts dépliés de la fiche sont « Sonore », « Stream »

	# ─── Contenu des encarts (https://github.com/dascritch/machincast/issues/223) ─────

	Scénario: « Diffusion » donne l'artiste et le titre, la période de diffusion et le maximum de lectures, dans cet ordre
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors l'encart « Diffusion » a les champs « Artiste et titre », « Diffusion à partir du », « Diffusion jusqu'au », « Maximum de lectures »
		Et l'encart « Enchainement » a les champs « Toujours jouer sans les silences en début et en fin », « Début détecté », « Fin détectée », « Crossfade de début », « Crossfade de fin », « Seuil de crête propre », « Le fade-in, au début détecté », « Le fade-out, à la fin détectée », « Point propre du fade-in », « Point propre du fade-out »

	Scénario: Un crossfade se règle d'un curseur, de 0 à la durée maximale des préférences, à leur pas
		Étant donné les crossfades des préférences au dixième de seconde, jusqu'à 10 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors le crossfade de début de la fiche est un curseur horizontal de 0 à 10 secondes, au pas de 0,1 seconde
		Quand je coche le crossfade de début de la fiche, et pousse son curseur de 25 crans
		Alors le crossfade de début de la fiche montre « 2,5 s »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont actifs

	Scénario: Un crossfade enregistré plus long que la durée maximale allonge le curseur, sans être raboté
		Étant donné les crossfades des préférences au dixième de seconde, jusqu'à 10 secondes
		Et le sonore « Neige » a 15 secondes de crossfade de début en base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors le crossfade de début de la fiche montre « 15,0 s »
		Et les boutons « Enregistrer » et « Annuler » de la fiche sont inactifs

	Scénario: L'état montre toutes les possibilités, celles que l'interface ne pose pas grisées
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors l'état de la fiche propose :
			| état        | choix     |
			| aperçu      | grisé     |
			| programmé   | grisé     |
			| actif       | choisi    |
			| désactivé   | possible  |
			| expiré      | grisé     |
			| erroné      | grisé     |
			| non supporté| grisé     |
			| introuvable | grisé     |

	# ─── Frise (https://github.com/dascritch/machincast/issues/223) ─────

	Scénario: La fiche d'un fichier montre sa frise sur toute sa largeur, au-dessus des encarts
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la frise de la fiche est sur toute sa largeur, au-dessus des encarts
		Et la frise de la fiche dessine bientôt la forme d'onde de son fichier

	Scénario: La frise suit aussitôt les crossfades, les silences détectés et leur retrait, avant tout enregistrement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je coche le crossfade de fin de la fiche, et pousse son curseur de 12 crans
		Alors la frise de la fiche montre un crossfade de fin de 1,2 seconde
		Quand je coche le début détecté de la fiche, à 0,3 seconde
		Et je coche « Toujours jouer sans les silences en début et en fin » dans la fiche
		Alors la frise de la fiche montre un crossfade de fin de 1,2 seconde, un silence de 0,3 seconde au début, retiré à l'antenne
		Quand je décoche « Toujours jouer sans les silences en début et en fin » dans la fiche
		Alors la frise de la fiche montre les silences joués

	Scénario: La position du fade-in et du fade-out d'un sonore se règle dans sa fiche, part dans ses propriétés, et la frise la suit
		https://github.com/dascritch/machincast/issues/823 : sans choix, les positions sont celles des paramètres du service ;
		une banque n'a pas de position à elle.

		Étant donné le sonore « Neige » a 2 secondes de crossfade de début en base
		Et le sonore « Neige » est joué sans ses silences, dont le début détecté est de 3 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la fiche montre le fade-in « Selon les réglages globaux » et le fade-out « Selon les réglages globaux »
		Alors la frise de la fiche montre le fade-in de 1 à 3 s
		Quand je choisis le fade-in « commence » et le fade-out « se termine » de la fiche du sonore
		Alors la frise de la fiche montre le fade-in de 3 à 5 s
		Quand j'enregistre la fiche
		Alors le sonore « Neige » a en base les positions : fade-in « starts », fade-out « ends »
		Quand j'ouvre la fiche du sonore « Neige »
		Alors la fiche montre le fade-in « commence » et le fade-out « se termine »
		Quand je choisis le fade-in « Selon les réglages globaux » et le fade-out « Selon les réglages globaux » de la fiche du sonore
		Et j'enregistre la fiche
		Alors le sonore « Neige » n'a pas de position de fade en base

	Scénario: La frise de la fiche décale le fade-in avant le premier pic, et suit le seuil propre saisi
		https://github.com/dascritch/machincast/issues/823 : la crête de la deuxième seconde est à -3 dB, au-delà du seuil par
		défaut de -10 dB ; un seuil propre de 0 dB la permet.

		Étant donné le sonore « Neige » a 2 secondes de crossfade de début en base
		Et le sonore « Neige » a une crête de -3 dB à sa deuxième seconde
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la frise de la fiche montre le fade-in de 0 à 1 s
		Quand je fixe le seuil de crête propre de la fiche à 0
		Alors la frise de la fiche montre le fade-in de 0 à 2 s
		Quand je retire le seuil de crête propre de la fiche
		Alors la frise de la fiche montre le fade-in de 0 à 1 s

	Scénario: La fiche d'un stream n'a pas de frise
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Direct »
		Alors la fiche n'a pas de frise

	# ─── Vérification complète ─────────────────────────────────

	Scénario: La vérification complète attend sa fin, puis propose de rafraîchir la fiche
		Étant donné la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors le bouton « Vérification complète » de la fiche est actif
		Quand je clique sur « Vérification complète »
		Alors le bouton « Vérification… » de la fiche est inactif
		Et la fiche signale « Vérification complète en cours… »
		Quand la vérification complète se termine
		Alors la question après la vérification a dit « Vérification terminée : neige.flac, actif. Rafraîchir la fiche ? »
		Et le bouton « Vérification complète » de la fiche est actif
		Et la fiche ne signale rien
		Et la fiche montre une dernière vérification complète datée
		Et le sonore du fichier « …/jingles/neige.flac » a été vérifié en entier, ses silences mesurés

	Scénario: Un sonore déjà audité au même seuil, au fichier inchangé, n'est pas redécodé, et la question le dit
		https://github.com/dascritch/machincast/issues/206 : le titre « Neige » reste, puisque le fichier n'est pas relu.

		Étant donné le sonore « Neige » déjà audité au seuil de -40 dB, son fichier inchangé depuis
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et la vérification complète se termine
		Alors la question après la vérification a dit « Déjà audité au seuil de -40 dB, fichier inchangé : Neige, actif. Rafraîchir la fiche ? »

	Plan du scénario: Une vérification complète réussie rend jouable un sonore défectueux, même au fichier inchangé
		https://github.com/dascritch/machincast/issues/1018 : l'indexeur peut avoir écarté à tort un fichier
		sain, sur un disque réseau lent par exemple. Personne ne peut plus le remettre à « actif » à la main.

		Étant donné le sonore « Neige » déjà audité au seuil de -40 dB, son fichier inchangé depuis
		Et le sonore « Neige » écarté à l'état « <défaut> », sa diffusion commençant <début>
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et la vérification complète se termine
		Alors le sonore du fichier « …/jingles/neige.flac » est à l'état « <état> »

		Exemples:
			| défaut      | début             | état      |
			| corrupt     | sans date         | active    |
			| unsupported | sans date         | active    |
			| missing     | sans date         | active    |
			| corrupt     | dans une semaine  | scheduled |

	Scénario: Refuser de rafraîchir laisse la fiche telle quelle
		Étant donné la vérification complète retenue par le scénario
		Et le refus de rafraîchir la fiche après la vérification
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et la vérification complète se termine
		Alors la question après la vérification a dit « Vérification terminée : neige.flac, actif. Rafraîchir la fiche ? »
		Et la fiche montre la dernière vérification complète « jamais »
		Et la fiche ne signale rien
		Et le bouton « Vérification complète » de la fiche est actif
		Et le sonore du fichier « …/jingles/neige.flac » a été vérifié en entier, ses silences mesurés

	Scénario: Seule la fiche du sonore vérifié propose de se rafraîchir
		Étant donné la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et j'ouvre la fiche du sonore « Direct »
		Et la vérification complète se termine
		Alors la question après la vérification a dit « Vérification terminée : neige.flac, actif. Rafraîchir la fiche ? »
		Et la barre d'état annonce « Vérification terminée : neige.flac, actif. »

	Scénario: Une fiche fermée pendant la vérification ne pose pas de question
		Étant donné la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et je ferme l'onglet « Sonore : Neige »
		Et la vérification complète se termine
		Alors aucune question n'a été posée
		Et le sonore du fichier « …/jingles/neige.flac » a été vérifié en entier, ses silences mesurés

	Scénario: Fermer l'interface abandonne la vérification complète, et laisse le sonore tel quel
		https://github.com/dascritch/machincast/issues/1013

		Étant donné la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et la vérification complète a commencé
		Et je ferme la fenêtre de l'interface
		Alors la fenêtre s'est fermée en moins de 3 secondes
		Et le journal dit « interface fermée : vérification complète abandonnée, sonore laissé tel quel. »
		Et l'indexeur n'a laissé aucune transaction ouverte en base
		Et le sonore « Neige » n'a jamais été vérifié en entier

	Scénario: Un stream ne se vérifie pas
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Direct »
		Alors le bouton « Vérification complète » de la fiche est inactif

	# ─── Proposer l'analyse complète (https://github.com/dascritch/machincast/issues/388) ───
	# Un sonore jamais vérifié en entier le dit sous ses champs, et propose « Vérification complète ». Des valeurs que
	# l'indexeur remplit, saisies à la main (artiste, titre, métadonnées, durée, début et fin détectés), se rendent à
	# l'indexeur par « Revenir aux valeurs du fichier… » : après confirmation, elles ne sont plus marquées saisies, et la
	# vérification complète repasse sur le fichier, même déjà audité. Pendant la vérification, le bouton et les valeurs
	# qu'elle remplira le disent. Elle tourne même pendant une indexation.

	Scénario: Un sonore jamais vérifié en entier propose de le faire maintenant
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la fiche propose « Jamais vérifié en entier : ses silences ne sont pas mesurés. « Vérification complète » le fait maintenant. »
		Et le bouton « Revenir aux valeurs du fichier… » de la fiche est caché

	Scénario: Un sonore déjà vérifié en entier, sans saisie à la main, ne propose rien
		Étant donné le sonore « Neige » déjà audité au seuil de -40 dB, son fichier inchangé depuis
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la fiche ne propose rien

	Scénario: Pendant la vérification complète, le bouton et les valeurs qu'elle remplira le disent
		Étant donné la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Alors le bouton « Vérification… » de la fiche est inactif
		Et la fiche montre la dernière vérification complète « en cours… »
		Et l'artiste, le titre, la durée et le début et la fin détectés de la fiche disent « Vérification complète en cours : cette valeur sera mise à jour. »
		Et la fiche ne propose rien
		Quand la vérification complète se termine
		Alors l'artiste, le titre, la durée et le début et la fin détectés de la fiche ne disent plus rien de la vérification

	Scénario: Un sonore erroné, réparé avant sa date de début, redevient programmé à sa vérification complète
		https://github.com/dascritch/machincast/issues/962 : à l'heure de l'interface, sa diffusion n'a pas commencé.

		Étant donné le sonore « Neige » est erroné, et sa diffusion commence le « 2026-11-02 08:00 »
		Et la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et la vérification complète se termine
		Alors la question après la vérification a dit « Vérification terminée : neige.flac, programmé. Rafraîchir la fiche ? »

	Scénario: Des valeurs du fichier saisies à la main proposent d'y revenir, par une vérification complète
		Étant donné le sonore « Neige » déjà audité au seuil de -40 dB, son fichier inchangé depuis
		Et le titre et le début détecté du sonore « Neige » saisis à la main
		Et la vérification complète retenue par le scénario
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Alors la fiche propose « Saisis à la main : titre, début détecté. « Revenir aux valeurs du fichier… » les rend à l'analyse du fichier. »
		Et le bouton « Revenir aux valeurs du fichier… » de la fiche est actif
		Quand je clique sur « Revenir aux valeurs du fichier… »
		Alors la question d'action a dit « Revenir aux valeurs du fichier » : « Ces valeurs, saisies à la main, seront remplacées par ce que la vérification complète trouvera dans le fichier : titre, début détecté. »
		Et le bouton « Vérification… » de la fiche est inactif
		Quand la vérification complète se termine
		Alors la question suivante, après la vérification, a dit « Vérification terminée : neige.flac, actif. Rafraîchir la fiche ? »
		Et le sonore « neige.flac » n'a plus de champ saisi à la main, et son fichier a été relu

	Scénario: Revenir aux valeurs du fichier, refusé, ne change rien
		Étant donné le titre et le début détecté du sonore « Neige » saisis à la main
		Et le refus des actions demandées
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Revenir aux valeurs du fichier… »
		Alors le bouton « Vérification complète » de la fiche est actif
		Et le sonore « Neige » a toujours le titre et le début détecté saisis à la main

	Scénario: Une fiche modifiée ne revient pas aux valeurs du fichier avant d'être enregistrée ou annulée
		Étant donné le titre et le début détecté du sonore « Neige » saisis à la main
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je saisis l'artiste « Anonyme »
		Alors le bouton « Revenir aux valeurs du fichier… » de la fiche est inactif, avec l'infobulle « Enregistrer ou annuler d'abord les modifications de la fiche. »

	Scénario: La vérification complète tourne même pendant une indexation
		Étant donné une indexation rapide et un audit complet en cours, qui tiennent leur verrou sur la base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Neige »
		Et je clique sur « Vérification complète »
		Et la vérification complète se termine
		Alors la question après la vérification a dit « Vérification terminée : neige.flac, actif. Rafraîchir la fiche ? »
