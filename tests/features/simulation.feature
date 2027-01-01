# language: fr
Fonctionnalité: Mode simulation de Machin player
	En tant que programmateur de l'antenne,
	je veux que le binaire simule ce qu'il diffuserait entre deux dates,
	afin que je vérifie une grille avant sa mise à l'antenne.

	https://github.com/dascritch/machincast/issues/21, spec § 5.5. La simulation lit la base dans une seule
	transaction en lecture seule : PostgreSQL y refuse toute écriture. Les passages, le log et les expirations
	simulés restent en mémoire. Aucun son n'est joué : la diffusion avance d'échéance en échéance, à l'horloge de la
	simulation. Les durées sont celles de la base : les sonores des scénarios y durent une minute.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et des sorties de simulation dans un répertoire temporaire, avec le texte public « Radio Exemple »

	# ─── Ce qui serait diffusé ─────────────────────────────────

	Scénario: La simulation donne ce qui serait diffusé, sans rien écrire en base
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:05 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:01:00 | 2026-10-20 20:02:00 | f2    |
			| 2026-10-20 20:02:00 | 2026-10-20 20:03:00 | f1    |
			| 2026-10-20 20:03:00 | 2026-10-20 20:04:00 | f2    |
			| 2026-10-20 20:04:00 | 2026-10-20 20:05:00 | f1    |
		Et la base n'a pas changé

	Scénario: Un passage joué au nom d'une émission a l'émission pour événement
		https://github.com/dascritch/machincast/issues/399 : l'émission vide prête son nom au fil musical.

		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et l'émission « Matinale » de 20:01 à 20:03, sans élément
		Et l'événement « Matinale » prête, à la fin de sa liste, son nom au fil musical
		Quand je simule la diffusion du « 2026-10-14 20:00 » au « 2026-10-14 20:04 »
		Alors la simulation donne les passages, avec leur événement :
			| starts_at           | title | event    |
			| 2026-10-14 20:00:00 | f1    | Continue |
			| 2026-10-14 20:01:00 | f2    | Matinale |
			| 2026-10-14 20:02:00 | f1    | Matinale |
			| 2026-10-14 20:03:00 | f2    | Continue |

	Scénario: Pendant la simulation, PostgreSQL refuse toute écriture
		Quand une écriture dans le log est tentée pendant une simulation
		Alors PostgreSQL la refuse, la transaction étant en lecture seule

	Scénario: La simulation ne joue aucun son, même sans sortie audio disponible
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et chaque sonore dure 1 minute
		Et aucune sortie audio ne peut être créée
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne 2 passages

	# ─── État de départ et état en mémoire ─────────────────────

	Scénario: L'état de départ est lu dans l'airplay
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 », « f3 »
		Et chaque sonore dure 1 minute
		Et « f2 » a été joué dans le fil « Continue » le « 2026-10-19 08:00 »
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les titres « f3 », « f1 »

	Scénario: Les cycles aléatoires suivent les passages simulés, tenus en mémoire
		Étant donné le fil musical permanent « Continue », avec la banque aléatoire « Rotation » des sonores « a », « b », « c »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:06 », avec la graine 3
		Alors chaque tranche de 3 passages joue « a », « b » et « c », chacun une fois

	Scénario: Avec la même graine, la simulation donne le même résultat
		Étant donné le fil musical permanent « Continue », avec la banque aléatoire « Rotation » des sonores « a », « b », « c », « d », « e »
		Et chaque sonore dure 1 minute
		Quand je simule deux fois la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:10 », avec la graine 7
		Alors les deux simulations donnent les mêmes passages

	Scénario: Le maximum de lectures compte les passages simulés, et l'expiration reste en mémoire
		Étant donné le fil musical permanent « Continue », avec les sonores « annonce », « f1 »
		Et chaque sonore dure 1 minute
		Et le sonore « annonce » a un maximum de 2 lectures
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:06 »
		Alors la simulation donne les titres « annonce », « f1 », « annonce », « f1 », « f1 », « f1 »
		Et la simulation a consigné 1 info « sonore expiré »
		Et le sonore « annonce » est toujours à l'état « active » en base

	Scénario: Le maximum de lectures compte aussi les diffusions que l'airplay n'a plus
		https://github.com/dascritch/machincast/issues/1301 : la purge les a effacées.
		Étant donné le fil musical permanent « Continue », avec les sonores « annonce », « f1 »
		Et chaque sonore dure 1 minute
		Et le sonore « annonce » a un maximum de 5 lectures
		Et le sonore « annonce » a déjà 4 diffusions, sorties de l'airplay
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:04 »
		Alors la simulation donne les titres « annonce », « f1 », « f1 », « f1 »
		Et le sonore « annonce » est toujours à l'état « active » en base

	Scénario: Une banque « ne pas répéter » ne passe pas deux fois de suite, d'après l'airplay puis les passages simulés
		Étant donné la banque séquentielle « Jingles » des sonores « j1 », « j2 », marquée « ne pas répéter »
		Et le fil musical permanent « Continue », avec la banque « Jingles », la banque « Jingles » et le sonore « f »
		Et chaque sonore dure 1 minute
		Et « j1 » a été joué via la banque « Jingles » le « 2026-10-19 08:00 »
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:03 »
		Alors la simulation donne les titres « f », « j2 », « f »
		Et la simulation a consigné 3 info « élément sauté »
		Et la base n'a pas changé

	Scénario: Une séquence est simulée comme à la diffusion, et ses sorties la masquent par son nom public
		Étant donné la banque « Spots » des sonores « a », « b », de nom public « Publicité »
		Et la séquence « Pub », qui appelle deux fois la banque « Spots », de nom public « Vous écoutez Radio Thune », masquée
		Et le fil musical permanent « Continue », avec la séquence « Pub » et le sonore « f »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:04 »
		Alors la simulation donne les titres « a », « b », « f », « a »
		Et les sorties de la simulation montrent « f », mais pas « b », remplacé par « Vous écoutez Radio Thune »
		Et le CSV de la simulation nomme la séquence « Pub » pour 3 passages
		Et le CSV de la simulation garde le titre « b » et donne « Vous écoutez Radio Thune » comme texte public

	Scénario: Les sorties de la simulation mettent en forme l'artiste et le titre comme le nom public d'une banque le demande
		https://github.com/dascritch/machincast/issues/170

		Étant donné la banque « Spots » des sonores « a », « b », de nom public « ♪ {titre} ♪ »
		Et le fil musical permanent « Continue », avec la banque « Spots » et le sonore « f »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:04 »
		Alors la simulation donne les titres « a », « f », « b », « f »
		Et le CSV de la simulation garde le titre « b » et donne « ♪ b ♪ » comme texte public

	Scénario: Les sorties de la simulation suivent le format général, comme l'antenne
		Étant donné le format général « ~ {titre} ~ » des sonores
		Et la banque « Spots » des sonores « a », « b », de nom public « Pubs »
		Et le fil musical permanent « Continue », avec la banque « Spots » et le sonore « f »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:04 »
		Alors la simulation donne les titres « a », « f », « b », « f »
		Et le CSV de la simulation garde le titre « b » et donne « ~ b ~ » comme texte public

	# ─── Grille ────────────────────────────────────────────────

	Scénario: Une émission coupe net à son heure, puis son dernier sonore va jusqu'au bout
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et l'émission « Flash » du « 2026-10-20 20:02:30 » au « 2026-10-20 20:04:00 », avec le sonore « m »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:06 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:01:00 | 2026-10-20 20:02:00 | f1    |
			| 2026-10-20 20:02:00 | 2026-10-20 20:02:30 | f1    |
			| 2026-10-20 20:02:30 | 2026-10-20 20:03:30 | m     |
			| 2026-10-20 20:03:30 | 2026-10-20 20:04:30 | m     |
			| 2026-10-20 20:04:30 | 2026-10-20 20:05:30 | f1    |
			| 2026-10-20 20:05:30 | 2026-10-20 20:06:00 | f1    |

	Scénario: Les crossfades sont simulés
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 10 seconde de crossfade de début et de fin
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:00:50 | 2026-10-20 20:01:50 | f2    |
			| 2026-10-20 20:01:40 | 2026-10-20 20:02:00 | f1    |

	Scénario: Les crossfades qu'une banque impose sont simulés
		https://github.com/dascritch/machincast/issues/143

		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et la banque « Titres » impose 10 seconde de crossfade de début
		Et la banque « Titres » applique à défaut 20 seconde de crossfade de fin
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:00:50 | 2026-10-20 20:01:50 | f2    |
			| 2026-10-20 20:01:40 | 2026-10-20 20:02:00 | f1    |

	Scénario: Les crossfades par défaut de la configuration sont simulés
		https://github.com/dascritch/machincast/issues/145

		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et les crossfades par défaut de la configuration sont de 10 seconde au début et de 10 à la fin
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:00:50 | 2026-10-20 20:01:50 | f2    |
			| 2026-10-20 20:01:40 | 2026-10-20 20:02:00 | f1    |

	# ─── Détection de silence (https://github.com/dascritch/machincast/issues/146) ───
	# Un sonore est joué entre son début et sa fin détectés s'il active la détection de silence, ou si la banque qui
	# l'a fourni l'active. La fin détectée se compte depuis la fin du fichier.

	Scénario: Une banque qui active la détection de silence joue ses sonores sans leurs silences
		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 5 secondes de silence détecté au début et 10 à la fin
		Et la banque « Titres » active la détection de silence
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:00:45 | f1    |
			| 2026-10-20 20:00:45 | 2026-10-20 20:01:30 | f2    |
			| 2026-10-20 20:01:30 | 2026-10-20 20:02:00 | f1    |

	Scénario: Sans détection de silence, ni par la banque ni par le sonore, les sonores sont joués en entier
		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 5 secondes de silence détecté au début et 10 à la fin
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:01:00 | 2026-10-20 20:02:00 | f2    |

	Scénario: Un sonore qui active la détection de silence est joué sans ses silences, avec ou sans banque
		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 5 secondes de silence détecté au début et 10 à la fin
		Et le sonore « f2 » active la détection de silence
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:03 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:01:00 | 2026-10-20 20:01:45 | f2    |
			| 2026-10-20 20:01:45 | 2026-10-20 20:02:45 | f1    |
			| 2026-10-20 20:02:45 | 2026-10-20 20:03:00 | f2    |

	Scénario: Un sonore placé directement dans un événement suit son propre réglage de détection de silence
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 5 secondes de silence détecté au début et 10 à la fin
		Et le sonore « f1 » active la détection de silence
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:00:45 | f1    |
			| 2026-10-20 20:00:45 | 2026-10-20 20:01:45 | f2    |
			| 2026-10-20 20:01:45 | 2026-10-20 20:02:00 | f1    |

	Scénario: Les crossfades se placent autour des silences détectés, selon les positions par défaut
		Par défaut, le fade-in se termine au début détecté et le fade-out commence à la fin détectée
		(https://github.com/dascritch/machincast/issues/234) : les fondus de 10 secondes débordent des silences de 5 et 10
		secondes, et la lecture va d'un bout à l'autre du fichier. Le fade-in joué de « f2 » ne dure que 5 secondes : il
		démarre 5 secondes avant la fin de « f1 » (https://github.com/dascritch/machincast/issues/823). Les positions elles-mêmes sont essayées dans
		fade_position.feature.

		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 5 secondes de silence détecté au début et 10 à la fin
		Et chaque sonore a 10 seconde de crossfade de début et de fin
		Et la banque « Titres » active la détection de silence
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1    |
			| 2026-10-20 20:00:55 | 2026-10-20 20:01:55 | f2    |
			| 2026-10-20 20:01:50 | 2026-10-20 20:02:00 | f1    |

	Plan du scénario: Un côté sans silence détecté n'est pas rogné, et des silences qui couvrent tout le sonore sont ignorés
		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a <silences>
		Et la banque « Titres » active la détection de silence
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02:30 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title |
			| 2026-10-20 20:00:00 | <fin_f1>            | f1    |
			| <fin_f1>            | <fin_f2>            | f2    |
			| <fin_f2>            | 2026-10-20 20:02:30 | f1    |

		Exemples:
			| silences                                                  | fin_f1              | fin_f2              |
			| aucun silence détecté                                     | 2026-10-20 20:01:00 | 2026-10-20 20:02:00 |
			| 5 secondes de silence détecté au début, et aucun à la fin | 2026-10-20 20:00:55 | 2026-10-20 20:01:50 |
			| 30 secondes de silence détecté au début et 30 à la fin    | 2026-10-20 20:01:00 | 2026-10-20 20:02:00 |
			| 40 secondes de silence détecté au début et 30 à la fin    | 2026-10-20 20:01:00 | 2026-10-20 20:02:00 |

	Scénario: Un stream simulé dure jusqu'à la fin de son événement, sans contacter le flux
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et le stream « Direct » à l'adresse « http://127.0.0.1:9/aucun-flux »
		Et l'émission « Direct » du « 2026-10-20 20:01:00 » au « 2026-10-20 20:03:00 », avec le sonore « Direct »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:04 »
		Alors la simulation donne les passages :
			| starts_at           | ends_at             | title  |
			| 2026-10-20 20:00:00 | 2026-10-20 20:01:00 | f1     |
			| 2026-10-20 20:01:00 | 2026-10-20 20:03:00 | Direct |
			| 2026-10-20 20:03:00 | 2026-10-20 20:04:00 | f1     |

	# ─── Montage, pour l'export en son (https://github.com/dascritch/machincast/issues/107) ───
	# Le montage dit ce que l'antenne aurait fait entendre, en secondes depuis le début de la période. L'export en son qui le
	# lit est essayé dans simulation_sound.feature.

	Scénario: Le montage donne les fondus de chaque sonore, et une coupure nette l'arrête à son instant
		Le premier sonore n'a pas de fade-in, rien ne le précède ; celui que l'émission coupe garde ses fondus, sans les
		finir.

		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et l'émission « Flash » du « 2026-10-20 20:02:00 » au « 2026-10-20 20:02:30 », avec le sonore « m »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 10 seconde de crossfade de début et de fin
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02:20 »
		Alors le montage de la simulation donne :
			| sonore | début | durée | volumes             |
			| f1     | 0     | 60    | 0:1 50:1 60:0       |
			| f2     | 50    | 60    | 0:0 10:1 50:1 60:0  |
			| f1     | 100   | 20    | 0:0 10:1 50:1 60:0  |
			| m      | 120   | 20    | 0:1 50:1 60:0       |

	Scénario: Le montage donne où la lecture commence dans un sonore rogné
		Étant donné le fil musical permanent « Continue », avec la banque séquentielle « Titres » des sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et chaque sonore a 5 secondes de silence détecté au début et 10 à la fin
		Et la banque « Titres » active la détection de silence
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:01 »
		Alors le montage de la simulation donne :
			| sonore | début | durée | dans le fichier | volumes |
			| f1     | 0     | 45    | 5               | 0:1     |
			| f2     | 45    | 15    | 5               | 0:1     |

	Scénario: Le montage donne le gain et les effets que les plugins donnent à un sonore, comme à l'antenne
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et chaque sonore dure 1 minute
		Et un plugin qui donne à chaque sonore un gain de -6 dB, et l'effet « audioecho »
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:01 »
		Alors le montage de la simulation donne :
			| sonore | début | durée | volumes | gain | effets    |
			| f1     | 0     | 60    | 0:1     | -6   | audioecho |

	Scénario: Le montage dit la place d'un stream, sans son adresse
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et le stream « Direct » à l'adresse « http://127.0.0.1:9/aucun-flux »
		Et l'émission « Direct » du « 2026-10-20 20:01:00 » au « 2026-10-20 20:03:00 », avec le sonore « Direct »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:04 »
		Alors le montage de la simulation donne :
			| sonore | début | durée | volumes |
			| f1     | 0     | 60    | 0:1     |
			| stream | 60    | 120   | 0:1     |
			| f1     | 180   | 60    | 0:1     |

	# ─── Sorties ───────────────────────────────────────────────

	Scénario: Les sorties sont nommées par défaut « simulation » suivi des dates, pour toute la période
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et le masquage de tous les sonores
		Quand je simule la diffusion du « 2026-10-20 23:58 » au « 2026-10-21 00:02 »
		Alors la simulation a écrit « simulation-2026-10-20T2358-2026-10-21T0002 » en .csv, .pls, .html et .json
		Et le CSV de la simulation a 4 lignes de passage, sur les deux jours
		Et la playlist de la simulation compte 4 entrées
		Et la page de la simulation montre l'emplacement de chaque fichier joué

	Scénario: Les sorties de la simulation masquent l'artiste et le titre comme la page publique, et donnent l'emplacement
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et le masquage du sonore « f2 »
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors les sorties de la simulation montrent « f1 », mais pas « f2 », remplacé par « Radio Exemple »
		Et les sorties de la simulation donnent l'emplacement des fichiers de « f1 » et de « f2 »

	Scénario: La simulation lit la grille une seule fois, sans la relire à chaque passage
		https://github.com/dascritch/machincast/issues/879 : en lecture seule, la grille ne change pas pendant la
		simulation ; la relire à chaque pas coûtait plusieurs milliers de requêtes pour une journée.

		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:10 », en comptant les lectures de la grille
		Alors la grille a été lue 1 fois
		Et la simulation donne 10 passages

	Scénario: Le CSV de la simulation garde l'artiste et le titre réels, même masqués, et donne à part le texte public
		https://github.com/dascritch/machincast/issues/878 : l'artiste et le titre sont une information interne, que le
		masquage ne retire qu'à ce que le public lit ; le CSV les garde, avec la colonne public_text, que la page publique
		affiche, comme le .pls et le .html.

		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Et le masquage du sonore « f2 »
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:02 »
		Alors le CSV de la simulation garde le titre « f2 » et donne « Radio Exemple » comme texte public
		Et le CSV de la simulation garde le titre « f1 » et donne « f1 » comme texte public

	Scénario: Le nom des sorties se change par paramètre
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et chaque sonore dure 1 minute
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:01 », sous le nom « essai-grille »
		Alors la simulation a écrit « essai-grille » en .csv, .pls, .html et .json

	Scénario: La page de la simulation signale les alertes et incidents simulés
		Étant donné le fil musical permanent « Continue », avec les sonores « f1 »
		Et le sonore « f1 » est à l'état « disabled »
		Quand je simule la diffusion du « 2026-10-20 20:00 » au « 2026-10-20 20:01 »
		Alors la page de la simulation signale l'alerte « blanc »
		Et le journal du binaire a signalé « simulation : 2026-10-20 20:00:00 : alerte : blanc »

	# ─── Ligne de commande ─────────────────────────────────────

	Plan du scénario: Machin player refuse une période de simulation invalide
		Quand je lance Machin_player avec « --simulation <debut> <fin> »
		Alors il s'arrête avec le code 2, en signalant « <motif> »

		Exemples:
			| debut               | fin                 | motif                         |
			| "2026-10-20 22:00"  | "2026-10-20 20:00"  | la fin doit suivre le début   |
			| "hier"              | "2026-10-20 20:00"  | date invalide                 |
			| "2026-10-20 20:00"  | "2026-10-20 20:00"  | la fin doit suivre le début   |

	Scénario: Avec --progress, la sortie standard compte la part simulée de la période, en pour cent
		https://github.com/dascritch/machincast/issues/996 : l'onglet Simulation de l'interface en tire sa barre de
		progression.

		Étant donné le fil musical permanent « Continue », avec les sonores « f1 », « f2 »
		Et chaque sonore dure 1 minute
		Quand je lance Machin_player sur la base de test avec « --simulation "2026-10-20 10:00" "2026-10-20 15:00" --progress »
		Alors sa sortie standard compte de 0 à 100, un nombre par ligne, avant son bilan
		Quand je lance Machin_player sur la base de test avec « --simulation "2026-10-20 10:00" "2026-10-20 10:05" »
		Alors sa sortie standard n'a que son bilan

	Plan du scénario: Les options de la simulation ne s'emploient qu'avec --simulation
		Quand je lance Machin_player avec « <option> »
		Alors il s'arrête avec le code 2, en signalant « --seed, --name, --directory, --temporary et --progress ne s'emploient qu'avec --simulation »

		Exemples:
			| option                       |
			| --seed 3                   |
			| --name essai                  |
			| --directory /tmp/simulation |
			| --temporary                 |
			| --progress                  |

	Scénario: Sans base de données joignable, la simulation s'arrête avec le code 1
		Quand je lance Machin_player avec « --simulation "2026-10-20 20:00" "2026-10-20 21:00" » et une socket inexistante
		Alors il s'arrête avec le code 1, en signalant « base de données injoignable »
