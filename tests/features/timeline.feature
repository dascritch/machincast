# language: fr
Fonctionnalité: Frise de la pré-écoute d'un fichier
	En tant que technicien radio,
	je veux voir dans la pré-écoute d'un fichier sa forme d'onde, ses silences, ses crossfades et la partie jouée à
	l'antenne,
	afin de vérifier ses réglages et ses enchaînements sans le passer à l'antenne.

	https://github.com/dascritch/machincast/issues/224. La frise remplace la barre de position de la pré-écoute d'un
	fichier. Elle s'étend sur toute la durée du fichier : sa forme d'onde, ses silences détectés (hachures pleines s'ils
	sont retirés à l'antenne, pâles s'ils y sont joués), ses crossfades (rampes posées sur la partie jouée) et la tête
	de lecture. La partie jouée suit la règle de la diffusion (https://github.com/dascritch/machincast/issues/146) : un
	côté sans silence détecté n'est pas rogné, et des silences qui ne laissent rien du sonore sont ignorés. Un crossfade non
	paramétré est celui des préférences, marqué « (défaut) ». La pré-écoute ne connaît pas la banque par laquelle
	passera le sonore : ses règles n'y figurent pas.

	Ces scénarios essaient la frise seule, sans base ni fichier ; ceux de preview.feature, dans la fenêtre.

	# ─── Partie jouée ──────────────────────────────────────────

	Plan du scénario: La partie jouée à l'antenne suit les silences retirés, comme la diffusion
		Étant donné un fichier de <duree> s, aux silences de <debut> au début et <fin> à la fin, <retires> à l'antenne, sans crossfade
		Alors la frise joue le fichier de <de> à <a> seconde

		Exemples:
			| duree | debut | fin   | retires | de  | a   |
			| 2     | 0,5 s | 0,5 s | retirés | 0,5 | 1,5 |
			| 2     | 0,5 s | 0,5 s | joués   | 0   | 2   |
			| 2     | 0,5 s | aucun | retirés | 0,5 | 2   |
			| 2     | aucun | aucun | retirés | 0   | 2   |
			| 2     | 1,2 s | 0,8 s | retirés | 0   | 2   |

	Scénario: Sous la frise, la partie jouée à l'antenne et sa durée
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, sans crossfade
		Alors la frise résume « Joué à l'antenne : 0:00,50 → 0:01,50 (0:01,00) »

	Scénario: Un fichier jamais audité le dit : ses silences n'ont pas été mesurés
		Étant donné un fichier de 2 s jamais audité, sans crossfade
		Alors la frise résume « Joué à l'antenne : 0:00,00 → 0:02,00 (0:02,00) · silences jamais mesurés »
		Et la frise ne montre aucune zone

	# ─── Zones ─────────────────────────────────────────────────

	Scénario: Des silences retirés et des crossfades : hachures pleines, et fondus placés autour des silences
		Par défaut, le fade-in se termine au début détecté, et le fade-out commence à la fin détectée
		(https://github.com/dascritch/machincast/issues/234) : la lecture s'étend dans les silences, sous les fondus.

		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Alors la frise montre les zones :
			| zone            | de   | à    | hachures | infobulle                                                                                               |
			| silence de début  | 0,00 | 0,50 | pleines  | Silence de début : 0,50 s, retiré à l'antenne                                                             |
			| fondu d'entrée  | 0,30 | 0,50 | aucune   | Crossfade de début : 0,20 s, se termine au début détecté, montée si le sonore précédent a un crossfade de fin |
			| fondu de sortie | 1,50 | 1,80 | aucune   | Crossfade de fin : 0,30 s, commence à la fin détectée                                                   |
			| silence de fin    | 1,50 | 2,00 | pleines  | Silence de fin : 0,50 s, retiré à l'antenne                                                               |

	Scénario: Des silences joués : hachures pâles, et fondus aux bouts du fichier
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, joués à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Alors la frise montre les zones :
			| zone            | de   | à    | hachures | infobulle                                                                  |
			| silence de début  | 0,00 | 0,50 | pâles    | Silence de début : 0,50 s, joué à l'antenne                                  |
			| fondu d'entrée  | 0,00 | 0,20 | aucune   | Crossfade de début : 0,20 s, montée si le sonore précédent a un crossfade de fin |
			| fondu de sortie | 1,70 | 2,00 | aucune   | Crossfade de fin : 0,30 s                                                  |
			| silence de fin    | 1,50 | 2,00 | pâles    | Silence de fin : 0,50 s, joué à l'antenne                                    |

	Scénario: Un crossfade non paramétré est celui des préférences, marqué « (défaut) »
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades non paramétrés, par défaut de 0,4 s au début et absent à la fin
		Alors la frise montre les zones :
			| zone           | de   | à    | hachures | infobulle                                                                                                         |
			| silence de début | 0,00 | 0,50 | pleines  | Silence de début : 0,50 s, retiré à l'antenne                                                                       |
			| fondu d'entrée | 0,10 | 0,50 | aucune   | Crossfade de début : 0,40 s (défaut), se termine au début détecté, montée si le sonore précédent a un crossfade de fin |
			| silence de fin   | 1,50 | 2,00 | pleines  | Silence de fin : 0,50 s, retiré à l'antenne                                                                         |

	Scénario: Hors des zones, l'infobulle donne l'instant du fichier sous la souris
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, sans crossfade
		Et la frise large de 400 points
		Alors l'infobulle de la frise à 200 points est « 0:01,00 »
		Et l'infobulle de la frise à 50 points est « Silence de début : 0,50 s, retiré à l'antenne »

	# ─── Repères et volume ─────────────────────────────────────

	Plan du scénario: « Début joué » va au début de la partie jouée, « Fin jouée » quelques secondes avant le fondu de sortie
		Étant donné un fichier de <duree> s, aux silences de 1 s au début et 2 s à la fin, retirés à l'antenne, aux crossfades de 0 s au début et 4 s à la fin
		Alors « Début joué » place la lecture à <debut> seconde, et « Fin jouée » à <fin> seconde

		Exemples:
			| duree | debut | fin |
			| 60    | 1     | 53  |
			| 8     | 1     | 1   |

	Plan du scénario: Écoutée comme à l'antenne, le volume suit les fondus de la partie jouée, placés autour des silences
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,4 s à la fin
		Alors à <position> seconde, le volume de l'écoute comme à l'antenne est de <volume> %

		Exemples:
			| position | volume |
			| 0,25     | 0      |
			| 0,3      | 0      |
			| 0,4      | 50     |
			| 0,5      | 100    |
			| 1        | 100    |
			| 1,7      | 50     |
			| 1,9      | 0      |
			| 1,95     | 0      |

	Plan du scénario: Écoutée comme à l'antenne, sans crossfade, le volume est plein dans la partie jouée, nul hors d'elle
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, sans crossfade
		Alors à <position> seconde, le volume de l'écoute comme à l'antenne est de <volume> %

		Exemples:
			| position | volume |
			| 0,25     | 0      |
			| 1        | 100    |
			| 1,8      | 0      |

	# ─── Souris et clavier ─────────────────────────────────────

	Scénario: Un clic sur la frise place la lecture là où il tombe
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, sans crossfade
		Et la frise large de 400 points
		Quand je clique sur la frise à 100 points
		Alors la frise a demandé la position 0,5 seconde

	Scénario: Glisser sur la frise ne place la lecture qu'au relâchement
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, sans crossfade
		Et la frise large de 400 points
		Quand j'appuie sur la frise à 100 points, puis glisse jusqu'à 300 points
		Alors la frise n'a demandé aucune position
		Et la tête de lecture de la frise est à 1,5 seconde
		Quand je relâche la frise
		Alors la frise a demandé la position 1,5 seconde

	Scénario: Au clavier, les flèches déplacent la lecture d'une seconde
		Étant donné un fichier de 60 s, aux silences de 1 s au début et 2 s à la fin, retirés à l'antenne, sans crossfade
		Et la tête de lecture de la frise à 10 secondes
		Quand je tape la flèche droite sur la frise
		Alors la frise a demandé la position 11 secondes
		Quand je tape la flèche gauche sur la frise
		Alors la frise a demandé la position 10 secondes

	# ─── Forme d'onde ──────────────────────────────────────────

	Scénario: La forme d'onde du fichier se calcule en tâche de fond, sans bloquer l'interface
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Alors l'interface a rendu la main avant la fin du calcul
		Et la forme d'onde est bientôt complète
		Et la forme d'onde est silencieuse de 0 à 0,45 seconde, et de 1,8 à 2 secondes
		Et la forme d'onde est sonore de 0,6 à 1,4 seconde, à mi-hauteur
		Et dessinée sur une frise de 400 points, la forme d'onde couvre chaque point de 0,6 à 1,4 seconde, sans trou

	Scénario: La forme d'onde trace les crêtes, et par-dessus le niveau moyen
		Le fichier de test est une sinusoïde : son niveau moyen (RMS) est sa crête divisée par la racine de 2
		(https://github.com/dascritch/machincast/issues/223).

		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors le niveau moyen de la forme d'onde est de 0,35 de 0,6 à 1,4 seconde, et nul de 0 à 0,45 seconde
		Et dessinée sur une frise de 400 points, le niveau moyen reste sous les crêtes, en chaque point
		Et la frise de cette forme d'onde dessine le niveau moyen par-dessus les crêtes, plus foncé

	Scénario: Une frise repeinte sans nouvelle mesure, même la tête déplacée, ne redessine pas la forme d'onde
		https://github.com/dascritch/machincast/issues/943 : la forme d'onde se dessine dans une image gardée, que
		chaque peinture ne fait que recopier ; seule une mesure de plus, ou une autre taille, la redessine.
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors dessinée, puis repeinte la tête déplacée, la forme d'onde n'est dessinée qu'une fois
		Et redessinée à une autre largeur, la forme d'onde est dessinée une fois de plus

	Scénario: Une relève rend la main au bout de son budget, même quand les mesures arrivent plus vite qu'elle ne les lit
		https://github.com/dascritch/machincast/issues/949 : sur un fichier de plus d'une heure, ou sans durée connue
		(une mesure toutes les 50 ms), le décodage poste des mesures aussi vite que l'interface les lit : la relève ne
		finissait jamais, et l'interface restait figée jusqu'à la fin du décodage.
		Étant donné une forme d'onde dont le décodage poste des mesures sans fin
		Quand la forme d'onde est relevée, avec un budget de 20 ms
		Alors la relève rend la main en moins d'une seconde, avec des mesures lues
		Et la relève suivante lit d'autres mesures

	Scénario: La forme d'onde se dessine dans un fil de travail : la peinture de la frise n'attend jamais son dessin
		https://github.com/dascritch/machincast/issues/949 : sur un fichier de plus d'une heure, le calcul des colonnes,
		de la teinte et le tracé figeaient l'interface ; la peinture ne fait plus que recopier l'image déjà dessinée.
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la frise dont le dessin de la forme d'onde est bloqué se peint tout de suite, et le dessin ne se fait pas dans le fil de l'interface
		Et le dessin débloqué arrive, et la frise le montre

	Scénario: Une mesure de plus ne redessine que le morceau de colonnes qu'elle touche, pour le même dessin
		https://github.com/dascritch/machincast/issues/943 : à chaque relève du calcul, la frise redessinait
		toute la forme d'onde, de plus en plus longue.
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la frise dessinée en deux fois, à la moitié des mesures puis à toutes, ne dessine la seconde fois que les colonnes nouvelles, comme une frise dessinée d'un coup

	Scénario: Un fichier sans durée connue la donne lui-même à sa forme d'onde, mesurée comme les autres, sans étirer la frise
		https://github.com/dascritch/machincast/issues/951 : sans durée donnée, la forme d'onde mesurait toutes les
		50 ms (72 000 mesures par heure) et la frise prenait pour largeur ce qui était déjà mesuré, donc s'étirait ;
		la durée se lit dans le fichier, avant de choisir le pas.
		Étant donné la forme d'onde du fichier de test « silences.flac », de durée inconnue, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la forme d'onde a lu la durée de 2 secondes dans le fichier, et a mesuré au pas que cette durée donne
		Et la frise de cette forme d'onde, sans durée donnée, garde la proportion de ce qui est mesuré : à la moitié des mesures, la moitié de sa largeur

	Scénario: Une forme d'onde en cours de calcul ne redessine sa frise que toutes les minutes de sonore mesurées
		https://github.com/dascritch/machincast/issues/953 : sur un sonore d'une heure, la frise ne se rafraîchit que
		60 fois environ pendant le calcul, pas à chaque mesure ; le premier dessin vient dès la première mesure, et le
		dernier à la fin du calcul.
		Alors la frise d'une forme d'onde de 3600 secondes en cours de calcul n'est redessinée qu'à chaque minute de sonore mesurée, et une dernière fois à la fin

	Scénario: Tant que la forme d'onde se calcule, un quadrillage tient la place de ce qui manque
		https://github.com/dascritch/machincast/issues/1010 : sans lui, la frise d'un sonore pas encore décodé se lisait
		comme celle d'un sonore de silence. Il recule au fil du calcul.

		Étant donné une forme d'onde de silence, de 10 secondes, en cours de calcul
		Alors le quadrillage de la frise la couvre de 0 à 400 points
		Et l'infobulle de cette frise à 200 points finit par « Forme d'onde en cours de calcul »
		Quand la moitié de la forme d'onde est mesurée
		Alors le quadrillage de la frise la couvre de 200 à 400 points
		Et l'infobulle de cette frise à 100 points est « 0:02,50 »
		Et l'infobulle de cette frise à 300 points finit par « Forme d'onde en cours de calcul »
		Quand toute la forme d'onde est mesurée, et son calcul fini
		Alors la frise n'a pas de quadrillage
		Et l'infobulle de cette frise à 300 points est « 0:07,50 »

	Scénario: Un calcul arrêté par une erreur ne laisse pas de quadrillage
		Étant donné la forme d'onde d'un fichier qui n'est pas un sonore, en cours de calcul
		Alors la forme d'onde est bientôt indisponible
		Et la frise n'a pas de quadrillage

	Plan du scénario: Une ligne de croix du quadrillage passe au milieu de la frise, là où la forme d'onde se centre
		Étant donné une forme d'onde de silence, de 10 secondes, en cours de calcul
		Alors sur une frise haute de <hauteur> points, la rangée de croix du milieu est à <milieu> points du haut

		Exemples:
			| hauteur | milieu |
			| 72      | 36     |
			| 101     | 50     |

	Plan du scénario: Le quadrillage se voit sur un thème <thème>, sans couvrir ce qui est dessus
		Étant donné une forme d'onde de silence, de 10 secondes, en cours de calcul
		Alors sur un fond <fond> et un texte <texte>, le quadrillage de la frise se distingue du fond, et ses croix de ses lignes

		Exemples:
			| thème  | fond    | texte   |
			| clair  | #ffffff | #232629 |
			| sombre | #141618 | #fcfcfc |

	Scénario: La tête de lecture au tout début de la frise reste visible, à l'intérieur du cadre
		https://github.com/dascritch/machincast/issues/955 : à 0 seconde, le cadre recouvrait la tête de lecture.
		Étant donné un fichier de 10 s jamais audité, sans crossfade
		Et la frise large de 400 points
		Et la tête de lecture de la frise à 0 secondes
		Alors la tête de lecture de la frise se voit, sur la ligne médiane, tout près du bord gauche

	Scénario: La tête de lecture mise en évidence, celle du sonore entrant d'un crossfade, est plus épaisse
		https://github.com/dascritch/machincast/issues/955 : le sonore entrant n'est lu que pendant le fondu, quelques
		secondes, et sa tête de lecture reste tout près du début : elle doit se voir d'un coup d'œil.
		Étant donné un fichier de 10 s jamais audité, sans crossfade
		Et la frise large de 400 points
		Et la tête de lecture de la frise à 5 secondes
		Alors la tête de lecture mise en évidence de la frise est plus épaisse que l'ordinaire


	Scénario: Une forme d'onde finie, déjà dessinée sur une frise, s'affiche aussitôt sur une autre frise de même taille
		https://github.com/dascritch/machincast/issues/957 : un sonore qui passe de « prochain » à « en cours » sur l'onglet
		Antenne changeait de frise, et son image était dessinée de nouveau, alors que l'autre frise l'avait déjà.
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la forme d'onde, dessinée sur une frise puis montrée sur une autre de même taille, n'est dessinée qu'une fois

	Scénario: Une forme d'onde finie, déjà dessinée sur une frise, s'étire sur une autre frise de moins de 10 points d'écart
		https://github.com/dascritch/machincast/issues/957 : les deux frises de l'onglet Antenne ne diffèrent parfois que d'un point (largeur de fenêtre impaire) : l'image est étirée, pas redessinée.
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la forme d'onde dessinée sur une frise de 400 points s'étire, sans nouveau dessin, sur une frise de 405 points
		Et la forme d'onde dessinée sur une frise de 400 points est redessinée sur une frise de 420 points

	Scénario: Un fichier illisible n'a pas de forme d'onde, et la frise le dit
		Étant donné la forme d'onde d'un fichier qui n'est pas un sonore, en cours de calcul
		Alors la forme d'onde est bientôt indisponible
		Et la frise de cette forme d'onde dit « Forme d'onde indisponible : » suivi de l'erreur de GStreamer

	Scénario: Hors de la lecture, la frise inactive garde les couleurs de sa forme d'onde, sans être grisée
		Étant donné la forme d'onde du fichier de test « silences.flac », de 2 secondes, en cours de calcul
		Et la forme d'onde est bientôt complète
		Alors la frise de cette forme d'onde se dessine pareil, active ou inactive

	Scénario: Une légende s'écrit au milieu de la frise, sur un fond qui la garde lisible
		Étant donné un fichier de 2 s, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, sans crossfade
		Et la frise large de 400 points
		Quand la frise a pour légende « reste 1:23:45 »
		Alors la légende de la frise est centrée, sur un fond qui l'entoure
