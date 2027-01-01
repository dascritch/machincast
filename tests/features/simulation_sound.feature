# language: fr
Fonctionnalité: Export d'une simulation en son
	En tant que technicien antenne,
	je veux faire un export audio d'une simulation antenne,
	afin d'avoir un sonore de secours à diffuser en cas d'incident réseau sur le site émetteur.

	https://github.com/dascritch/machincast/issues/107, spec § 5.5. Une simulation écrit son montage : chaque sonore, son
	instant, sa partie jouée et l'enveloppe de volume que l'antenne lui aurait donnée. L'export le mixe dans un nouveau
	fichier Ogg Vorbis, MP3 ou M4A. Les sonores des scénarios sont des sons purs : « la » (440 Hz), « si » (1000 Hz), et
	« la puis si », deux secondes de chaque, tous de 4 secondes au niveau 0,5.

	# ─── Le volume d'une voie simulée ──────────────────────────

	Plan du scénario: Une voie simulée a le volume de la vraie
		Étant donné une voie de 10 secondes, vraie et simulée, avec <réglage>
		Quand <geste>
		Alors la voie simulée a le volume de la vraie, du début à la fin

		Exemples:
			| réglage                                                 | geste                                            |
			| 2 secondes de fade-in et 4 de fade-out                  | rien ne se passe                                 |
			| un fade-in et un fade-out qui débordent du fichier      | rien ne se passe                                 |
			| 2 secondes de fade-in et 4 de fade-out                  | le sonore suivant ne se superpose pas            |
			| un fade-in et un fade-out qui débordent du fichier      | le sonore suivant ne se superpose pas            |
			| aucun fondu                                             | elle s'éteint en 3 secondes                      |
			| aucun son, comme la sonde d'un stream                   | elle monte à plein volume en 2 secondes          |

	Scénario: Un fondu commencé en cours de route ne change pas ce qui a déjà joué
		Étant donné une voie simulée de 10 secondes, avec 2 secondes de fade-in
		Quand elle s'éteint en 2 secondes, à 4 secondes de son début
		Alors son volume passe par 0 à 0 s, 0,5 à 1 s, 1 à 2 s, 1 à 4 s, 0,5 à 5 s et 0 à 6 s

	# ─── Le mixage ─────────────────────────────────────────────

	Scénario: Deux sonores se superposent pendant leur crossfade
		Étant donné un montage de 6 secondes :
			| sonore | début | durée | volumes       |
			| la     | 0     | 4     | 0:1 2:1 4:0   |
			| si     | 2     | 4     | 0:0 2:1       |
		Quand le montage est mixé
		Alors on entend :
			| à   | la   | si   |
			| 1   | 0,5  | 0    |
			| 3   | 0,25 | 0,25 |
			| 5   | 0    | 0,5  |

	Scénario: Un sonore se joue à partir de son début détecté, et s'arrête où la simulation l'a coupé
		Étant donné un montage de 3 secondes :
			| sonore     | début | durée | dans le fichier | volumes |
			| la puis si | 0,5   | 1,5   | 1,5             | 0:1     |
		Quand le montage est mixé
		Alors on entend :
			| à    | la  | si  |
			| 0,25 | 0   | 0   |
			| 0,75 | 0,5 | 0   |
			| 1,5  | 0   | 0,5 |
			| 2,5  | 0   | 0   |

	Scénario: Le gain et les effets d'un plugin s'entendent, comme à l'antenne
		Étant donné un montage de 4 secondes :
			| sonore | début | durée | volumes | gain | effets                                            |
			| la     | 0     | 2     | 0:1     | -6   |                                                   |
			| si     | 2     | 2     | 0:1     | 0    | audioconvert ! audioamplify amplification=0.5     |
		Quand le montage est mixé
		Alors on entend :
			| à | la   | si   |
			| 1 | 0,25 | 0    |
			| 3 | 0    | 0,25 |

	Scénario: Deux sonores au niveau maximal ne dépassent pas l'échelle
		Étant donné un montage de 2 secondes :
			| sonore | début | durée | volumes | gain |
			| la     | 0     | 2     | 0:1     | 6    |
			| si     | 0     | 2     | 0:1     | 6    |
		Quand le montage est mixé
		Alors aucun échantillon ne dépasse 1

	Scénario: Un sonore illisible et un stream laissent un silence, et le reste s'entend
		Étant donné un montage de 6 secondes :
			| sonore  | début | durée | volumes |
			| absent  | 0     | 2     | 0:1     |
			| la      | 2     | 2     | 0:1     |
			| stream  | 4     | 2     | 0:1     |
		Quand le montage est mixé
		Alors on entend :
			| à | la  | si |
			| 1 | 0   | 0  |
			| 3 | 0,5 | 0  |
			| 5 | 0   | 0  |
		Et 1 sonore est signalé illisible
		Et le montage annonce 2 secondes de streams silencieux

	# ─── Le fichier ────────────────────────────────────────────

	Plan du scénario: L'export est un nouveau fichier, du format de son extension
		Étant donné un montage de 6 secondes :
			| sonore | début | durée | volumes |
			| la     | 0     | 4     | 0:1     |
			| si     | 4     | 2     | 0:1     |
		Quand le montage est exporté sous « <fichier> »
		Alors « <fichier> » dure 6 secondes, en <format>
		Et on y entend :
			| à | la  | si  |
			| 2 | 0,5 | 0   |
			| 5 | 0   | 0,5 |
		Et l'export est le seul nouveau fichier du répertoire

		Exemples:
			| fichier     | format     |
			| secours.ogg | audio/ogg  |
			| secours.mp3 | audio/mpeg |
			| SECOURS.M4A | video/quicktime |

	Scénario: La taille annoncée est celle du débit moyen
		Alors un export d'une heure à 192 kb/s est estimé à 86400000 octets

	Plan du scénario: Un export ne va jamais à la place d'un fichier, ni dans un répertoire de banque
		Étant donné un fichier « grille.ogg » dans le répertoire d'export, et la banque « Musique » dans son sous-répertoire « musique »
		Alors l'export vers « <destination> » est refusé : <raison>

		Exemples:
			| destination            | raison                                     |
			| grille.ogg             | MachinCast ne remplace jamais un fichier sonore |
			| musique/secours.ogg    | MachinCast n'y écrit jamais                |
			| musique/2026/neuf.mp3  | MachinCast n'y écrit jamais                |
			| secours.flac           | .ogg, .mp3, .m4a                           |

	Scénario: Un fichier apparu pendant l'export n'est pas remplacé
		Étant donné un montage de 2 secondes :
			| sonore | début | durée | volumes |
			| la     | 0     | 2     | 0:1     |
		Quand un fichier « secours.ogg » apparaît pendant l'export sous ce nom
		Alors l'export échoue, et « secours.ogg » est intact
		Et le répertoire d'export n'a rien d'autre

	Scénario: Un export arrêté ne laisse rien
		Étant donné un montage de 4 secondes :
			| sonore | début | durée | volumes |
			| la     | 0     | 4     | 0:1     |
		Quand l'export sous « secours.ogg » est arrêté après une seconde
		Alors le répertoire d'export est vide

	Scénario: Un disque plein arrête l'export, qui le dit
		Alors écrire l'export sur un disque plein échoue
