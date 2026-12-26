# language: fr
Fonctionnalité: La normalisation du niveau : chaque sonore porté à la sonie visée, sans dépasser le plafond de crête
	En tant que technicien d'antenne,
	je veux que le niveau sonore soit normalisé par le logiciel,
	afin que l'antenne reste homogène sans dépendre uniquement du compresseur matériel.

	https://github.com/dascritch/machincast/issues/43. La mesure, sonie intégrée EBU R128 et crête absolue, est celle de
	l'audit complet (https://github.com/dascritch/machincast/issues/642), dans la colonne properties du sonore ; le
	plugin répond son gain à Machin player (https://github.com/dascritch/machincast/issues/643). Ses réglages sont la
	section [plugins.loudness_normalization] de machincast.toml ; l'ajustement manuel d'un sonore est dans sa colonne
	properties, sous la clé « loudness_normalization ». La règle, les fiches et la fenêtre se vérifient dans
	level_rules.feature, et la base dans tests/contrat.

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

	Scénario: Enregistrer les réglages du plugin recalcule le gain rangé de chaque sonore mesuré
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 7.0}
		Et le sonore « b.flac », de propriétés {"title": "pas mesuré"}
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin chargé
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors les propriétés du sonore « a.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 10.0}
		Et les propriétés du sonore « b.flac » sont {"title": "pas mesuré"}

	Scénario: Un sonore verrouillé par une autre transaction ne fait pas attendre l'enregistrement, les lots déjà faits restent
		https://github.com/dascritch/machincast/issues/959 : la mise à jour ne retient jamais un verrou plus longtemps que le
		délai donné, pour ne pas faire attendre l'antenne ; chaque lot s'écrit seul.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et 3 sonores mesurés de sonie -30 et de crête -12, « m1.flac » à « m3.flac »
		Et des lots de 2 sonores au plus
		Et un délai de verrou de 0,2 seconde
		Et une autre transaction qui tient le sonore « m3.flac »
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin chargé
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre commence par « Les gains ne peuvent être mis à jour : »
		Et les propriétés du sonore « m1.flac » sont {"loudness": {"integrated": -30.0, "peak": -12.0}, "applied_gain": 10.0}

	# ─── La fiche d'un sonore ──────────────────────────────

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

	Scénario: L'ajustement manuel s'enregistre avec la fiche du sonore
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore « a.flac », de propriétés {"loudness": {"integrated": -20.0, "peak": -10.0}}
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fiche de ce sonore
		Et je coche l'ajustement manuel et règle son curseur à 2,5 dB
		Et j'enregistre la fiche
		Alors ses propriétés sont {"loudness": {"integrated": -20.0, "peak": -10.0}, "loudness_normalization": {"gain": 2.5}, "applied_gain": -0.5}

	# ─── La fiche d'une banque ─────────────────────────────

	Scénario: La sonie visée propre à une banque se retire avec sa fiche
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque « Pubs », de propriétés {"loudness_normalization": {"target": -16.0}}
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fiche de cette banque
		Et je décoche « Sonie visée propre à la banque »
		Et j'enregistre la fiche
		Alors les propriétés de la banque sont {}

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre règle la cible et le plafond, et les écrit dans machincast.toml
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le plugin de la normalisation du niveau, chargé dans Machin interface
		Quand j'ouvre la fenêtre du plugin chargé
		Alors la sonie visée et le plafond sont des curseurs, à -23,0 LUFS et -1,0 dBFS
		Et la fenêtre est assez large pour lire ses textes
		Quand je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre dit « Enregistré. Relancez la diffusion et l'indexation pour qu'elles prennent ces réglages. »
		Et le fichier de configuration a gardé son commentaire et ses autres sections
		Et sa section [plugins.loudness_normalization] est target -16.0, ceiling -2.0
		Et la fiche d'un sonore de sonie -20 montre aussitôt un gain automatique de +4,0 dB
