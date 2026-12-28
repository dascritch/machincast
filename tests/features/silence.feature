# language: fr
Fonctionnalité: Machin cast signale un blanc à l'antenne (https://github.com/dascritch/machincast/issues/1133)
	En tant que responsable de l'antenne,
	je veux que Machin cast signale un blanc à l'antenne,
	afin de le savoir même quand personne n'a l'interface ouverte.

	Le blanc est réglé à 10 secondes sous -60 dB ; 2 secondes s'y ajoutent, le temps que Machin player, qui mesure ses
	sonores avec le même réglage, passe au suivant.

	Contexte:
		Étant donné Machin cast guette un blanc de 10 secondes sous -60 dB
		Et un sonore est à l'antenne, et s'entend

	Scénario: Un blanc est un incident au log, un seul, et le retour du son s'y note
		Quand l'antenne se tait 11 secondes
		Alors le log ne dit rien
		Quand l'antenne se tait 1 seconde
		Alors le log dit :
			| niveau   | type                   | message                                    |
			| incident | silence on the antenna | nothing above -60 dB heard for 12 s        |
		Quand l'antenne se tait 60 secondes
		Et l'antenne s'entend 5 secondes
		Alors le log dit :
			| niveau   | type                      | message                                    |
			| incident | silence on the antenna    | nothing above -60 dB heard for 12 s        |
			| info     | sound back on the antenna | the sound came back after 73 s of silence  |

	Scénario: Les plugins de Machin cast sont prévenus du blanc et de sa fin, en données figées
		Quand l'antenne se tait 20 secondes
		Et l'antenne s'entend 4 secondes
		Alors les plugins ont reçu « cast.silence_start », puis « cast.silence_stop » après 21 secondes de blanc

	Scénario: Deux blancs font deux incidents
		Quand l'antenne se tait 12 secondes
		Et l'antenne s'entend 4 secondes
		Et l'antenne se tait 12 secondes
		Alors le log compte 2 incidents

	Scénario: Un éclat de son au milieu d'un blanc n'en est pas la fin
		Machin player figé, que systemd réveille pour le tuer, joue encore un instant ce qu'il avait en réserve : le son
		n'est revenu que s'il s'entend 3 secondes de suite, et la durée du blanc s'arrête à la première.
		Quand l'antenne se tait 27 secondes
		Et l'antenne s'entend 3 secondes
		Et l'antenne se tait 10 secondes
		Alors le log compte 1 incident
		Quand l'antenne s'entend 4 secondes
		Alors le log dit :
			| niveau   | type                      | message                                    |
			| incident | silence on the antenna    | nothing above -60 dB heard for 12 s        |
			| info     | sound back on the antenna | the sound came back after 41 s of silence  |

	Plan du scénario: Le niveau réglé décide de ce qui s'entend
		Quand l'antenne est à <niveau> dB pendant 30 secondes
		Alors le log compte <incidents> incidents

		Exemples:
			| niveau | incidents |
			| -59    | 0         |
			| -61    | 1         |

	# ─── Ce qui n'est pas un blanc ─────────────────────────────

	Plan du scénario: Rien n'est attendu à l'antenne : rien ne s'écoute, et rien ne se signale
		Quand Machin player <état>
		Et l'antenne se tait 60 secondes
		Alors le log ne dit rien
		Et l'écoute de l'antenne est fermée

		Exemples:
			| état                                       |
			| est arrêté                                 |
			| n'a rien à diffuser                        |
			| fait un blanc prévu entre deux sonores     |

	Scénario: Arrêté, puis injoignable, Machin player reste arrêté
		Quand Machin player est arrêté
		Et Machin player est injoignable
		Et l'antenne se tait 60 secondes
		Alors le log ne dit rien

	Scénario: Le sonore qui suit un blanc prévu a ses 12 secondes pour s'entendre
		Quand Machin player n'a rien à diffuser
		Et l'antenne se tait 60 secondes
		Et un sonore est à l'antenne
		Et l'antenne se tait 11 secondes
		Alors le log ne dit rien
		Quand l'antenne se tait 1 seconde
		Alors le log compte 1 incident

	# ─── Ce qui en est un, sans que personne le dise ───────────

	Scénario: Machin player tué pendant un sonore est un blanc
		Il n'a rien pu publier : seule l'antenne muette le dit.
		Quand Machin player est injoignable
		Et l'antenne se tait 12 secondes
		Alors le log compte 1 incident

	Scénario: Une écoute qui ne donne plus rien compte comme un blanc, et se rouvre
		Quand l'écoute de l'antenne ne donne plus rien pendant 12 secondes
		Alors le log dit :
			| niveau   | type                   | message                                                       |
			| incident | silence on the antenna | nothing heard for 12 s: the monitoring port gives nothing      |
		Et l'écoute de l'antenne s'est ouverte 3 fois, une seule à la fois
		Quand l'antenne s'entend 5 secondes
		Alors le log compte 1 incident, et le retour du son

	Scénario: Une écoute refusée dit pourquoi
		Quand l'écoute de l'antenne est refusée : « la carte a disparu »
		Et 12 secondes passent
		Alors le log dit :
			| niveau   | type                   | message                                      |
			| incident | silence on the antenna | nothing heard for 12 s: la carte a disparu   |

	Scénario: Une écoute que le serveur audio retient n'en laisse pas ouvrir d'autre
		Étant donné un serveur audio qui ne libère plus la carte
		Quand l'écoute de l'antenne ne donne plus rien pendant 60 secondes
		Alors l'écoute de l'antenne s'est ouverte 1 fois, une seule à la fois
		Et le log compte 1 incident

	# ─── Le programme ──────────────────────────────────────────

	Scénario: Sur une sortie sans port de monitoring, l'antenne n'est pas surveillée, et le journal le dit
		Étant donné une antenne sur une sortie ALSA
		Quand la surveillance est lancée
		Alors elle s'arrête d'elle-même
		Et le journal parle de « les blancs de l'antenne ne sont pas surveillés »

	Scénario: Machin cast écrit le blanc au log avec son propre rôle
		Quand Machin cast y note un blanc
		Alors la base garde l'incident « silence on the antenna »

	Scénario: Base injoignable, le blanc reste au journal
		Quand Machin cast note un blanc dans une base injoignable
		Alors le journal parle de « blanc entendu à l'antenne »
