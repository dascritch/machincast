# language: fr
Fonctionnalité: La normalisation du niveau : chaque sonore porté à la sonie visée, sans dépasser le plafond de crête
	En tant que technicien d'antenne,
	je veux que le niveau sonore soit normalisé par le logiciel,
	afin que l'antenne reste homogène sans dépendre uniquement du compresseur matériel.

	https://github.com/dascritch/machincast/issues/43. La mesure, sonie intégrée EBU R128 et crête absolue, est celle de
	l'audit complet (https://github.com/dascritch/machincast/issues/642), dans la colonne properties du sonore ; le
	plugin répond son gain à Machin player (https://github.com/dascritch/machincast/issues/643). Ses réglages sont la
	section [plugins.loudness_normalization] de machincast.toml ; l'ajustement manuel d'un sonore est dans sa colonne
	properties, sous la clé « loudness_normalization ».

	# ─── La règle ──────────────────────────────────────────

	Plan du scénario: Le gain porte la sonie à la cible, plus l'ajustement manuel, sans que la crête dépasse le plafond
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Alors un sonore de sonie <sonie>, de crête <crête>, ajusté de <manuel> dB, reçoit un gain de <gain> dB

		Exemples:
			| sonie   | crête   | manuel | gain |
			| -17     | -3      | 0      | -6   |
			| -30     | -3      | 0      | 2    |
			| -20     | -2      | 4      | 1    |
			| -20     | -10     | 4      | 1    |
			| -40     | -20     | 0      | 17   |
			| inconnue | -10    | 3      | 3    |
			| inconnue | inconnue | 5     | 5    |
			| -23     | -5      | -2,5   | -2,5 |

	Plan du scénario: Au « maximum de dynamique », la crête de chaque sonore est portée au plafond, sans sonie visée
		https://github.com/dascritch/machincast/issues/677 : chaque sonore joue le plus fort possible sans que sa
		dynamique soit compressée ; l'ajustement manuel ne peut que le baisser.
		Étant donné les réglages : maximum de dynamique, plafond -1 dBFS
		Alors un sonore de sonie <sonie>, de crête <crête>, ajusté de <manuel> dB, reçoit un gain de <gain> dB

		Exemples:
			| sonie    | crête    | manuel | gain |
			| -17      | -3       | 0      | 2    |
			| -30      | -10      | 0      | 9    |
			| -10      | -0,5     | 0      | -0,5 |
			| -20      | -10      | 3      | 9    |
			| -20      | -10      | -2     | 7    |
			| inconnue | -6       | 0      | 5    |
			| inconnue | inconnue | 2      | 2    |

	Scénario: Au « maximum de dynamique », une banque qui a sa propre sonie visée la garde pour ses sonores
		Étant donné les réglages : maximum de dynamique, plafond -1 dBFS
		Alors dans une banque de sonie visée -16 LUFS, un sonore de sonie -20, de crête -10, reçoit un gain de 4 dB

	Plan du scénario: Des réglages invalides sont refusés
		Alors les réglages <réglages> sont refusés : « <raison> »

		Exemples:
			| réglages       | raison                                     |
			| cible -50      | target est une sonie en LUFS, de -40 à -5  |
			| cible « fort » | target est une sonie en LUFS, de -40 à -5  |
			| plafond 2      | ceiling est une crête en dBFS, de -12 à 0  |
			| mode « fort »  | mode est « loudness » ou « peak »          |

	# ─── Le plugin ─────────────────────────────────────────

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Quand le plugin de la normalisation du niveau s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                             |
			| Machin_player    | « player.sound_gain »                              |
			| Machin_indexer   | « indexer.sound_detailed »                         |
			| Machin_interface | « interface.sound_card », « interface.bank_card », « interface.plugin_window » |
			| Machin_webserver  | aucun point                                        |

	# ─── À l'antenne ───────────────────────────────────────

	Scénario: Machin player joue chaque sonore avec le gain du plugin
		Étant donné l'horloge du binaire au « 2026-10-14 20:00:00 »
		Et le fil musical permanent « Continue », avec les sonores « a », « b »
		Et les propriétés du sonore « a » {"loudness": {"integrated": -17.0, "peak": -3.0}}
		Et les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin player
		Quand la diffusion démarre au plus vite
		Et la diffusion tourne 2 pas d'une seconde
		Alors la voie de « a » joue avec un gain de -6 dB
		Et la voie de « b », pas encore mesuré, joue avec un gain de 0 dB

	Scénario: Des réglages refusés laissent Machin player jouer les sonores tels quels
		Étant donné les réglages : cible -50 LUFS, plafond -1 dBFS
		Quand le plugin de la normalisation du niveau s'enregistre dans « Machin_player »
		Alors le journal dit « loudness_normalization : réglages refusés, aucun gain appliqué : target est une sonie en LUFS, de -40 à -5 »
		Et le gain répondu pour un sonore de sonie -17 est nul

	Scénario: Un sonore fourni par une banque prend la cible et le plafond propres à la banque
		Étant donné l'horloge du binaire au « 2026-10-14 20:00:00 »
		Et le fil musical permanent « Continue », avec la banque séquentielle « Pubs » des sonores « a »
		Et les propriétés du sonore « a » {"loudness": {"integrated": -20.0, "peak": -10.0}}
		Et les propriétés de la banque « Pubs » {"loudness_normalization": {"target": -16.0}}
		Et les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin player
		Quand la diffusion démarre au plus vite
		Et la diffusion tourne 1 pas d'une seconde
		Alors la voie de « a » joue avec un gain de 4 dB

	# ─── Machin indexer ────────────────────────────────────

	Scénario: Après une mise à jour du fichier, un ajustement manuel qui ferait saturer est ramené, et le log le dit
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « nouveau.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -2.0}, "loudness_normalization": {"gain": 6.0}}
		Et le plugin de la normalisation du niveau, chargé dans Machin indexer
		Quand l'audit complet de Machin indexer le mesure
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -2.0}, "loudness_normalization": {"gain": 4.0}, "applied_gain": 1.0}
		Et le log a l'incident « niveau ajusté » : « « nouveau.flac » : sa crête de −2,0 dBFS dépasserait le plafond de −1,0 dBFS avec un gain de +3,0 dB : ajustement manuel ramené de +6,0 à +4,0 dB »

	Scénario: Un ajustement manuel qui ne fait pas saturer reste tel quel, sans rien au log
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « calme.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 4.0}}
		Et le plugin de la normalisation du niveau, chargé dans Machin indexer
		Quand l'audit complet de Machin indexer le mesure
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 4.0}, "applied_gain": 1.0}
		Et le log n'a aucun incident

	Scénario: Le plafond le plus bas, celui du plugin ou d'une banque qui contient le sonore, borne l'ajustement manuel
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « nouveau.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 6.0}}
		Et la banque « Pubs », de propriétés {"loudness_normalization": {"ceiling": -6.0}}, qui contient ce sonore
		Et le plugin de la normalisation du niveau, chargé dans Machin indexer
		Quand l'audit complet de Machin indexer le mesure
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 6.0}, "applied_gain": 3.0}
		Et le log n'a aucun incident

	Scénario: Le plafond d'une banque fait ramener un ajustement qui ferait saturer
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « nouveau.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 8.0}}
		Et la banque « Pubs », de propriétés {"loudness_normalization": {"ceiling": -6.0}}, qui contient ce sonore
		Et le plugin de la normalisation du niveau, chargé dans Machin indexer
		Quand l'audit complet de Machin indexer le mesure
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 7.0}, "applied_gain": 4.0}
		Et le log a l'incident « niveau ajusté » : « « nouveau.flac » : sa crête de −10,0 dBFS dépasserait le plafond de −6,0 dBFS avec un gain de +5,0 dB : ajustement manuel ramené de +8,0 à +7,0 dB »

	Scénario: Le gain appliqué est rangé dans les propriétés du sonore, pour que le seuil des pics du cœur le suive
		https://github.com/dascritch/machincast/issues/823 : le seuil de pic, au-delà duquel un crossfade ne recouvre pas la
		dynamique d'un sonore, se compte après le gain (properties → applied_gain, en dB) ; le plugin le range avec les
		réglages du plugin, sans la cible ni le plafond propres à une banque. Sans gain, la clé n'y est pas.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « neuf.flac », de propriétés {"loudness": {"integrated": -30.0, "peak": -12.0}}
		Et le sonore « juste.flac », de propriétés {"loudness": {"integrated": -23.0, "peak": -12.0}}
		Et le plugin de la normalisation du niveau, chargé dans Machin indexer
		Quand l'audit complet de Machin indexer mesure « neuf.flac »
		Et l'audit complet de Machin indexer mesure « juste.flac »
		Alors les propriétés du sonore « neuf.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 7.0}
		Et les propriétés du sonore « juste.flac » sont {"loudness": {"integrated": -23.0, "peak": -12.0}}

	Scénario: Enregistrer les réglages du plugin recalcule le gain rangé de chaque sonore mesuré
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 7.0}
		Et le sonore « b.flac », de propriétés {"title": "pas mesuré"}
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors les propriétés du sonore « a.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 10.0}
		Et les propriétés du sonore « b.flac » sont {"title": "pas mesuré"}

	Scénario: Le gain rangé se met à jour par lots, et la fenêtre montre l'avancée, puis se ferme
		https://github.com/dascritch/machincast/issues/959 : sur un catalogue de plus de 10 000 sonores, l'enregistrement
		figeait l'interface ; la mise à jour se fait dans un fil de travail, par lots courts.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et 5 sonores mesurés de sonie -30 et de crête -12, « m1.flac » à « m5.flac »
		Et des lots de 2 sonores au plus
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors la barre de progression de la fenêtre, sous « Changements dans les paramètres des Sonores », est passée par 2, 4, 5 sur 5
		Et les propriétés du sonore « m5.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 10.0}
		Et la fenêtre s'est fermée

	Scénario: Un sonore dont le gain ne change pas n'est pas réécrit
		https://github.com/dascritch/machincast/issues/959 : seuls les sonores dont le gain change sont écrits, pas toute la base.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « change.flac », de propriétés {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 1.0}
		Et le sonore « reste.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -12.0}, "applied_gain": -3.0}
		Et je note la date de modification du sonore « reste.flac »
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Et je règle la sonie visée à -23 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors les propriétés du sonore « change.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 7.0}
		Et les propriétés du sonore « reste.flac » sont {"loudness": {"integrated": -20.0, "peak": -12.0}, "applied_gain": -3.0}
		Et la date de modification du sonore « reste.flac » n'a pas changé

	Scénario: Une base injoignable laisse la fenêtre ouverte avec le message, les réglages restant écrits
		https://github.com/dascritch/machincast/issues/959
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Et la base de données est injoignable pour la fenêtre
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre commence par « Les gains ne peuvent être mis à jour : »
		Et la fenêtre est restée ouverte, son bouton « Enregistrer » disponible
		Et sa section [plugins.loudness_normalization] est target -16.0, ceiling -2.0

	Scénario: Un sonore verrouillé par une autre transaction ne fait pas attendre l'enregistrement, les lots déjà faits restent
		https://github.com/dascritch/machincast/issues/959 : la mise à jour ne retient jamais un verrou plus longtemps que le
		délai donné, pour ne pas faire attendre l'antenne ; chaque lot s'écrit seul.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et 3 sonores mesurés de sonie -30 et de crête -12, « m1.flac » à « m3.flac »
		Et des lots de 2 sonores au plus
		Et un délai de verrou de 0,2 seconde
		Et une autre transaction qui tient le sonore « m3.flac »
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre commence par « Les gains ne peuvent être mis à jour : »
		Et les propriétés du sonore « m1.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 10.0}

	Scénario: « Enregistrer » est grisé tant que les réglages n'ont pas changé, et la barre d'état garde le rappel du redémarrage
		https://github.com/dascritch/machincast/issues/959
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin depuis la fenêtre principale
		Alors le bouton « Enregistrer » de la fenêtre est grisé
		Quand je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Alors le bouton « Enregistrer » de la fenêtre est disponible
		Quand j'enregistre les réglages du plugin
		Alors la fenêtre s'est fermée
		Et la barre d'état de la fenêtre principale dit « Enregistré. Relancez la diffusion et l'indexation pour qu'elles prennent ces réglages. »

	# ─── La fiche d'un sonore ──────────────────────────────

	Scénario: La fiche montre la mesure, l'ajustement manuel borné par le plafond, et le gain appliqué
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -2.0}, "loudness_normalization": {"gain": 1.5}}
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors elle montre « Sonie −20,0 LUFS, crête −2,0 dBFS »
		Et l'ajustement manuel est coché, son curseur à « +1,5 dB », au plus 4,0 dB
		Et elle montre « Gain appliqué : −1,5 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »

	Scénario: Un sonore pas encore mesuré le dit, et son ajustement n'est borné qu'à 20 dB
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {}
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors elle montre « Pas encore mesuré : l'audit complet de Machin indexer le mesure. »
		Et l'ajustement manuel est décoché, son curseur grisé à « +0,0 dB », au plus 20,0 dB

	Scénario: L'ajustement manuel s'enregistre dans les propriétés du sonore ; décoché, la clé du plugin en part
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -10.0}}
		Quand la section « Niveau » de ce sonore s'ouvre
		Et je coche l'ajustement manuel et règle son curseur à 2,5 dB
		Alors la fiche est modifiée
		Et elle montre « Gain appliqué : −0,5 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »
		Quand la section s'enregistre
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 2.5}, "applied_gain": -0.5}
		Quand je décoche l'ajustement manuel
		Alors elle montre « Gain appliqué : −3,0 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »
		Quand la section s'enregistre
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -10.0}, "applied_gain": -3.0}

	Scénario: Dans la fiche d'un sonore, l'encart « Niveau » est dépliable, sous l'encart « Fichier »
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -2.0}}
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fiche de ce sonore
		Alors l'encart « Niveau » est juste sous l'encart « Fichier », replié, et se déplie d'un clic sur son titre
		Et la section du plugin est cachée

	Scénario: La fiche d'un stream n'a pas d'encart « Niveau », comme pas d'encart « Fichier »
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le stream « Direct »
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fiche de ce sonore
		Alors l'encart « Niveau » est caché

	Scénario: La fiche d'un sonore montre aussi le gain dans chaque banque qui a ses propres réglages
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -10.0}}
		Et la banque « Pubs », de propriétés {"loudness_normalization": {"target": -16.0, "ceiling": -6.0}}, qui contient ce sonore
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors l'ajustement manuel est décoché, son curseur grisé à « +0,0 dB », au plus 0,0 dB
		Et elle montre « Gain appliqué : −3,0 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »
		Et elle montre « Dans la banque « Pubs » : Gain appliqué : +4,0 dB (automatique +4,0 dB, cible −16,0 LUFS, plafond −6,0 dBFS) »

	# ─── La fiche d'une banque ─────────────────────────────

	Scénario: Une banque suit les réglages du plugin, que ses curseurs grisés montrent
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque « Pubs », de propriétés {}
		Quand la section « Niveau » de cette banque s'ouvre
		Alors « Sonie visée propre à la banque » est décochée, son curseur grisé sur « −23,0 LUFS »
		Et « Plafond de crête propre à la banque » est décochée, son curseur grisé sur « −1,0 dBFS »

	Scénario: Dans la fiche d'une banque, l'encart « Niveau » est repliable, ouvert par défaut, et reste replié
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque « Pubs », de propriétés {}
		Quand la section « Niveau » de cette banque s'ouvre
		Alors son encart « Niveau » est déplié, et se replie d'un clic sur son titre
		Quand la section « Niveau » de cette banque s'ouvre
		Alors son encart « Niveau » est replié

	Scénario: Cocher et régler une sonie visée propre à la banque l'enregistre dans ses propriétés ; décochée, elle en part
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque « Pubs », de propriétés {}
		Quand la section « Niveau » de cette banque s'ouvre
		Et je coche « Sonie visée propre à la banque » et règle son curseur à -16 LUFS
		Alors la fiche est modifiée
		Quand la section de la banque s'enregistre
		Alors les propriétés de la banque sont {"loudness_normalization": {"target": -16.0}}
		Quand je décoche « Sonie visée propre à la banque »
		Et la section de la banque s'enregistre
		Alors les propriétés de la banque sont {}

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre règle la cible et le plafond, et les écrit dans machincast.toml
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Alors la sonie visée et le plafond sont des curseurs, à -23,0 LUFS et -1,0 dBFS
		Et la fenêtre est assez large pour lire ses textes
		Quand je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre dit « Enregistré. Relancez la diffusion et l'indexation pour qu'elles prennent ces réglages. »
		Et le fichier de configuration a gardé son commentaire et ses autres sections
		Et sa section [plugins.loudness_normalization] est target -16.0, ceiling -2.0
		Et la fiche d'un sonore de sonie -20 montre aussitôt un gain automatique de +4,0 dB

	Scénario: La fenêtre propose les préréglages UER/EBU R128 et « maximum de dynamique », et les écrit dans machincast.toml
		https://github.com/dascritch/machincast/issues/677 : un préréglage remplit les réglages ; un réglage qui s'en
		écarte est « Personnalisé ».
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Alors le préréglage est « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS », parmi « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS », « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée », « Personnalisé »
		Et la sonie visée est cochée, à -23,0 LUFS
		Quand je choisis le préréglage « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée »
		Alors la sonie visée est décochée, son curseur grisé
		Et la sonie visée et le plafond sont des curseurs, à -23,0 LUFS et -1,0 dBFS
		Quand j'enregistre les réglages du plugin
		Alors sa section [plugins.loudness_normalization] est mode "peak", ceiling -1.0
		Et la fiche d'un sonore de sonie -20 montre aussitôt un gain automatique de +29,0 dB
		Quand je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Alors le préréglage est « Personnalisé »
		Quand je choisis le préréglage « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS »
		Alors la sonie visée est cochée, à -23,0 LUFS
		Et la sonie visée et le plafond sont des curseurs, à -23,0 LUFS et -1,0 dBFS

	Scénario: Des réglages « maximum de dynamique » s'ouvrent sur leur préréglage
		Étant donné les réglages : maximum de dynamique, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin
		Alors le préréglage est « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée »
		Et la sonie visée est décochée, son curseur grisé
