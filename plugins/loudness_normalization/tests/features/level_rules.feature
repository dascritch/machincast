# language: fr
Fonctionnalité: Les règles de la normalisation du niveau, sans base
	En tant que technicien d'antenne,
	je veux régler la sonie visée et le plafond de crête, pour l'antenne, une banque ou un sonore,
	afin que l'antenne reste homogène sans dépendre uniquement du compresseur matériel.

	https://github.com/dascritch/machincast/issues/914 : la règle du gain, la vérification de Machin indexer, les fiches et
	la fenêtre du plugin, sur des sonores et des banques en mémoire. loudness_normalization.feature les montre dans
	MachinCast, sur la base de test, et à l'antenne. Un gain rangé de 0 dB est celui d'un sonore qui n'en a pas.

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

	# ─── Machin indexer ────────────────────────────────────

	Scénario: Un ajustement manuel qui ne fait pas saturer reste tel quel, sans rien au log
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « calme.flac », de sonie -20 et de crête -10, ajusté de 4 dB
		Quand l'audit complet de Machin indexer le mesure
		Alors il est ajusté de 4 dB, de gain rangé 1 dB
		Et le log n'a aucun incident

	Scénario: Le plafond le plus bas, celui du plugin ou d'une banque qui contient le sonore, borne l'ajustement manuel
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « nouveau.flac », de sonie -20 et de crête -10, ajusté de 6 dB
		Et la banque en mémoire « Pubs », de plafond -6, qui contient ce sonore
		Quand l'audit complet de Machin indexer le mesure
		Alors il est ajusté de 6 dB, de gain rangé 3 dB
		Et le log n'a aucun incident

	Scénario: Le plafond d'une banque fait ramener un ajustement qui ferait saturer
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « nouveau.flac », de sonie -20 et de crête -10, ajusté de 8 dB
		Et la banque en mémoire « Pubs », de plafond -6, qui contient ce sonore
		Quand l'audit complet de Machin indexer le mesure
		Alors il est ajusté de 7 dB, de gain rangé 4 dB
		Et le log a l'incident « niveau ajusté » : « « nouveau.flac » : sa crête de −10,0 dBFS dépasserait le plafond de −6,0 dBFS avec un gain de +5,0 dB : ajustement manuel ramené de +8,0 à +7,0 dB »

	Scénario: Le gain appliqué est rangé avec le sonore, pour que le seuil des pics du cœur le suive
		https://github.com/dascritch/machincast/issues/823 : le seuil de pic, au-delà duquel un crossfade ne recouvre pas la
		dynamique d'un sonore, se compte après le gain (properties → applied_gain, en dB) ; le plugin le range avec les
		réglages du plugin, sans la cible ni le plafond propres à une banque. Sans gain, la clé n'y est pas.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « neuf.flac », de sonie -30 et de crête -12
		Et le sonore en mémoire « juste.flac », de sonie -23 et de crête -12
		Quand l'audit complet de Machin indexer mesure « neuf.flac »
		Et l'audit complet de Machin indexer mesure « juste.flac »
		Alors « neuf.flac » est ajusté de 0 dB, de gain rangé 7 dB
		Et « juste.flac » est ajusté de 0 dB, de gain rangé 0 dB

	Scénario: Une base injoignable est consignée, et Machin indexer continue
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « a.flac », de sonie -20 et de crête -10
		Et la base est injoignable
		Quand l'audit complet de Machin indexer le mesure
		Alors le journal dit « loudness_normalization : connexion refusée »

	# ─── La fiche d'un sonore ──────────────────────────────

	Scénario: La fiche montre la mesure, l'ajustement manuel borné par le plafond, et le gain appliqué
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « a.flac », de sonie -20 et de crête -2, ajusté de 1,5 dB
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors elle montre « Sonie −20,0 LUFS, crête −2,0 dBFS »
		Et l'ajustement manuel est coché, son curseur à « +1,5 dB », au plus 4,0 dB
		Et elle montre « Gain appliqué : −1,5 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »

	Scénario: Un sonore pas encore mesuré le dit, et son ajustement n'est borné qu'à 20 dB
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « a.flac », pas mesuré
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors elle montre « Pas encore mesuré : l'audit complet de Machin indexer le mesure. »
		Et l'ajustement manuel est décoché, son curseur grisé à « +0,0 dB », au plus 20,0 dB

	Scénario: L'ajustement manuel s'enregistre avec le sonore, et son gain rangé suit ; décoché, il n'en reste rien
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « a.flac », de sonie -20 et de crête -10
		Quand la section « Niveau » de ce sonore s'ouvre
		Et je coche l'ajustement manuel et règle son curseur à 2,5 dB
		Alors la fiche est modifiée
		Et elle montre « Gain appliqué : −0,5 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »
		Quand la section s'enregistre
		Alors il est ajusté de 2,5 dB, de gain rangé -0,5 dB
		Quand je décoche l'ajustement manuel
		Alors elle montre « Gain appliqué : −3,0 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »
		Quand la section s'enregistre
		Alors il est ajusté de 0 dB, de gain rangé -3 dB

	Scénario: La fiche d'un sonore montre aussi le gain dans chaque banque qui a ses propres réglages
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et le sonore en mémoire « a.flac », de sonie -20 et de crête -10
		Et la banque en mémoire « Pubs », de sonie visée -16, de plafond -6, qui contient ce sonore
		Et la banque en mémoire « Nuit », qui contient ce sonore
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors l'ajustement manuel est décoché, son curseur grisé à « +0,0 dB », au plus 0,0 dB
		Et elle montre « Gain appliqué : −3,0 dB (automatique −3,0 dB, cible −23,0 LUFS, plafond −1,0 dBFS) »
		Et elle montre « Dans la banque « Pubs » : Gain appliqué : +4,0 dB (automatique +4,0 dB, cible −16,0 LUFS, plafond −6,0 dBFS) »
		Et elle ne parle pas de la banque « Nuit », qui suit les réglages du plugin

	Scénario: Un stream n'a pas d'encart « Niveau »
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et un stream en mémoire
		Quand la section « Niveau » de ce sonore s'ouvre
		Alors elle ne montre pas son encart

	# ─── La fiche d'une banque ─────────────────────────────

	Scénario: Une banque suit les réglages du plugin, que ses curseurs grisés montrent
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque en mémoire « Pubs »
		Quand la section « Niveau » de cette banque s'ouvre
		Alors « Sonie visée propre à la banque » est décochée, son curseur grisé sur « −23,0 LUFS »
		Et « Plafond de crête propre à la banque » est décochée, son curseur grisé sur « −1,0 dBFS »

	Scénario: Dans la fiche d'une banque, l'encart « Niveau » est repliable, ouvert par défaut, et reste replié
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque en mémoire « Pubs »
		Quand la section « Niveau » de cette banque s'ouvre
		Alors son encart « Niveau » est déplié, et se replie d'un clic sur son titre
		Quand la section « Niveau » de cette banque s'ouvre
		Alors son encart « Niveau » est replié

	Scénario: Cocher et régler une sonie visée propre à la banque l'enregistre avec elle ; décochée, elle n'en a plus
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque en mémoire « Pubs »
		Quand la section « Niveau » de cette banque s'ouvre
		Et je coche « Sonie visée propre à la banque » et règle son curseur à -16 LUFS
		Alors la fiche est modifiée
		Quand la section de la banque s'enregistre
		Alors la banque a une sonie visée de -16 LUFS
		Quand je décoche « Sonie visée propre à la banque »
		Et la section de la banque s'enregistre
		Alors la banque n'a pas de réglages propres

	Scénario: Une banque montre ses propres réglages
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et la banque en mémoire « Pubs », de plafond -6
		Quand la section « Niveau » de cette banque s'ouvre
		Alors « Sonie visée propre à la banque » est décochée, son curseur grisé sur « −23,0 LUFS »
		Et « Plafond de crête propre à la banque » est cochée, son curseur sur « −6,0 dBFS »

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre propose les préréglages UER/EBU R128 et « maximum de dynamique », et les écrit dans machincast.toml
		https://github.com/dascritch/machincast/issues/677 : un préréglage remplit les réglages ; un réglage qui s'en
		écarte est « Personnalisé ».
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Quand j'ouvre la fenêtre du plugin
		Alors le préréglage est « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS », parmi « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS », « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée », « Personnalisé »
		Et la sonie visée est cochée, à -23,0 LUFS
		Quand je choisis le préréglage « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée »
		Alors la sonie visée est décochée, son curseur grisé
		Et la sonie visée et le plafond sont des curseurs, à -23,0 LUFS et -1,0 dBFS
		Quand j'enregistre les réglages du plugin
		Alors sa section [plugins.loudness_normalization] est mode "peak", ceiling -1.0
		Quand je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Alors le préréglage est « Personnalisé »
		Quand je choisis le préréglage « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS »
		Alors la sonie visée est cochée, à -23,0 LUFS
		Et la sonie visée et le plafond sont des curseurs, à -23,0 LUFS et -1,0 dBFS

	Scénario: Des réglages « maximum de dynamique » s'ouvrent sur leur préréglage
		Étant donné les réglages : maximum de dynamique, plafond -1 dBFS
		Quand j'ouvre la fenêtre du plugin
		Alors le préréglage est « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée »
		Et la sonie visée est décochée, son curseur grisé

	Scénario: Le gain rangé se met à jour par lots, et la fenêtre montre l'avancée, puis se ferme
		https://github.com/dascritch/machincast/issues/959 : sur un catalogue de plus de 10 000 sonores, l'enregistrement
		figeait l'interface ; la mise à jour se fait dans un fil de travail, par lots courts.
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Et en mémoire, 5 sonores mesurés de sonie -30 et de crête -12, « m1.flac » à « m5.flac »
		Et des lots de 2 sonores au plus
		Quand j'ouvre la fenêtre du plugin
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors la barre de progression de la fenêtre, sous « Changements dans les paramètres des Sonores », est passée par 2, 4, 5 sur 5
		Et « m5.flac » est ajusté de 0 dB, de gain rangé 10 dB
		Et la fenêtre s'est fermée

	Scénario: Une base injoignable laisse la fenêtre ouverte avec le message, les réglages restant écrits
		https://github.com/dascritch/machincast/issues/959
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Quand j'ouvre la fenêtre du plugin
		Et la fenêtre perd la base
		Et je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre dit « Les gains ne peuvent être mis à jour : connexion refusée »
		Et la fenêtre est restée ouverte, son bouton « Enregistrer » disponible
		Et sa section [plugins.loudness_normalization] est target -16.0, ceiling -2.0

	Scénario: « Enregistrer » est grisé tant que les réglages n'ont pas changé, et la barre d'état garde le rappel du redémarrage
		https://github.com/dascritch/machincast/issues/959
		Étant donné les réglages : cible -23 LUFS, plafond -1 dBFS
		Quand j'ouvre la fenêtre du plugin depuis la fenêtre principale
		Alors le bouton « Enregistrer » de la fenêtre est grisé
		Quand je règle la sonie visée à -16 LUFS et le plafond à -2 dBFS
		Alors le bouton « Enregistrer » de la fenêtre est disponible
		Quand j'enregistre les réglages du plugin
		Alors la fenêtre s'est fermée
		Et la barre d'état de la fenêtre principale dit « Enregistré. Relancez la diffusion et l'indexation pour qu'elles prennent ces réglages. »
