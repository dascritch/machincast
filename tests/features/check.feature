# language: fr
Fonctionnalité: Vérification d'un fichier par décodage complet
	En tant que technicien d'antenne,
	je veux que chaque fichier soit entièrement décodé avant d'être déclaré jouable,
	afin qu'un fichier endommagé ne passe jamais à l'antenne.

	Les fichiers sonores de test durent une seconde (tests/fichiers-sonores) ; chaque scénario en modifie une copie.

	# ─── Décodage d'un fichier ─────────────────────────────────

	Plan du scénario: Un fichier sain est décodé en entier et sa durée mesurée
		Étant donné un fichier <format> sain
		Quand je vérifie ce fichier
		Alors le fichier est sain
		Et sa durée mesurée est de 1 seconde à 0,05 seconde près

		Exemples:
			| format |
			| wav    |
			| flac   |
			| ogg    |
			| mp3    |
			| m4a    |
			| aac    |

	# https://github.com/dascritch/machincast/issues/149 : chaque décodage gardait deux descripteurs ouverts. Passé la
	# limite du système (1024 par défaut), GStreamer ne pouvait plus attendre ses messages, et tous les fichiers qui
	# suivaient, sains compris, étaient déclarés illisibles.
	Plan du scénario: Une longue vérification ne garde aucun descripteur de fichier ouvert
		Étant donné un fichier <format> sain
		Et un processus limité à 40 descripteurs de fichier de plus que ceux déjà ouverts
		Quand je vérifie ce fichier 60 fois de suite
		Alors le fichier est sain à chaque vérification
		Et pas plus de descripteurs de fichier sont ouverts qu'avant les vérifications

		Exemples:
			| format |
			| ogg    |
			| flac   |

	Scénario: Un fichier qui n'est pas du son est illisible
		Étant donné un fichier "faux.mp3" qui contient du texte
		Quand je vérifie ce fichier
		Alors le fichier est déclaré illisible

	Scénario: Un fichier vide est illisible
		Étant donné un fichier "vide.flac" vide
		Quand je vérifie ce fichier
		Alors le fichier est déclaré illisible

	Plan du scénario: Un fichier tronqué est détecté quand son format le permet
		Étant donné un fichier <format> sain
		Et ce fichier tronqué de moitié
		Quand je vérifie ce fichier
		Alors le fichier est déclaré <verdict>

		Exemples:
			| format | verdict   |
			| flac   | endommagé |
			| ogg    | illisible |
			| m4a    | illisible |

	Plan du scénario: Des données corrompues en cours de fichier sont détectées quand son format le permet
		Étant donné un fichier <format> sain
		Et 1000 octets corrompus au tiers de ce fichier
		Quand je vérifie ce fichier
		Alors le fichier est déclaré <verdict>

		Exemples:
			| format | verdict   |
			| flac   | endommagé |
			| ogg    | illisible |
			| mp3    | endommagé |
			| m4a    | endommagé |
			| aac    | endommagé |

	Scénario: Un décodage qui n'avance plus est abandonné
		Étant donné un fichier WAV dont la lecture se bloque après son début
		Quand je vérifie ce fichier en abandonnant après 1 seconde sans progression
		Alors le fichier est déclaré illisible
		Et le problème signalé mentionne « bloqué »

	Scénario: Un décodage qui ne démarre pas est repris avant d'être déclaré bloqué
		Étant donné un fichier wav sain
		Et un décodage qui ne démarre pas aux 5 premières tentatives
		Quand je vérifie ce fichier
		Alors le fichier est sain
		Et le décodage a été tenté 6 fois

	Scénario: Un décodage qui ne démarre jamais est déclaré bloqué après six tentatives
		Étant donné un fichier wav sain
		Et un décodage qui ne démarre jamais
		Quand je vérifie ce fichier
		Alors le fichier est déclaré illisible
		Et le problème signalé mentionne « bloqué au démarrage »
		Et le décodage a été tenté 6 fois

	Scénario: Un décodeur absent arrête la vérification au lieu de déclarer le fichier illisible
		Étant donné un fichier ogg sain
		Et le décodeur GStreamer du Vorbis désactivé
		Quand je vérifie ce fichier
		Alors la vérification s'arrête en signalant un décodeur absent et le paquet à installer

	# ─── Vérification des sonores en base ──────────────────────

	Scénario: Un sonore sain reçoit sa durée, la date et la taille de son fichier
		Étant donné un fichier flac sain
		Et un sonore à l'état « active » pour ce fichier
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « active »
		Et sa durée en base est de 1 seconde à 0,05 seconde près
		Et la date de modification et la taille du fichier sont enregistrées
		Et rien n'est signalé sur la sortie d'erreur
		Et le bilan indique « audit complet : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu »

	Plan du scénario: L'état du sonore suit le verdict, sauf s'il est désactivé ou expiré
		Étant donné un fichier <fichier>
		Et un sonore à l'état « <avant> » pour ce fichier
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « <apres> »

		Exemples:
			| fichier       | avant     | apres     |
			| mp3 sain      | preview    | active     |
			| mp3 endommagé | preview    | corrupt    |
			| introuvable   | preview    | missing  |
			| mp3 sain      | active     | active     |
			| mp3 endommagé | active     | corrupt    |
			| introuvable   | active     | missing  |
			| mp3 sain      | corrupt    | active     |
			| mp3 endommagé | corrupt    | corrupt    |
			| introuvable   | corrupt    | missing  |
			| mp3 sain      | missing  | active     |
			| mp3 endommagé | missing  | corrupt    |
			| introuvable   | missing  | missing  |
			| mp3 sain      | disabled | disabled |
			| mp3 endommagé | disabled | disabled |
			| introuvable   | disabled | disabled |
			| mp3 sain      | expired    | expired    |
			| mp3 endommagé | expired    | expired    |

	Plan du scénario: Un fichier défectueux est signalé par son chemin, avec la conséquence pour son sonore
		Étant donné un fichier <fichier>
		Et un sonore à l'état « <avant> » pour ce fichier
		Quand l'indexeur fait un audit complet
		Alors la sortie d'erreur signale ce fichier comme « <verdict> », avec « <consequence> »

		Exemples:
			| fichier       | avant     | verdict     | consequence             |
			| mp3 endommagé | active     | endommagé   | sonore passé erroné     |
			| introuvable   | active     | introuvable | sonore passé introuvable |
			| mp3 endommagé | corrupt    | endommagé   | sonore toujours erroné  |
			| mp3 endommagé | disabled | endommagé   | état désactivé conservé |
			| mp3 endommagé | expired    | endommagé   | état expiré conservé    |

	# ─── Sonores programmés (https://github.com/dascritch/machincast/issues/962) ───

	Plan du scénario: Un fichier sain rend son sonore programmé avant sa date de début de diffusion, actif ensuite
		Un sonore désactivé est un choix humain, un sonore expiré a fini sa diffusion : ils restent ce qu'ils sont.

		Étant donné l'horloge de l'indexeur au « 2026-10-21 09:00 »
		Et un fichier mp3 sain
		Et un sonore à l'état « <avant> » pour ce fichier, diffusable à partir du « <debut> »
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « <apres> »

		Exemples:
			| avant       | debut            | apres     |
			| corrupt     | 2026-10-21 09:01 | scheduled |
			| corrupt     | 2026-10-21 09:00 | active    |
			| unsupported | 2026-10-21 09:01 | scheduled |
			| missing     | 2026-10-21 09:01 | scheduled |
			| missing     | 2026-10-20 09:00 | active    |
			| preview     | 2026-10-21 09:01 | scheduled |
			| scheduled   | 2026-10-21 09:01 | scheduled |
			| scheduled   | 2026-10-21 09:00 | active    |
			| active      | 2026-10-21 09:01 | scheduled |
			| disabled    | 2026-10-21 09:01 | disabled  |
			| expired     | 2026-10-21 09:01 | expired   |

	Plan du scénario: Un sonore programmé dont le fichier est défectueux prend l'état de son défaut, et garde sa date
		Étant donné l'horloge de l'indexeur au « 2026-10-21 09:00 »
		Et un fichier <fichier>
		Et un sonore à l'état « scheduled » pour ce fichier, diffusable à partir du « 2026-11-02 08:00 »
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « <apres> »
		Et la sortie d'erreur signale ce fichier comme « <verdict> », avec « <consequence> »
		Et la diffusion de ce sonore commence toujours au « 2026-11-02 08:00 »

		Exemples:
			| fichier                             | apres       | verdict      | consequence               |
			| mp3 endommagé                       | corrupt     | endommagé    | sonore passé erroné       |
			| « notes.mp3 » qui contient du texte | unsupported | non supporté | sonore passé non supporté |
			| introuvable                         | missing     | introuvable  | sonore passé introuvable  |

	Scénario: Le bilan compte les sonores passés erronés, supprimés et rétablis
		Étant donné un fichier mp3 endommagé
		Et un sonore à l'état « active » pour ce fichier
		Et un deuxième fichier wav sain, dont le sonore est à l'état « corrupt »
		Quand l'indexeur fait un audit complet
		Alors le bilan indique « audit complet : 0 nouveau sonore, 0 rattachement, 0 retrait ; 2 sonores vérifiés ; 1 erroné, 0 non supporté, 0 supprimé, 1 rétabli, 0 sorti d'aperçu »

	Scénario: Une durée saisie à la main n'est pas remplacée
		Étant donné un fichier wav sain
		Et un sonore à l'état « active » pour ce fichier, dont la durée a été saisie à la main à 99 secondes
		Quand l'indexeur fait un audit complet
		Alors sa durée en base est de 99 secondes à 0,1 seconde près
		Et la date de modification et la taille du fichier sont enregistrées

	# ─── Ce que l'interface change pendant l'examen (https://github.com/dascritch/machincast/issues/561) ───
	# L'examen d'un fichier peut durer : le verdict s'écrit sur la ligne du sonore relue à la fin, pas sur celle du lot
	# lu avant.

	Scénario: Un titre saisi à la main pendant l'examen du fichier est gardé
		Étant donné un fichier flac tagué
		Et un sonore à l'état « active » pour ce fichier
		Et pendant l'examen de ce fichier, l'interface saisit le titre « Titre saisi »
		Quand l'indexeur fait un audit complet
		Alors en base, l'artiste est « Les Gaufres Électriques » et le titre « Titre saisi »

	Scénario: Un sonore désactivé pendant l'examen de son fichier le reste
		Étant donné un fichier mp3 endommagé
		Et un sonore à l'état « active » pour ce fichier
		Et pendant l'examen de ce fichier, l'interface désactive son sonore
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « disabled »
		Et la sortie d'erreur signale ce fichier comme « endommagé », avec « état désactivé conservé »

	Scénario: Un sonore supprimé pendant l'examen de son fichier n'est pas réécrit
		Étant donné un fichier flac tagué
		Et un sonore à l'état « preview » pour ce fichier
		Et pendant l'examen de ce fichier, l'interface supprime son sonore
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « preview »
		Et le sonore n'a pas de date de vérification complète
		Et le journal dit « sonore supprimé ou déplacé pendant sa vérification ; laissé tel quel »

	# ─── Détection de silence (https://github.com/dascritch/machincast/issues/146) ───
	# silences.flac : une demi-seconde de silence, une seconde à -6 dB, un quart de seconde à -50,5 dB, puis un quart de
	# seconde de silence (tests.sounds.SILENCES). La fin détectée se compte depuis la fin du fichier.

	Plan du scénario: Le décodage mesure les silences au début et à la fin d'un fichier, d'après le seuil en crête
		Étant donné un fichier flac avec des silences
		Quand je vérifie ce fichier en détectant les silences au seuil de <seuil> dB
		Alors le fichier est sain
		Et son début détecté est de <debut> seconde à 0,01 seconde près
		Et sa fin détectée est de <fin> seconde à 0,01 seconde près

		Exemples:
			| seuil | debut | fin  |
			| -40   | 0,5   | 0,5  |
			| -60   | 0,5   | 0,25 |
			| -10   | 0,5   | 0,5  |

	Scénario: Un fichier qui n'atteint jamais le seuil n'a aucun silence détecté
		Étant donné un fichier flac sain
		Quand je vérifie ce fichier en détectant les silences au seuil de -1 dB
		Alors le fichier est sain
		Et aucun silence n'est détecté

	Scénario: Sans seuil, le décodage ne mesure pas les silences
		Étant donné un fichier flac avec des silences
		Quand je vérifie ce fichier
		Alors le fichier est sain
		Et les silences n'ont pas été mesurés

	Scénario: L'audit complet enregistre les silences détectés au seuil de la configuration
		Étant donné un fichier flac avec des silences
		Et un sonore à l'état « active » pour ce fichier
		Et un seuil de silence de -60 dB dans la configuration
		Quand l'indexeur fait un audit complet
		Alors en base, le début détecté du sonore est de 0,5 seconde et sa fin détectée de 0,25 seconde, à 0,01 seconde près

	Scénario: L'audit complet d'un seul sonore enregistre ses silences, au seuil de -40 dB par défaut
		Étant donné un fichier flac avec des silences
		Et un sonore à l'état « active » pour ce fichier
		Quand l'indexeur fait l'audit complet de ce seul sonore
		Alors en base, le début détecté du sonore est de 0,5 seconde et sa fin détectée de 0,5 seconde, à 0,01 seconde près

	Scénario: L'indexation rapide ne détecte pas les silences
		Étant donné un fichier flac avec des silences
		Et un sonore à l'état « preview » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « active »
		Et en base, le sonore n'a ni début ni fin détectés

	Scénario: Un audit complet efface les silences d'un fichier qui n'atteint plus le seuil
		Étant donné un fichier flac sain
		Et un sonore à l'état « active » pour ce fichier, avec 1 seconde de début et de fin détectés
		Et un seuil de silence de -1 dB dans la configuration
		Quand l'indexeur fait un audit complet
		Alors en base, le sonore n'a ni début ni fin détectés

	Scénario: Un début et une fin détectés saisis à la main ne sont pas remplacés
		Étant donné un fichier flac avec des silences
		Et un sonore à l'état « active » pour ce fichier, dont le début et la fin détectés ont été saisis à la main à 0,1 seconde
		Quand l'indexeur fait un audit complet
		Alors en base, le début détecté du sonore est de 0,1 seconde et sa fin détectée de 0,1 seconde, à 0,01 seconde près

	Scénario: Les silences d'un fichier défectueux ne sont pas touchés
		Étant donné un fichier mp3 endommagé
		Et un sonore à l'état « active » pour ce fichier, avec 1 seconde de début et de fin détectés
		Quand l'indexeur fait un audit complet
		Alors en base, le début détecté du sonore est de 1 seconde et sa fin détectée de 1 seconde, à 0,01 seconde près

	Scénario: Les streams ne sont jamais vérifiés
		Étant donné un stream enregistré
		Quand l'indexeur fait un audit complet
		Alors le stream n'a pas été modifié
		Et le bilan indique « audit complet : 0 nouveau sonore, 0 rattachement, 0 retrait ; 0 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu »

	# ─── Exécutable ────────────────────────────────────────────

	Scénario: Machin_indexer signale une base injoignable
		Quand je lance "Machin_indexer" avec une configuration dont la socket PostgreSQL n'existe pas
		Alors la commande se termine avec le code 1
		Et la sortie d'erreur de la commande mentionne « base de données injoignable »
