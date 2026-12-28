# language: fr
Fonctionnalité: Déroulé de la liste de lecture et transitions entre événements
	En tant que programmateur de l'antenne,
	je veux que la liste d'un événement soit jouée dans l'ordre et que les changements d'événement suivent les règles prévues,
	afin que les émissions démarrent à l'heure et le fil musical reprenne proprement.

	https://github.com/dascritch/machincast/issues/14 — spec § 4.2 et § 4.3. La diffusion est simulée minute par
	minute : l'ordonnanceur décide, la simulation note chaque passage dans l'airplay comme le fera le binaire.
	Les heures sont celles du mercredi 14 octobre 2026, en heure de Paris.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et chaque sonore dure 10 minutes

	# ─── Liste de lecture ──────────────────────────────────────

	Scénario: Les éléments sont joués dans l'ordre, un même élément peut revenir, une banque fait jouer un seul sonore
		Étant donné une banque séquentielle « Titres » contenant « t1 », « t2 »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                                                      |
			| Magazine | show     | 20:00 | 20:40 | sonore « jingle », banque « Titres », sonore « jingle », banque « Titres » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | jingle | Magazine  | entier |
			| 20:10 | t1     | Magazine  | entier |
			| 20:20 | jingle | Magazine  | entier |
			| 20:30 | t2     | Magazine  | entier |

	Scénario: Une émission avancée garde sa place dans sa liste, passé son début prévu
		https://github.com/dascritch/machincast/issues/257 : sa liste se compte depuis l'avance.

		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste                                    |
			| Continue | background_programming |       |       | sonore « f »                             |
			| Magazine | show                   | 20:30 | 21:30 | sonore « a », sonore « b », sonore « c » |
		Quand la diffusion se déroule de 20:00 à 20:10
		Et l'événement suivant est avancé à 20:10
		Et la diffusion se déroule de 20:10 à 21:00
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | f      | Continue  | entier |
			| 20:10 | a      | Magazine  | entier |
			| 20:20 | b      | Magazine  | entier |
			| 20:30 | c      | Magazine  | entier |
			| 20:40 | a      | Magazine  | entier |
			| 20:50 | b      | Magazine  | entier |

	Scénario: Une liste terminée avant la fin de l'événement reprend au début
		Étant donné les événements :
			| nom      | priorité | début | fin   | liste                      |
			| Magazine | show     | 20:00 | 20:40 | sonore « a », sonore « b » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Magazine  | entier |
			| 20:10 | b      | Magazine  | entier |
			| 20:20 | a      | Magazine  | entier |
			| 20:30 | b      | Magazine  | entier |

	Scénario: Une émission sans fin ne boucle pas : à la fin de sa liste, le fil musical reprend
		Étant donné les événements :
			| nom      | priorité               | début | fin | liste                        |
			| Continue | background_programming |       |     | sonore « f »                 |
			| Direct   | show                   | 20:00 |     | sonore « d1 », sonore « d2 » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | d1     | Direct    | entier |
			| 20:10 | d2     | Direct    | entier |
			| 20:20 | f      | Continue  | entier |
			| 20:30 | f      | Continue  | entier |

	Plan du scénario: À la fin de sa liste, une émission qui a une fin la rejoue, laisse l'antenne au fil musical, ou passe à son secours, jusqu'à sa fin
		https://github.com/dascritch/machincast/issues/350 : rejouer sa liste reste le choix par défaut.

		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste                        |
			| Continue | background_programming |       |       | sonore « f »                 |
			| Magazine | show                   | 20:00 | 20:40 | sonore « a », sonore « b »   |
			| Relève   | fallback               |       |       | sonore « s1 », sonore « s2 » |
		Et <choix>
		Quand la diffusion se déroule de 20:00 à 20:50
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Magazine  | entier |
			| 20:10 | b      | Magazine  | entier |
			| 20:20 | <3e>   | <de 3e>   | entier |
			| 20:30 | <4e>   | <de 4e>   | entier |
			| 20:40 | f      | Continue  | entier |

		Exemples:
			| choix                                                              | 3e | de 3e    | 4e | de 4e    |
			| l'événement « Magazine » passe, à la fin de sa liste, au fil musical | f  | Continue | f  | Continue |
			| l'événement « Magazine » passe, à la fin de sa liste, au secours « Relève » | s1 | Relève | s2 | Relève |

	Scénario: Un secours de fin de liste sans rien de jouable laisse l'antenne au fil musical
		Étant donné le sonore « x » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                      |
			| Continue | background_programming |       |       | sonore « f »               |
			| Magazine | show                   | 20:00 | 20:30 | sonore « a »               |
			| Relève   | fallback               |       |       | sonore « x »               |
		Et l'événement « Magazine » passe, à la fin de sa liste, au secours « Relève »
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Magazine  | entier |
			| 20:10 | f      | Continue  | entier |
			| 20:20 | f      | Continue  | entier |

	# ─── Prêter son nom à l'événement en dessous (https://github.com/dascritch/machincast/issues/399) ───
	# La colonne événement donne « Continue, au nom de Matinale » pour un passage joué par le fil musical sous le nom
	# de l'émission.

	Scénario: Une émission vide qui prête son nom laisse jouer le fil musical en son nom, sans le couper, jusqu'à sa fin
		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « f » |
			| Matinale | show                   | 20:05 | 20:35 |              |
		Et l'événement « Matinale » prête, à la fin de sa liste, son nom au fil musical
		Quand la diffusion se déroule de 20:00 à 20:50
		Alors la diffusion a été :
			| heure | sonore | événement                     | issue  |
			| 20:00 | f      | Continue                      | entier |
			| 20:10 | f      | Continue, au nom de Matinale  | entier |
			| 20:20 | f      | Continue, au nom de Matinale  | entier |
			| 20:30 | f      | Continue, au nom de Matinale  | entier |
			| 20:40 | f      | Continue                      | entier |

	Scénario: Une émission qui n'a que son générique le joue, puis prête son nom au fil musical jusqu'à sa fin
		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « f » |
			| Matinale | show                   | 20:00 | 20:30 | sonore « g » |
		Et l'événement « Matinale » prête, à la fin de sa liste, son nom au fil musical
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement                     | issue  |
			| 20:00 | g      | Matinale                      | entier |
			| 20:10 | f      | Continue, au nom de Matinale  | entier |
			| 20:20 | f      | Continue, au nom de Matinale  | entier |
			| 20:30 | f      | Continue                      | entier |

	Scénario: Un spécial vide prête son nom à l'émission en dessous, qui garde sa liste
		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste                      |
			| Continue | background_programming |       |       | sonore « f »               |
			| Magazine | show                   | 20:00 | 21:00 | sonore « a », sonore « b » |
			| Spécial  | special                | 20:15 | 20:45 |                            |
		Et l'événement « Spécial » prête, à la fin de sa liste, son nom au fil musical
		Quand la diffusion se déroule de 20:00 à 21:00
		Alors la diffusion a été :
			| heure | sonore | événement                     | issue  |
			| 20:00 | a      | Magazine                      | entier |
			| 20:10 | b      | Magazine                      | entier |
			| 20:20 | a      | Magazine, au nom de Spécial   | entier |
			| 20:30 | b      | Magazine, au nom de Spécial   | entier |
			| 20:40 | a      | Magazine, au nom de Spécial   | entier |
			| 20:50 | b      | Magazine                      | entier |

	Scénario: Une émission qui prête son nom le prête encore après un redémarrage du binaire
		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « f » |
			| Matinale | show                   | 20:00 | 20:30 |              |
		Et l'événement « Matinale » prête, à la fin de sa liste, son nom au fil musical
		Quand la diffusion se déroule de 20:00 à 20:10
		Et le binaire redémarre
		Et la diffusion se déroule de 20:10 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement                     | issue  |
			| 20:00 | f      | Continue, au nom de Matinale  | entier |
			| 20:10 | f      | Continue, au nom de Matinale  | entier |

	Scénario: Une émission qui prête son nom, sans rien de jouable en dessous, laisse un blanc
		Étant donné le sonore « f » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « f » |
			| Matinale | show                   | 20:00 | 20:30 |              |
		Et l'événement « Matinale » prête, à la fin de sa liste, son nom au fil musical
		Quand la diffusion se déroule de 20:00 à 20:10
		Alors la diffusion a été :
			| heure | sonore | événement | issue |
			| 20:00 | blanc  | Continue  |       |

	Scénario: Une banque sans sonore jouable est sautée, comme un sonore qui n'est pas jouable
		Étant donné une banque séquentielle « Vide » contenant « x »
		Et le sonore « x » est à l'état « disabled »
		Et le sonore « y » est à l'état « expired »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                                     |
			| Magazine | show     | 20:00 | 20:30 | banque « Vide », sonore « a », sonore « y », sonore « b » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Magazine  | entier |
			| 20:10 | b      | Magazine  | entier |
			| 20:20 | a      | Magazine  | entier |

	Scénario: Chaque occurrence d'un événement récurrent reprend sa liste au début
		Étant donné les événements :
			| nom      | priorité | début | fin   | jours               | liste                                    |
			| Matinale | show     | 07:00 | 07:20 | wednesday, thursday | sonore « a », sonore « b », sonore « c » |
		Quand la diffusion se déroule de 07:00 à 07:20
		Et la diffusion se déroule le lendemain de 07:00 à 07:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 07:00 | a      | Matinale  | entier |
			| 07:10 | b      | Matinale  | entier |
			| 07:00 | a      | Matinale  | entier |
			| 07:10 | b      | Matinale  | entier |

	# ─── Transitions ───────────────────────────────────────────

	Scénario: Le début d'un événement coupe net le sonore en cours
		Étant donné le sonore « long » dure 25 minutes
		Et les événements :
			| nom      | priorité               | début | fin   | liste           |
			| Continue | background_programming |       |       | sonore « long » |
			| Magazine | show                   | 20:00 | 20:20 | sonore « a »    |
		Quand la diffusion se déroule de 19:50 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue         |
			| 19:50 | long   | Continue  | coupé à 20:00 |
			| 20:00 | a      | Magazine  | entier        |
			| 20:10 | a      | Magazine  | entier        |

	Scénario: À la fin d'un événement sans successeur, le dernier sonore est joué jusqu'au bout
		Étant donné le sonore « long » dure 25 minutes
		Et les événements :
			| nom      | priorité               | début | fin   | liste           |
			| Continue | background_programming |       |       | sonore « f »    |
			| Magazine | show                   | 20:00 | 20:30 | sonore « long » |
		Quand la diffusion se déroule de 20:00 à 21:00
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | long   | Magazine  | entier |
			| 20:25 | long   | Magazine  | entier |
			| 20:50 | f      | Continue  | entier |

	Scénario: Un événement qui suit immédiatement coupe net le dernier sonore du précédent
		Étant donné le sonore « long » dure 25 minutes
		Et les événements :
			| nom      | priorité | début | fin   | liste           |
			| Magazine | show     | 20:00 | 20:30 | sonore « long » |
			| Journal  | show     | 20:30 | 20:50 | sonore « j »    |
		Quand la diffusion se déroule de 20:00 à 20:50
		Alors la diffusion a été :
			| heure | sonore | événement | issue         |
			| 20:00 | long   | Magazine  | entier        |
			| 20:25 | long   | Magazine  | coupé à 20:30 |
			| 20:30 | j      | Journal   | entier        |
			| 20:40 | j      | Journal   | entier        |

	Scénario: Le fil musical reprend à l'élément qui suit le dernier qu'il a joué
		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste                                       |
			| Continue | background_programming |       |       | sonore « f1 », sonore « f2 », sonore « f3 » |
			| Magazine | show                   | 20:00 | 20:20 | sonore « m »                                |
		Quand la diffusion se déroule de 19:40 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 19:40 | f1     | Continue  | entier |
			| 19:50 | f2     | Continue  | entier |
			| 20:00 | m      | Magazine  | entier |
			| 20:10 | m      | Magazine  | entier |
			| 20:20 | f3     | Continue  | entier |
			| 20:30 | f1     | Continue  | entier |

	Scénario: Une émission dont rien n'est jouable laisse la place au fil musical
		Étant donné le sonore « x » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « f » |
			| Magazine | show                   | 20:00 | 20:20 | sonore « x » |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | f      | Continue  | entier |
			| 20:10 | f      | Continue  | entier |

	# ─── Blanc ───────────────────────────────────────────────────

	Scénario: Rien à lire dans le fil musical : un blanc, et une seule alerte dans le log
		Étant donné le sonore « x » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin | liste        |
			| Continue | background_programming |       |     | sonore « x » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore  | événement | issue |
			| 20:00 | blanc   | Continue  |       |
		Et le log contient 1 alerte « blanc » pour l'événement « Continue »

	Scénario: Le blanc prend fin dès qu'un sonore redevient jouable
		Étant donné le sonore « x » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « x » |
			| Magazine | show                   | 20:10 | 20:20 | sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore  | événement | issue |
			| 20:00 | blanc   | Continue  |       |
			| 20:10 | m       | Magazine  | entier |

	# ─── Banque « ne pas répéter » (https://github.com/dascritch/machincast/issues/63) ───
	# Seuls comptent les passages joués via la banque. Les éléments sautés sont notés dans le log, en info.

	Scénario: Une banque « ne pas répéter » ne passe pas deux fois de suite dans une liste
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                                |
			| Magazine | show     | 20:00 | 20:30 | banque « Jingles », banque « Jingles », sonore « a » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j1     | Magazine  | entier |
			| 20:10 | a      | Magazine  | entier |
			| 20:20 | j2     | Magazine  | entier |
		Et le log contient 1 info « élément sauté » pour l'événement « Magazine » et la banque « Jingles »

	Scénario: Sans la marque, la même liste fait passer la banque deux fois de suite
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                                |
			| Magazine | show     | 20:00 | 20:30 | banque « Jingles », banque « Jingles », sonore « a » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j1     | Magazine  | entier |
			| 20:10 | j2     | Magazine  | entier |
			| 20:20 | a      | Magazine  | entier |
		Et le log ne contient aucune info « élément sauté »

	Scénario: Quand la liste boucle, sa première ligne ne rappelle pas la banque de sa dernière
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                                |
			| Magazine | show     | 20:00 | 20:40 | banque « Jingles », sonore « a », banque « Jingles » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j1     | Magazine  | entier |
			| 20:10 | a      | Magazine  | entier |
			| 20:20 | j2     | Magazine  | entier |
			| 20:30 | a      | Magazine  | entier |

	Scénario: La banque en fin d'un événement ne passe pas au début du suivant
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                            |
			| Continue | background_programming |       |       | sonore « f », banque « Jingles » |
			| Magazine | show                   | 20:20 | 20:40 | banque « Jingles », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | f      | Continue  | entier |
			| 20:10 | j1     | Continue  | entier |
			| 20:20 | m      | Magazine  | entier |
			| 20:30 | j2     | Magazine  | entier |
		Et le log contient 1 info « élément sauté » pour l'événement « Magazine » et la banque « Jingles »

	Scénario: Un sonore de la banque placé directement dans la liste ne compte pas
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité | début | fin   | liste                             |
			| Magazine | show     | 20:00 | 20:20 | sonore « j2 », banque « Jingles » |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j2     | Magazine  | entier |
			| 20:10 | j1     | Magazine  | entier |
		Et le log ne contient aucune info « élément sauté »

	Scénario: Un passage coupé net compte aussi
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                            |
			| Continue | background_programming |       |       | banque « Jingles », sonore « f » |
			| Magazine | show                   | 20:05 | 20:35 | banque « Jingles », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:35
		Alors la diffusion a été :
			| heure | sonore | événement | issue         |
			| 20:00 | j1     | Continue  | coupé à 20:05 |
			| 20:05 | m      | Magazine  | entier        |
			| 20:15 | j2     | Magazine  | entier        |
			| 20:25 | m      | Magazine  | entier        |

	Scénario: Après un redémarrage du binaire, la règle tient, puisqu'elle se lit dans l'airplay
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité               | début | fin | liste                                                |
			| Continue | background_programming |       |     | banque « Jingles », banque « Jingles », sonore « f » |
		Quand la diffusion se déroule de 20:00 à 20:10
		Et le binaire redémarre
		Et la diffusion se déroule de 20:10 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j1     | Continue  | entier |
			| 20:10 | f      | Continue  | entier |
			| 20:20 | j2     | Continue  | entier |

	Scénario: Une émission dont il ne reste que la banque sautée se termine, et le fil musical reprend
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                            |
			| Continue | background_programming |       |       | banque « Jingles », sonore « f » |
			| Magazine | show                   | 20:10 | 20:40 | banque « Jingles »               |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j1     | Continue  | entier |
			| 20:10 | f      | Continue  | entier |
			| 20:20 | j2     | Continue  | entier |
			| 20:30 | f      | Continue  | entier |
		Et le log contient 1 info « élément sauté » pour l'événement « Magazine » et la banque « Jingles »
		Et le log contient 1 alerte « événement terminé plus tôt » pour l'événement « Magazine »

	Scénario: Une émission terminée pour une autre raison ne donne pas l'alerte de la banque sautée
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et le sonore « x » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                            |
			| Continue | background_programming |       |       | banque « Jingles », sonore « f » |
			| Magazine | show                   | 20:10 | 20:30 | sonore « x »                     |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | j1     | Continue  | entier |
			| 20:10 | f      | Continue  | entier |
		Et le log ne contient aucune alerte « événement terminé plus tôt »

	Scénario: Un fil musical dont il ne reste que la banque sautée se tait, avec une alerte
		Étant donné une banque séquentielle « Jingles » contenant « j1 », « j2 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et les événements :
			| nom      | priorité               | début | fin | liste              |
			| Continue | background_programming |       |     | banque « Jingles » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore  | événement | issue  |
			| 20:00 | j1      | Continue  | entier |
			| 20:10 | blanc   | Continue  |        |
		Et le log contient 1 alerte « blanc » pour l'événement « Continue »
		Et le log contient 1 info « élément sauté » pour l'événement « Continue » et la banque « Jingles »
		Et le log ne contient aucune alerte « événement terminé plus tôt »

	Plan du scénario: À l'édition d'un événement, les appels de la banque qui seront ignorés sont signalés
		Étant donné une banque séquentielle « Jingles » contenant « j1 »
		Et la banque « Jingles » est marquée « ne pas répéter »
		Et une banque séquentielle « Titres » contenant « t1 »
		Quand la liste « <liste> » est vérifiée pour un événement qui <boucle>
		Alors les lignes signalées sont « <lignes> »

		Exemples:
			| liste                            | boucle        | lignes |
			| Jingles, Titres, Jingles         | ne boucle pas |        |
			| Jingles, Jingles, Titres         | ne boucle pas | 2      |
			| Jingles, Jingles, Jingles        | ne boucle pas | 2, 3   |
			| Jingles, Titres, Jingles         | boucle        | 1      |
			| Titres, Titres, sonore           | boucle        |        |
			| Jingles                          | boucle        | 1      |
			| Jingles                          | ne boucle pas |        |
			| sonore, Jingles, Jingles, sonore | boucle        | 3      |

	# ─── Séquences (https://github.com/dascritch/machincast/issues/99) ───
	# Une séquence joue ses éléments dans l'ordre, et se comporte, pour les transitions, comme un seul sonore.

	Scénario: Une séquence joue ses éléments dans l'ordre, chaque banque fait jouer un seul sonore
		Étant donné une banque séquentielle « Pubs » contenant « p1 », « p2 », « p3 »
		Et une banque séquentielle « Station » contenant « s1 »
		Et une séquence « Passage pub » jouant sonore « debut-pub », banque « Pubs », banque « Pubs », sonore « fin-pub », banque « Station »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                                |
			| Magazine | show     | 20:00 | 21:10 | sonore « m », séquence « Passage pub », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 21:10
		Alors la diffusion a été :
			| heure | sonore    | événement | issue  |
			| 20:00 | m         | Magazine  | entier |
			| 20:10 | debut-pub | Magazine  | entier |
			| 20:20 | p1        | Magazine  | entier |
			| 20:30 | p2        | Magazine  | entier |
			| 20:40 | fin-pub   | Magazine  | entier |
			| 20:50 | s1        | Magazine  | entier |
			| 21:00 | m         | Magazine  | entier |

	Scénario: Dans une séquence, une banque « ne pas répéter » ne passe pas deux fois de suite
		Étant donné une banque séquentielle « Pubs » contenant « p1 », « p2 », « p3 »
		Et la banque « Pubs » est marquée « ne pas répéter »
		Et une séquence « Passage pub » jouant sonore « debut-pub », banque « Pubs », banque « Pubs », sonore « fin-pub »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                  |
			| Magazine | show     | 20:00 | 20:40 | séquence « Passage pub », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore    | événement | issue  |
			| 20:00 | debut-pub | Magazine  | entier |
			| 20:10 | p1        | Magazine  | entier |
			| 20:20 | fin-pub   | Magazine  | entier |
			| 20:30 | m         | Magazine  | entier |
		Et le log contient 1 info « élément sauté » pour l'événement « Magazine » et la banque « Pubs »

	Scénario: Une banque « ne pas répéter » qui finit l'événement ne commence pas la séquence qui suit
		Étant donné une banque séquentielle « Station » contenant « s1 », « s2 »
		Et la banque « Station » est marquée « ne pas répéter »
		Et une séquence « Habillage » jouant banque « Station », sonore « h »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                      |
			| Magazine | show     | 20:00 | 20:30 | banque « Station », séquence « Habillage » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | s1     | Magazine  | entier |
			| 20:10 | h      | Magazine  | entier |
			| 20:20 | s2     | Magazine  | entier |

	Scénario: Un élément non jouable de la séquence est ignoré
		Étant donné une banque séquentielle « Vide » contenant « x »
		Et le sonore « x » est à l'état « disabled »
		Et le sonore « y » est à l'état « expired »
		Et une séquence « Trio » jouant sonore « a », banque « Vide », sonore « y », sonore « b »
		Et les événements :
			| nom      | priorité | début | fin   | liste                           |
			| Magazine | show     | 20:00 | 20:30 | séquence « Trio », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Magazine  | entier |
			| 20:10 | b      | Magazine  | entier |
			| 20:20 | m      | Magazine  | entier |

	Scénario: Une séquence dont rien n'est jouable est sautée, comme une banque vide
		Étant donné une banque séquentielle « Vide » contenant « x »
		Et le sonore « x » est à l'état « disabled »
		Et le sonore « y » est à l'état « expired »
		Et une séquence « Muette » jouant banque « Vide », sonore « y »
		Et les événements :
			| nom      | priorité | début | fin   | liste                             |
			| Magazine | show     | 20:00 | 20:20 | séquence « Muette », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | m      | Magazine  | entier |
			| 20:10 | m      | Magazine  | entier |

	Scénario: Une séquence vide, à compléter plus tard, est sautée sans bloquer l'événement
		https://github.com/dascritch/machincast/issues/138

		Étant donné une séquence vide « À compléter »
		Et les événements :
			| nom      | priorité | début | fin   | liste                                  |
			| Magazine | show     | 20:00 | 20:20 | séquence « À compléter », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | m      | Magazine  | entier |
			| 20:10 | m      | Magazine  | entier |

	Scénario: Un événement supprimé ne joue plus
		https://github.com/dascritch/machincast/issues/267

		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « f » |
			| Magazine | show                   | 20:00 | 20:20 | sonore « m » |
		Et l'événement « Magazine » est supprimé depuis l'interface
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | f      | Continue  | entier |
			| 20:10 | f      | Continue  | entier |

	Scénario: Une émission vide, à compléter plus tard, laisse jouer le fil musical
		https://github.com/dascritch/machincast/issues/140

		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « m » |
			| Magazine | show                   | 20:00 | 20:20 |              |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | m      | Continue  | entier |
			| 20:10 | m      | Continue  | entier |

	Scénario: Une émission vide qui commence pendant un sonore du fil musical ne le coupe pas
		https://github.com/dascritch/machincast/issues/253 : l'émission vide laisse l'antenne au fil musical, sans couper
		son sonore en cours pour en relancer un autre.

		Étant donné les événements :
			| nom      | priorité               | début | fin   | liste        |
			| Continue | background_programming |       |       | sonore « m » |
			| Magazine | show                   | 20:05 | 20:20 |              |
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | m      | Continue  | entier |
			| 20:10 | m      | Continue  | entier |

	Scénario: À la fin d'un événement sans successeur, la séquence est jouée jusqu'au bout
		Étant donné une séquence « Trio » jouant sonore « t1 », sonore « t2 », sonore « t3 »
		Et les événements :
			| nom      | priorité               | début | fin   | liste             |
			| Continue | background_programming |       |       | sonore « f »      |
			| Magazine | show                   | 20:00 | 20:15 | séquence « Trio » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | t1     | Magazine  | entier |
			| 20:10 | t2     | Magazine  | entier |
			| 20:20 | t3     | Magazine  | entier |
			| 20:30 | f      | Continue  | entier |

	Scénario: Un événement qui commence coupe net la séquence : ses éléments restants ne sont pas joués
		Étant donné une séquence « Trio » jouant sonore « t1 », sonore « t2 », sonore « t3 »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                           |
			| Continue | background_programming |       |       | séquence « Trio », sonore « f » |
			| Magazine | show                   | 20:15 | 20:25 | sonore « m »                    |
		Quand la diffusion se déroule de 20:00 à 20:45
		Alors la diffusion a été :
			| heure | sonore | événement | issue         |
			| 20:00 | t1     | Continue  | entier        |
			| 20:10 | t2     | Continue  | coupé à 20:15 |
			| 20:15 | m      | Magazine  | entier        |
			| 20:25 | f      | Continue  | entier        |
			| 20:35 | t1     | Continue  | entier        |

	Scénario: Après une séquence jouée en entier, le fil musical reprend à l'élément qui la suit
		Étant donné une séquence « Duo » jouant sonore « d1 », sonore « d2 »
		Et les événements :
			| nom      | priorité               | début | fin | liste                          |
			| Continue | background_programming |       |     | séquence « Duo », sonore « f » |
		Quand la diffusion se déroule de 20:00 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | d1     | Continue  | entier |
			| 20:10 | d2     | Continue  | entier |
			| 20:20 | f      | Continue  | entier |
			| 20:30 | d1     | Continue  | entier |

	Scénario: Après un redémarrage du binaire, la séquence reprend là où elle en était
		Étant donné une séquence « Trio » jouant sonore « t1 », sonore « t2 », sonore « t3 »
		Et les événements :
			| nom      | priorité               | début | fin | liste                           |
			| Continue | background_programming |       |     | séquence « Trio », sonore « f » |
		Quand la diffusion se déroule de 20:00 à 20:10
		Et le binaire redémarre
		Et la diffusion se déroule de 20:10 à 20:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | t1     | Continue  | entier |
			| 20:10 | t2     | Continue  | entier |
			| 20:20 | t3     | Continue  | entier |
			| 20:30 | f      | Continue  | entier |

	Scénario: Une même séquence sert dans plusieurs événements, et l'événement qui commence l'emporte sur celle du fil
		Étant donné une séquence « Duo » jouant sonore « d1 », sonore « d2 »
		Et les événements :
			| nom      | priorité               | début | fin   | liste                          |
			| Continue | background_programming |       |       | sonore « f », séquence « Duo » |
			| Magazine | show                   | 20:20 | 20:40 | séquence « Duo », sonore « m » |
		Quand la diffusion se déroule de 20:00 à 20:50
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | f      | Continue  | entier |
			| 20:10 | d1     | Continue  | entier |
			| 20:20 | d1     | Magazine  | entier |
			| 20:30 | d2     | Magazine  | entier |
			| 20:40 | f      | Continue  | entier |

	# ─── Avant le choix, un plugin ─────────────────────────────

	Scénario: Un plugin fait passer un sonore d'une banque avant le sonore choisi, sans faire avancer la liste
		https://github.com/dascritch/machincast/issues/640 : le plugin des scénarios fait passer la banque quand elle n'a
		pas joué depuis 20 minutes, avec le début de son dernier passage que lui donne le point.

		Étant donné une banque séquentielle « Station » contenant « id1 », « id2 »
		Et les événements :
			| nom      | priorité               | début | fin | liste                                    |
			| Continue | background_programming |       |     | sonore « a », sonore « b », sonore « c » |
		Et un plugin qui fait passer la banque « Station » quand elle n'a pas joué depuis 20 minutes
		Quand la diffusion se déroule de 20:00 à 21:00
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | id1    | Continue  | entier |
			| 20:10 | a      | Continue  | entier |
			| 20:20 | id2    | Continue  | entier |
			| 20:30 | b      | Continue  | entier |
			| 20:40 | id1    | Continue  | entier |
			| 20:50 | c      | Continue  | entier |
		Et le plugin a vu le candidat « a » avant le premier « id1 », dans « Continue »

	Scénario: La suite d'une séquence ne demande pas le plugin : seul son premier sonore le demande
		Étant donné une banque séquentielle « Station » contenant « id1 », « id2 »
		Et une séquence « Pub » jouant sonore « p1 », sonore « p2 »
		Et les événements :
			| nom      | priorité               | début | fin | liste                          |
			| Continue | background_programming |       |     | séquence « Pub », sonore « a » |
		Et un plugin qui fait passer la banque « Station » quand elle n'a pas joué depuis 20 minutes
		Quand la diffusion se déroule de 20:00 à 20:50
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | id1    | Continue  | entier |
			| 20:10 | p1     | Continue  | entier |
			| 20:20 | p2     | Continue  | entier |
			| 20:30 | id2    | Continue  | entier |
			| 20:40 | a      | Continue  | entier |

	Scénario: Une banque suivie par un plugin l'est par son nom, même renommée en cours de diffusion
		https://github.com/dascritch/machincast/issues/1155 : le plugin déclare le nom de la banque ; l'ordonnanceur la
		cherche à chaque choix, et donne son dernier passage, avec les sonores prévus.

		Étant donné une banque séquentielle « Jingles » contenant « id1 », « id2 »
		Et les événements :
			| nom      | priorité               | début | fin | liste                                    |
			| Continue | background_programming |       |     | sonore « a », sonore « b », sonore « c » |
		Et un plugin qui fait passer la banque « Station » quand elle n'a pas joué depuis 20 minutes
		Quand la diffusion se déroule de 20:00 à 20:10
		Et la banque « Jingles » s'appelle désormais « Station »
		Et la diffusion se déroule de 20:10 à 20:50
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Continue  | entier |
			| 20:10 | id1    | Continue  | entier |
			| 20:20 | b      | Continue  | entier |
			| 20:30 | id2    | Continue  | entier |
			| 20:40 | c      | Continue  | entier |

	Scénario: Une banque sans sonore jouable laisse passer le sonore choisi
		Étant donné une banque séquentielle « Vide » contenant « v1 »
		Et le sonore « v1 » est à l'état « disabled »
		Et les événements :
			| nom      | priorité               | début | fin | liste                      |
			| Continue | background_programming |       |     | sonore « a », sonore « b » |
		Et un plugin qui fait passer la banque « Vide » quand elle n'a pas joué depuis 20 minutes
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Continue  | entier |
			| 20:10 | b      | Continue  | entier |

	Scénario: Une banque qui n'existe pas laisse passer le sonore choisi
		https://github.com/dascritch/machincast/issues/1155

		Étant donné les événements :
			| nom      | priorité               | début | fin | liste                      |
			| Continue | background_programming |       |     | sonore « a », sonore « b » |
		Et un plugin qui répond toujours la banque 999999
		Quand la diffusion se déroule de 20:00 à 20:20
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Continue  | entier |
			| 20:10 | b      | Continue  | entier |

	# ─── Session rejouée (https://github.com/dascritch/machincast/issues/692) ───

	Scénario: Une occurrence qui rejoue les mêmes sonores les joue dans le même ordre, sous le nom de la session rejouée
		Étant donné une banque séquentielle « Titres » contenant « t1 », « t2 », « t3 »
		Et les événements :
			| nom         | priorité | début | fin   | liste                                                                      |
			| Magazine    | show     | 20:00 | 20:40 | sonore « jingle », banque « Titres », sonore « jingle », banque « Titres » |
			| Rediffusion | show     | 22:00 | 22:40 |                                                                            |
		Et un plugin qui fait rejouer à « Rediffusion » la session du jour de « Magazine », ses mêmes sonores
		Quand la diffusion se déroule de 20:00 à 20:40
		Et la diffusion se déroule de 22:00 à 22:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | jingle | Magazine  | entier |
			| 20:10 | t1     | Magazine  | entier |
			| 20:20 | jingle | Magazine  | entier |
			| 20:30 | t2     | Magazine  | entier |
			| 22:00 | jingle | Magazine  | entier |
			| 22:10 | t1     | Magazine  | entier |
			| 22:20 | jingle | Magazine  | entier |
			| 22:30 | t2     | Magazine  | entier |

	Scénario: Une occurrence qui rejoue la liste de la session la tire de nouveau
		Étant donné une banque séquentielle « Titres » contenant « t1 », « t2 », « t3 »
		Et les événements :
			| nom         | priorité | début | fin   | liste                                                                      |
			| Magazine    | show     | 20:00 | 20:40 | sonore « jingle », banque « Titres », sonore « jingle », banque « Titres » |
			| Rediffusion | show     | 22:00 | 22:40 |                                                                            |
		Et un plugin qui fait rejouer à « Rediffusion » la session du jour de « Magazine », sa liste
		Quand la diffusion se déroule de 20:00 à 20:40
		Et la diffusion se déroule de 22:00 à 22:40
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | jingle | Magazine  | entier |
			| 20:10 | t1     | Magazine  | entier |
			| 20:20 | jingle | Magazine  | entier |
			| 20:30 | t2     | Magazine  | entier |
			| 22:00 | jingle | Magazine  | entier |
			| 22:10 | t3     | Magazine  | entier |
			| 22:20 | jingle | Magazine  | entier |
			| 22:30 | t1     | Magazine  | entier |

	Scénario: Les mêmes sonores sautent un stream et un sonore devenu injouable, reprennent après un redémarrage, puis se terminent
		Étant donné les événements :
			| nom         | priorité               | début | fin   | liste                                                    |
			| Continue    | background_programming |       |       | sonore « f »                                             |
			| Magazine    | show                   | 20:00 | 20:40 | sonore « a », sonore « direct », sonore « b », sonore « c » |
			| Rediffusion | show                   | 22:00 | 23:00 |                                                          |
		Et le sonore « direct » est un stream
		Et un plugin qui fait rejouer à « Rediffusion » la session du jour de « Magazine », ses mêmes sonores
		Quand la diffusion se déroule de 20:00 à 20:40
		Et le sonore « b » est à l'état « disabled »
		Et la diffusion se déroule de 22:00 à 22:10
		Et le binaire redémarre
		Et la diffusion se déroule de 22:10 à 22:30
		Alors la diffusion a été :
			| heure | sonore | événement | issue  |
			| 20:00 | a      | Magazine  | entier |
			| 20:10 | direct | Magazine  | entier |
			| 20:20 | b      | Magazine  | entier |
			| 20:30 | c      | Magazine  | entier |
			| 22:00 | a      | Magazine  | entier |
			| 22:10 | c      | Magazine  | entier |
			| 22:20 | f      | Continue  | entier |
