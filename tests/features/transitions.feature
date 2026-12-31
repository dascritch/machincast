# language: fr
Fonctionnalité: L'onglet « Enchaînements » : voir et entendre un sonore en suivre un autre
	En tant que programmateur musical,
	je veux essayer l'enchaînement de deux sonores,
	afin d'avoir des transitions de qualité à l'antenne.

	https://github.com/dascritch/machincast/issues/1006, spec § 8.16. Les ports sont en mémoire : ni base, ni GStreamer. La
	place des deux sonores et leurs volumes sont vérifiés à part, sans écran (tests/interface/test_transition_rules.py).

	Contexte:
		Étant donné les crossfades par défaut de 2 secondes au début et de 3 secondes à la fin
		Et le fichier « Fin de bobine » de 60 secondes, son crossfade de fin de 4 secondes
		Et le fichier « Départ lancé » de 40 secondes, son crossfade de début de 1 seconde
		Et l'onglet Enchaînements ouvert

	Scénario: À l'ouverture, deux sons de référence s'enchaînent
		Alors le sortant est « Son à 400 Hz » et l'entrant « Son à 1000 Hz »
		Et l'onglet dit « Les deux sonores se superposent pendant 2,00 s. »
		Et l'écoute est offerte
		Et les pistes sont grises

	Scénario: Deux sonores choisis se superposent selon leurs fondus
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »
		Et les pistes montrent « 53 → 63 » secondes du sortant et « -6 → 4 » secondes de l'entrant

	Scénario: Un plugin qui teinte la forme d'onde teinte aussi les deux pistes
		https://github.com/dascritch/machincast/issues/1280
		Étant donné un plugin qui teinte en rouge sous 700 Hz, et en bleu au-dessus
		Quand les deux sonores sont permutés
		Alors la piste du sortant est bleue et celle de l'entrant rouge

	Scénario: Une teinte en échec laisse les pistes grises
		Étant donné un plugin dont la teinte échoue
		Quand les deux sonores sont permutés
		Alors les pistes sont grises

	Scénario: Le titre d'un sonore, sa fiche et son choix sont dans son bloc, et rien n'encombre les pistes
		https://github.com/dascritch/machincast/issues/1283
		Alors chaque bloc contient le titre du sonore, sa fiche, son choix et celui de ses réglages, puis ses commandes
		Et chaque piste ne montre que sa frise

	Scénario: Un sonore s'essaie avec ses réglages, ceux de chacune de ses banques, et ceux par défaut
		Étant donné que la banque « Jingles » impose à « Départ lancé » un crossfade de début de 3 secondes
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Alors l'entrant propose « Réglages du sonore », « Réglages de la banque « Jingles » », « Réglages par défaut »
		Quand les réglages « Réglages de la banque « Jingles » » de l'entrant sont choisis
		Alors l'onglet dit « Les deux sonores se superposent pendant 3,00 s. »
		Quand les réglages « Réglages par défaut » de l'entrant sont choisis
		Alors l'onglet dit « Les deux sonores se superposent pendant 2,00 s. »

	Scénario: Sans fondu, les deux sonores se jouent bout à bout, et l'onglet dit pourquoi
		Étant donné que la banque « Jingles » impose à « Départ lancé » un crossfade de début de 0 seconde
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « Réglages de la banque « Jingles » » de l'entrant sont choisis
		Alors l'onglet dit « bout à bout, à plein volume : le sonore entrant n'a pas de crossfade de début. »

	Scénario: Un fondu placé hors du fichier ne s'entend pas, et l'onglet le dit
		Le fondu d'entrée se termine au début détecté : sans silence avant lui, il tombe avant le fichier.

		Étant donné que « Départ lancé » se joue sans ses silences, et n'en a pas au début
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Alors l'onglet dit « le crossfade de début du sonore entrant tombe avant le début de sa lecture. »

	Scénario: Un stream ne s'enchaîne pas
		Étant donné le stream « Direct studio »
		Quand le sonore « Direct studio » est choisi pour le sortant
		Alors le sortant est « Son à 400 Hz » et l'entrant « Son à 1000 Hz »
		Et l'onglet dit « Seul un fichier dont la durée est connue s'essaie : pas un stream. »

	Scénario: Un choix abandonné ne change rien
		Quand le choix du sortant est abandonné
		Alors le sortant est « Son à 400 Hz » et l'entrant « Son à 1000 Hz »

	Scénario: Les deux sonores se permutent, avec leurs réglages
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et les réglages « Réglages par défaut » du sortant sont choisis
		Et les deux sonores sont permutés
		Alors le sortant est « Son à 1000 Hz » et l'entrant « Fin de bobine »
		Et l'entrant a les réglages « Réglages par défaut »

	Scénario: L'enchaînement s'écoute sur la sortie de pré-écoute, la tête de lecture commune aux deux pistes
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Et l'enchaînement est écouté
		Alors la sortie de pré-écoute joue un son de 10 secondes
		Et la fenêtre de pré-écoute a été priée de s'arrêter
		Quand la lecture en est à 7 secondes
		Alors les têtes de lecture sont à 60 secondes du sortant et à 1 seconde de l'entrant
		Quand l'écoute est arrêtée
		Alors les pistes n'ont plus de tête de lecture, et l'écoute est offerte

	Plan du scénario: La mixette montre le mélange que l'antenne fera
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Et l'enchaînement est écouté
		Et la lecture en est à <lecture> secondes
		Alors les faders sont à <sortant> % et <entrant> %, et le cross-fader à <cross> %
		Et une pilule dit « <fin> » à droite du sortant et « <début> » à gauche de l'entrant, hors de ce qui se joue

		Exemples:
			| lecture | sortant | entrant | cross | fin            | début             |
			| 1       | 100     | 0       | 0     | fin dans 6,0 s | début dans 5,0 s  |
			| 5       | 50      | 0       | 25    | fin dans 2,0 s | début dans 1,0 s  |
			| 6.5     | 12      | 50      | 69    | fin dans 0,5 s | débuté il y a 0,5 s |
			| 8       | 0       | 100     | 100   | fini           | débuté il y a 2,0 s |

	Scénario: Sans écoute, la mixette montre le début de l'enchaînement
		Alors les faders sont à 100 % et 0 %, et le cross-fader à 0 %
		Et les VU-mètres ne montrent rien

	Scénario: Les VU-mètres montrent chaque sonore et leur mélange pendant l'écoute, et rien ensuite
		Quand l'enchaînement est écouté
		Et la lecture en est à 2 secondes
		Alors les VU-mètres du sortant et du mélange montrent -21 dB, celui de l'entrant -60 dB
		Quand la lecture en est à 7 secondes
		Alors les VU-mètres de l'entrant et du mélange montrent -21 dB, celui du sortant -60 dB
		Quand l'écoute est arrêtée
		Alors les VU-mètres ne montrent rien

	Scénario: La mixette ne se touche pas
		Quand l'enchaînement est écouté
		Et le fader du sortant est cliqué
		Alors un message dit « Pas touche ! C'est moi qui fais le mix ! »
		Et les faders sont à 100 % et 0 %, et le cross-fader à 0 %
		Et la sortie de pré-écoute joue un son de 9 secondes

	Scénario: Un clic sur une piste écoute à partir de là
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Et la piste de l'entrant est cliquée à 1 seconde
		Alors les têtes de lecture sont à 60 secondes du sortant et à 1 seconde de l'entrant
		Et la sortie de pré-écoute joue un son de 3 secondes
		Quand la piste du sortant est cliquée à 55 secondes
		Alors les têtes de lecture sont à 55 secondes du sortant et à -4 secondes de l'entrant

	Plan du scénario: L'écoute commence de 2 à 5 secondes avant l'enchaînement, et finit de 2 à 5 secondes après
		Quand l'écoute est réglée à <avant> secondes avant et <après> secondes après
		Et l'enchaînement est écouté
		Alors la sortie de pré-écoute joue un son de <durée> secondes

		Exemples:
			| avant | après | durée |
			| 2     | 2     | 7     |
			| 5     | 4     | 12    |
			| 1     | 9     | 10    |

	Scénario: Un autre réglage arrête l'écoute, qui ne le suivrait pas
		Quand l'enchaînement est écouté
		Et la durée du fondu du sortant est réglée à 1 seconde
		Alors la lecture est arrêtée

	Scénario: Un fichier illisible le dit, et l'enchaînement ne s'écoute pas
		Étant donné que le fichier de « Fin de bobine » n'est plus sur le disque
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors l'onglet dit « Fin de bobine : »
		Et l'écoute n'est pas offerte

	Scénario: La base injoignable laisse les sonores en place
		Étant donné que la base ne répond plus
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors l'onglet dit « Sonore illisible : »
		Et le sortant est « Son à 400 Hz » et l'entrant « Son à 1000 Hz »

	Scénario: Revenir sur l'onglet relit les sonores
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le crossfade de fin de « Fin de bobine » passe à 1 seconde
		Et l'onglet est relu
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	Scénario: Les paramètres du service s'appliquent aussitôt
		Quand les crossfades par défaut passent à 1 seconde, et la pré-écoute à la sortie « casque »
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »
		Quand l'enchaînement est écouté
		Alors la sortie « casque » joue

	Scénario: L'écoute finit d'elle-même
		Quand l'enchaînement est écouté
		Et la lecture arrive au bout
		Alors les pistes n'ont plus de tête de lecture, et l'écoute est offerte

	Scénario: Une écoute qui échoue dit pourquoi
		Quand l'enchaînement est écouté
		Et la lecture échoue
		Alors l'onglet dit « Lecture impossible : carte son débranchée »
		Et l'écoute est offerte

	Scénario: Fermer l'onglet arrête l'écoute
		Quand l'enchaînement est écouté
		Et l'onglet est fermé
		Alors la lecture est arrêtée

	# ─── Régler ────────────────────────────────────────────────

	Scénario: Un réglage changé s'essaie aussitôt, sans rien enregistrer
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Et la durée du fondu de l'entrant est réglée à 3 secondes
		Alors l'onglet dit « Les deux sonores se superposent pendant 3,00 s. »
		Et rien n'est enregistré
		Quand les réglages enregistrés de l'entrant sont repris
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	Scénario: Un son de référence se règle comme un sonore
		Quand la durée du fondu de l'entrant est réglée à 1 seconde
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	Scénario: Le fondu décoché, les deux sonores se jouent bout à bout
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et le fondu de l'entrant est décoché
		Alors l'onglet dit « le sonore entrant n'a pas de crossfade de début. »

	Scénario: Un curseur de la frise se glisse
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le curseur du fondu du sortant est glissé à 54 secondes
		Alors le fondu du sortant va de 54 à 58 secondes
		Et rien n'est enregistré

	# ─── Le point de coupure (https://github.com/dascritch/machincast/issues/1283) ───

	Plan du scénario: La borne de la lecture se montre là où l'antenne coupe, le reste est voilé
		Étant donné que « Fin de bobine » a 1 seconde de silence au début et 5 secondes à la fin
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le fondu du sortant est <fondu>
		Et la lecture sans les silences du sortant est <silences>
		Et le fondu de l'entrant est décoché
		Alors la borne du sortant est à <fin> secondes
		Et le sortant se joue jusqu'à sa borne, et se voile après elle

		Exemples:
			| fondu    | silences | fin |
			| coché    | cochée   | 59  |
			| décoché  | cochée   | 55  |
			| coché    | décochée | 60  |

	Scénario: La borne du sortant se glisse, la lecture s'y coupe net, et le fondu finit avec elle
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors la borne du sortant est à 60 secondes
		Quand la borne du sortant est glissée à 57,25 secondes
		Alors la borne du sortant est à 57,25 secondes
		Et le sortant se joue sans ses silences
		Et le fondu du sortant va de 53,25 à 57,25 secondes
		Et l'onglet dit « Les deux sonores se superposent pendant »
		Et rien n'est enregistré

	Scénario: Le début de l'entrant se glisse de même
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Alors la borne de l'entrant est à 0 seconde
		Quand la borne de l'entrant est glissée à 1,5 seconde
		Alors la borne de l'entrant est à 1,5 seconde
		Et l'entrant se joue sans ses silences
		Et l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	Plan du scénario: La borne se montre toujours, et ne se glisse qu'avec les réglages du sonore
		Le début et la fin de la lecture n'appartiennent qu'au sonore : une banque ou les réglages par défaut n'en ont pas.

		Étant donné que la banque « Jingles » impose à « Départ lancé » un crossfade de début de 3 secondes
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « <réglages> » de l'entrant sont choisis
		Et la borne de l'entrant est glissée à 1,5 seconde
		Alors la borne de l'entrant est à <borne> seconde

		Exemples:
			| réglages                          | borne |
			| Réglages du sonore                | 1,5   |
			| Réglages de la banque « Jingles » | 0     |
			| Réglages par défaut               | 0     |

	Scénario: Un son de référence montre ses bornes, sans les laisser régler
		Quand la borne du sortant est glissée à 29 secondes
		Alors la borne du sortant est à 30 secondes

	Plan du scénario: Un bloc ne montre que les réglages qui valent pour ce qui est choisi
		https://github.com/dascritch/machincast/issues/1291

		Étant donné que la banque « Jingles » impose à « Départ lancé » un crossfade de début de 3 secondes
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « Réglages par défaut » de l'entrant sont choisis
		Et les réglages « <réglages> » de l'entrant sont choisis
		Alors le bloc de l'entrant ne montre que « <montrés> »

		Exemples:
			| réglages                          | montrés                                                                                                            |
			| Réglages du sonore                | Lecture, Fade, Auto, Point de fade, Position du fade, Durées de fade, Toujours jouer sans les silences en début et en fin |
			| Réglages de la banque « Jingles » | Fade, Durées de fade                                                                                               |
			| Réglages par défaut               | Fade, Durées de fade, Recul du fade                                                                                |

	Scénario: La borne glissée sur le silence que l'indexeur a détecté y coupe aussi
		Étant donné que « Fin de bobine » a 1 seconde de silence au début et 5 secondes à la fin
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la lecture sans les silences du sortant est décochée
		Et la borne du sortant est posée à 55 secondes
		Alors la borne du sortant est à 55 secondes
		Et le fondu du sortant va de 51 à 55 secondes

	Scénario: Le dernier curseur glissé l'emporte
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et le curseur du fondu du sortant est glissé à 52 secondes
		Alors la borne du sortant est à 56 secondes
		Quand la borne du sortant est glissée à 58 secondes
		Alors la borne du sortant est à 58 secondes
		Et le fondu du sortant va de 54 à 58 secondes

	Scénario: Changer « Lecture » coupe aussi, au centième de seconde
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la lecture du sortant est réglée à 2,35 secondes
		Alors la borne du sortant est à 57,65 secondes
		Et le sortant se joue sans ses silences

	Scénario: Décocher « sans les silences » rend tout le fichier, même après avoir déplacé la borne
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la borne du sortant est glissée à 57,25 secondes
		Et la lecture sans les silences du sortant est décochée
		Alors la borne du sortant est à 60 secondes
		Quand la lecture sans les silences du sortant est cochée
		Alors la borne du sortant est à 57,25 secondes

	Scénario: Une borne à laquelle on ne touche pas reste exacte
		Étant donné que l'indexeur a mesuré 2,347 secondes de silence à la fin de « Fin de bobine »
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la durée du fondu du sortant est réglée à 1 seconde
		Alors la borne du sortant est exactement à 58,653 secondes
		Quand les réglages du sortant sont enregistrés par « Enregistrer pour le sonore »
		Alors « Fin de bobine » a été enregistré avec « crossfade_end = 1,0 s »

	Scénario: Enregistrée, la borne reste où elle a été mise
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la borne du sortant est glissée à 57,25 secondes
		Et les réglages du sortant sont enregistrés par « Enregistrer pour le sonore »
		Alors la borne du sortant est à 57,25 secondes
		Et le fondu du sortant va de 53,25 à 57,25 secondes

	# ─── La position du fondu, et le fondu en auto ─────────────

	Plan du scénario: Le fondu se place par rapport à son point, que le sonore joue ses silences ou non
		Étant donné que « Fin de bobine » a 1 seconde de silence au début et 5 secondes à la fin
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la lecture sans les silences du sortant est <silences>
		Et la position du fondu du sortant est « <position> »
		Alors le fondu du sortant va de <début> à <fin> secondes
		Et la borne du sortant est à <fin> secondes

		Exemples:
			| silences | position                   | début | fin |
			| cochée   | commence                   | 55    | 59  |
			| cochée   | est en cours               | 53    | 57  |
			| cochée   | se termine                 | 51    | 55  |
			| décochée | commence                   | 55    | 59  |
			| décochée | est en cours               | 53    | 57  |
			| décochée | se termine                 | 51    | 55  |
			| décochée | Selon les réglages globaux | 56    | 60  |

	Scénario: Une position choisie reste, même si la borne se déplace
		Étant donné que « Fin de bobine » a 1 seconde de silence au début et 5 secondes à la fin
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la position du fondu du sortant est « commence »
		Et la borne du sortant est glissée à 57 secondes
		Alors la borne du sortant est à 57 secondes
		Et l'onglet dit « le crossfade de fin du sonore sortant tombe après la fin de sa lecture »

	Plan du scénario: Un fondu que le silence raccourcit le dit, et ce qui lui rendrait sa durée
		Par défaut, le fondu de sortie commence à la fin détectée : il se joue dans le silence, et n'y dure pas plus que lui.

		Étant donné que l'indexeur a mesuré <silence> secondes de silence à la fin de « Fin de bobine »
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors l'onglet dit « Le fade-out du sonore sortant n'a que <entendu> où se jouer : sa position « se termine », ou le recul des fades, lui en donnerait 4,00 s. »
		Quand la position du fondu du sortant est « se termine »
		Alors l'onglet ne parle plus de la place du fondu
		Et l'onglet dit « Les deux sonores se superposent pendant 2,00 s. »

		Exemples:
			| silence | entendu |
			| 0       | 0,00 s  |
			| 0,3     | 0,30 s  |

	Scénario: Un fondu en auto se place, et garde la durée de la banque ou des paramètres du service
		Quand le sonore « Départ lancé » est choisi pour le sortant
		Alors le fondu du sortant est en auto
		Quand le curseur du fondu du sortant est glissé à 35 secondes
		Alors le fondu du sortant va de 35 à 38 secondes
		Et le fondu du sortant est en auto
		Quand la position du fondu du sortant est « se termine »
		Alors le fondu du sortant va de 32 à 35 secondes
		Et le fondu du sortant est en auto

	Scénario: Changer la durée d'un fondu en auto le règle à la main, le remettre en auto la rend
		Quand le sonore « Départ lancé » est choisi pour le sortant
		Et la durée du fondu du sortant est réglée à 2 secondes
		Alors le fondu du sortant est réglé à la main, à 2,0 s
		Et le fondu du sortant va de 38 à 40 secondes
		Quand le fondu du sortant est remis en auto
		Alors le fondu du sortant est en auto
		Et le fondu du sortant va de 37 à 40 secondes

	# ─── Le recul des fondus (https://github.com/dascritch/machincast/issues/1287) ───

	Scénario: Le recul des fondus se règle avec les réglages par défaut, et s'essaie aussitôt
		Étant donné que l'indexeur a mesuré 0,3 secondes de silence à la fin de « Fin de bobine »
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et les réglages « Réglages par défaut » du sortant sont choisis
		Alors le recul du sortant est « jamais »
		Et le fondu du sortant va de 59,7 à 60 secondes
		Quand le recul du sortant passe à « toujours »
		Alors le fondu du sortant va de 57 à 60 secondes
		Et la borne du sortant est à 60 secondes
		Et rien n'est enregistré

	Scénario: Essayé d'un côté, le recul vaut aussi de l'autre, et s'oublie des deux
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et le recul du sortant passe à « toujours »
		Alors le recul de l'entrant est « toujours »
		Et les réglages enregistrés du sortant et de l'entrant peuvent se reprendre
		Quand les réglages enregistrés du sortant sont repris
		Alors le recul de l'entrant est « jamais »
		Et aucun réglage n'est à reprendre

	Scénario: Enregistré par défaut, le recul vaut pour les deux sonores, et la question le dit
		Étant donné que 812 fichiers ne règlent pas leur crossfade de début
		Quand le recul de l'entrant passe à « toujours »
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et confirmés
		Alors la question dit « Le recul des fades passe à « toujours », pour tous les sonores joués sans leurs silences. »
		Et les fondus reculent « toujours » par défaut
		Et le recul du sortant est « toujours »

	Scénario: Sans changer le recul, la question n'en parle pas
		Quand la durée du fondu de l'entrant est réglée à 1 seconde
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et confirmés
		Alors la question ne parle pas du recul, et n'a pas de blanc en trop

	Scénario: Avec les réglages par défaut, un essai ne garde ni le point ni la position propres au sonore
		Étant donné que « Fin de bobine » a 1 seconde de silence au début et 5 secondes à la fin
		Et la fiche de « Fin de bobine » place son fade-out « ends », à 7 secondes de la fin
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors le fondu du sortant va de 49 à 53 secondes
		Quand les réglages « Réglages par défaut » du sortant sont choisis
		Alors le fondu du sortant va de 55 à 58 secondes
		Quand la durée du fondu du sortant est réglée à 2 secondes
		Alors le fondu du sortant va de 55 à 57 secondes

	Scénario: Un pic qui raccourcit un fondu se dit
		Étant donné que l'indexeur a mesuré 0,3 secondes de silence à la fin de « Fin de bobine »
		Et un pic s'entend à 1,3 secondes de la fin de « Fin de bobine »
		Et les fondus reculent « toujours » par défaut
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors le fondu du sortant va de 58,7 à 60 secondes
		Et l'onglet dit « Un pic au-dessus du seuil de crête réduit le fade-out du sonore sortant à 1,30 s, au lieu de 4,00 s. »

	# ─── Les seuils des réglages globaux (https://github.com/dascritch/machincast/issues/1285) ───

	Plan du scénario: Avec les réglages par défaut, la piste montre les seuils sonores hors de la partie jouée
		Étant donné un seuil de crête de -10 dB et un seuil de silence de -40 dB
		Quand le sonore « Fin de bobine » est choisi pour <place>
		Et les réglages « Réglages par défaut » <piste> sont choisis
		Alors la piste <piste> montre le « Seuil de crête : -10 dB » à 0,316 de la pleine échelle
		Et la piste <piste> montre le « Seuil de silence : -40 dB » à 0,010 de la pleine échelle
		Et les barres <piste> ne se dessinent que <où>

		Exemples:
			| place      | piste       | où              |
			| le sortant | du sortant  | après sa fin    |
			| l'entrant  | de l'entrant | avant son début |

	Scénario: Le seuil de crête est à la hauteur où ce sonore l'atteint, après le gain qui le normalise
		Étant donné un seuil de crête de -10 dB et un seuil de silence de -40 dB
		Et « Fin de bobine » est joué à -6 dB par la normalisation du niveau
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et les réglages « Réglages par défaut » du sortant sont choisis
		Alors la piste du sortant montre le « Seuil de crête : -10 dB » à 0,631 de la pleine échelle
		Et la piste du sortant montre le « Seuil de silence : -40 dB » à 0,010 de la pleine échelle

	Scénario: Un seuil changé dans les paramètres du service se montre aussitôt
		Quand le seuil de crête passe à -20 dB, et le seuil de silence à -30 dB, dans les paramètres du service
		Alors la piste du sortant montre le « Seuil de crête : -20 dB » à 0,100 de la pleine échelle
		Et la piste du sortant montre le « Seuil de silence : -30 dB » à 0,032 de la pleine échelle

	Scénario: Les réglages du sonore ne montrent pas les seuils globaux
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors la piste du sortant ne montre aucun seuil

	Scénario: Un long nom de banque ou un long titre ne déplace pas les blocs
		https://github.com/dascritch/machincast/issues/1291

		Étant donné que la banque « Sélection de la rédaction pour les longues soirées d'hiver et les dimanches pluvieux » impose à « Départ lancé » un crossfade de début de 3 secondes
		Et « Départ lancé » s'appelle « Le train de nuit qui ne s'arrêtait dans aucune des gares de la ligne, version longue »
		Quand les blocs sont côte à côte
		Et le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « Réglages de la banque « Sélection de la rédaction pour les longues soirées d'hiver et les dimanches pluvieux » » de l'entrant sont choisis
		Alors les blocs restent côte à côte, de la même largeur
		Et le choix des réglages de l'entrant s'abrège, et donne son texte entier dans sa liste

	# ─── La fiche ──────────────────────────────────────────────

	Scénario: Chaque piste ouvre la fiche de son sonore
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Alors le bouton de la fiche du sortant est actif, et celui de l'entrant inactif
		Quand la fiche du sortant est demandée
		Alors la fiche de « Fin de bobine » s'ouvre

	Scénario: Seuls les curseurs de l'enchaînement se montrent
		Étant donné que « Départ lancé » a 1 seconde de silence au début et 2 secondes à la fin
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Alors les curseurs de l'entrant sont « fade_in, start »
		Et les curseurs du sortant sont « end, fade_out »

	Scénario: Relire l'onglet garde un réglage en cours
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la durée du fondu du sortant est réglée à 1 seconde
		Et l'onglet est relu
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	# ─── Enregistrer ───────────────────────────────────────────

	Scénario: Les réglages s'enregistrent pour le sonore, le côté de l'enchaînement seulement
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la durée du fondu du sortant est réglée à 2,5 secondes
		Et les réglages du sortant sont enregistrés par « Enregistrer pour le sonore »
		Alors « Fin de bobine » a été enregistré avec « crossfade_end = 2,5 s »
		Et le sortant a les réglages « Réglages du sonore »

	Plan du scénario: Les réglages s'enregistrent pour une banque, qui garde sa règle si elle en a une
		Étant donné que « Départ lancé » est dans la banque « Jingles », dont la règle est « <règle> » avec 1 seconde
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « Réglages de la banque « Jingles » » de l'entrant sont choisis
		Et la durée du fondu de l'entrant est réglée à 4 secondes
		Et les réglages de l'entrant sont enregistrés par « Enregistrer pour la banque », et confirmés
		Alors la question dit « <question> »
		Et la règle de la banque « Jingles » est « <ensuite> » avec 4 secondes
		Et l'entrant a les réglages « Réglages de la banque « Jingles » »

		Exemples:
			| règle   | ensuite | question                                                                    |
			| forced  | forced  | pour tous les sonores de la banque « Jingles », quels que soient les leurs ? |
			| default | default | Les autres gardent le leur, dont celui-ci.                                  |
			| sound   | default | Les autres gardent le leur, dont celui-ci.                                  |

	Scénario: Un enregistrement pour une banque se refuse
		Étant donné que « Départ lancé » est dans la banque « Jingles », dont la règle est « forced » avec 1 seconde
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « Réglages de la banque « Jingles » » de l'entrant sont choisis
		Et la durée du fondu de l'entrant est réglée à 4 secondes
		Et les réglages de l'entrant sont enregistrés par « Enregistrer pour la banque », et abandonnés
		Alors la règle de la banque « Jingles » est « forced » avec 1 seconde
		Et l'onglet dit « Les deux sonores se superposent pendant 3,00 s. »

	Scénario: Les réglages par défaut s'enregistrent en disant combien de sonores ils changent
		Étant donné que 812 fichiers ne règlent pas leur crossfade de début
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « Réglages par défaut » de l'entrant sont choisis
		Et la durée du fondu de l'entrant est réglée à 4 secondes
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et confirmés
		Alors la question dit « Régler le crossfade de début par défaut à 4,00 s ? »
		Et la question dit « Il vaut pour 812 sonores qui n'en règlent pas »
		Et le crossfade de début par défaut est de 4 secondes, et celui de fin de 3 secondes
		Et l'entrant a les réglages « Réglages par défaut »
		Et rien n'est enregistré pour un sonore

	Scénario: Un fondu décoché s'enregistre par défaut comme aucun crossfade
		Quand le fondu de l'entrant est décoché
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et confirmés
		Alors aucun crossfade de début n'est réglé par défaut

	Scénario: L'autre sonore prend aussitôt le nouveau réglage par défaut
		Quand la durée du fondu de l'entrant est réglée à 1 seconde
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et confirmés
		Et les deux sonores sont permutés
		Et les deux sonores sont permutés
		Alors l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	Scénario: Un enregistrement par défaut se refuse
		Quand la durée du fondu de l'entrant est réglée à 1 seconde
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et abandonnés
		Alors le crossfade de début par défaut est de 2 secondes, et celui de fin de 3 secondes

	Scénario: Un fichier de configuration qui ne s'écrit pas le dit, et garde les réglages
		Étant donné que le fichier de configuration ne s'écrit pas
		Quand la durée du fondu de l'entrant est réglée à 1 seconde
		Et les réglages de l'entrant sont enregistrés par « Enregistrer par défaut », et confirmés
		Alors l'onglet dit « Réglages non enregistrés : disque plein »
		Et l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »

	Plan du scénario: « Enregistrer » vaut pour ce qui est choisi, le dit, et attend qu'il y ait quelque chose à enregistrer
		https://github.com/dascritch/machincast/issues/1293

		Étant donné que la banque « Jingles » impose à « Départ lancé » un crossfade de début de 3 secondes
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et les réglages « <réglages> » de l'entrant sont choisis
		Alors l'entrant n'a rien à enregistrer par « <bouton> »
		Quand la durée du fondu de l'entrant est réglée à 4 secondes
		Alors l'entrant s'enregistre par « <bouton> »

		Exemples:
			| réglages                          | bouton                     |
			| Réglages du sonore                | Enregistrer pour le sonore |
			| Réglages de la banque « Jingles » | Enregistrer pour la banque |
			| Réglages par défaut               | Enregistrer par défaut     |

	Scénario: Un son de référence s'enregistre par défaut
		Alors l'entrant n'a rien à enregistrer par « Enregistrer par défaut »

	Scénario: Le recul essayé de l'autre côté ne s'enregistre pas pour un sonore
		Quand le sonore « Départ lancé » est choisi pour l'entrant
		Et le recul du sortant passe à « toujours »
		Alors le sortant s'enregistre par « Enregistrer par défaut »
		Et l'entrant n'a rien à enregistrer par « Enregistrer pour le sonore »

	Scénario: Un enregistrement que la base refuse le dit, et garde les réglages
		Quand le sonore « Fin de bobine » est choisi pour le sortant
		Et la durée du fondu du sortant est réglée à 1 seconde
		Et la base ne répond plus
		Et les réglages du sortant sont enregistrés par « Enregistrer pour le sonore »
		Alors l'onglet dit « Réglages non enregistrés : connexion perdue »
		Et l'onglet dit « Les deux sonores se superposent pendant 1,00 s. »
