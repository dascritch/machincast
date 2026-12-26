# language: fr
Fonctionnalité: Les règles de l'audit des rotations, sans base
	En tant que programmateur musical,
	je veux comparer la rotation estimée de chaque banque à celle que je vise,
	afin de ne pas inverser les taux de présence des disques à l'antenne.

	https://github.com/dascritch/machincast/issues/918 : la fenêtre du plugin et l'avertissement de la fiche d'une banque,
	sur des banques et des listes en mémoire. rotation_audit.feature les montre dans MachinCast, sur la base de test.

	Contexte:
		Étant donné les banques en mémoire, de titres de 5 minutes :
			| banque           | titres |
			| Rotation lourde  | 12     |
			| Rotation moyenne | 24     |
			| Archives         | 3      |
			| Vide             | 0      |
		Et en mémoire, l'événement « Matinale », émission, avec la liste « Rotation moyenne »
		Et en mémoire, l'événement « Fil musical », fil musical, avec la liste « Rotation lourde », « Rotation moyenne », « Rotation lourde », « Jingle »

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre estime les rotations du fil musical, par défaut, et les compare aux rotations visées
		Étant donné les rotations visées :
			| banque           | intervalle | marge |
			| Rotation lourde  | 4          | 1     |
			| Rotation moyenne | 8          | 2     |
		Quand la fenêtre de l'audit des rotations s'ouvre
		Alors elle estime les rotations de « Fil musical »
		Et elle montre les rotations :
			| banque           | titres | par cycle | intervalle | par semaine | visé   | marge  | état          |
			| Rotation lourde  | 12     | 2         | 2 h 00     | 84,0        | 4 h 00 | 1 h 00 | Trop courte   |
			| Rotation moyenne | 24     | 1         | 8 h 00     | 21,0        | 8 h 00 | 2 h 00 | Dans la marge |

	Scénario: Un autre événement s'estime, et reste choisi pour les fiches des banques
		Étant donné les rotations visées :
			| banque           | intervalle | marge |
			| Rotation moyenne | 8          | 2     |
		Quand la fenêtre de l'audit des rotations s'ouvre
		Et je choisis l'événement « Matinale »
		Alors elle montre les rotations :
			| banque           | titres | par cycle | intervalle | par semaine | visé   | marge  | état        |
			| Rotation moyenne | 24     | 1         | 2 h 00     | 84,0        | 8 h 00 | 2 h 00 | Trop courte |
		Quand j'enregistre la fenêtre
		Et l'avertissement de « Rotation moyenne » se lit
		Alors l'avertissement est « Rotation trop courte : un titre de « Rotation moyenne » passe environ toutes les 2 h 00 dans « Matinale », pour 8 h 00 ± 2 h 00 visées. »

	Scénario: Surveiller une banque l'enregistre, la retirer aussi ; l'état suit les valeurs saisies
		Quand la fenêtre de l'audit des rotations s'ouvre
		Et je surveille « Rotation lourde » toutes les 1 h, à 30 min près
		Alors l'état de « Rotation lourde » est « Trop longue »
		Quand je surveille « Rotation lourde » toutes les 2 h, à 30 min près
		Alors l'état de « Rotation lourde » est « Dans la marge »
		Quand j'enregistre la fenêtre
		Alors la rotation visée de « Rotation lourde » est de 2 h 00, à 0 h 30 près
		Et la fenêtre annonce « Enregistré. »
		Quand je ne surveille plus « Rotation lourde »
		Et j'enregistre la fenêtre
		Alors « Rotation lourde » n'a pas de rotation visée

	Scénario: « Enregistrer » est grisé tant qu'un réglage n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Quand la fenêtre de l'audit des rotations s'ouvre
		Alors le bouton « Enregistrer » de la fenêtre est grisé
		Quand je surveille « Rotation lourde » toutes les 2 h, à 30 min près
		Alors le bouton « Enregistrer » de la fenêtre est disponible
		Quand j'enregistre la fenêtre
		Alors le bouton « Enregistrer » de la fenêtre est grisé
		Quand je choisis l'événement « Matinale »
		Alors le bouton « Enregistrer » de la fenêtre est disponible

	Scénario: Sans durée connue, l'intervalle est inconnu, et rien n'est signalé
		Étant donné les durées des titres de « Rotation lourde » inconnues
		Et les rotations visées :
			| banque          | intervalle | marge |
			| Rotation lourde | 4          | 1     |
		Quand la fenêtre de l'audit des rotations s'ouvre
		Alors elle montre les rotations :
			| banque           | titres | par cycle | intervalle | par semaine | visé   | marge  | état    |
			| Rotation lourde  | 12     | 2         | inconnu    | inconnu     | 4 h 00 | 1 h 00 | Inconnu |
			| Rotation moyenne | 24     | 1         | inconnu    | inconnu     |        |        |         |
		Quand l'avertissement de « Rotation lourde » se lit
		Alors il n'y a pas d'avertissement

	Scénario: Une banque sans titre jouable ne compte pas : la liste passe à l'élément suivant
		Étant donné en mémoire, l'événement « Nuit », fil musical, avec la liste « Vide », « Rotation lourde »
		Quand la fenêtre de l'audit des rotations s'ouvre
		Et je choisis l'événement « Nuit »
		Alors elle montre les rotations :
			| banque          | titres | par cycle | intervalle | par semaine | visé | marge | état |
			| Rotation lourde | 12     | 1         | 1 h 00     | 168,0       |      |       |      |

	Scénario: Les rotations visées saisies restent quand un autre événement est choisi
		Quand la fenêtre de l'audit des rotations s'ouvre
		Et je surveille « Rotation lourde » toutes les 2 h, à 30 min près
		Et je choisis l'événement « Matinale »
		Et je choisis l'événement « Fil musical »
		Alors l'état de « Rotation lourde » est « Dans la marge »

	Scénario: Sans événement qui ait une liste, la fenêtre le dit
		Étant donné aucun événement en mémoire
		Quand la fenêtre de l'audit des rotations s'ouvre
		Alors la fenêtre annonce « Aucun événement n'a de liste de lecture. »
		Et le bouton « Enregistrer » de la fenêtre est grisé

	Scénario: Sans base à l'ouverture, la fenêtre le dit
		Quand la fenêtre de l'audit des rotations s'ouvre, sans base
		Alors la fenêtre annonce « Sans base : connexion refusée »
		Et le bouton « Enregistrer » de la fenêtre est grisé

	Scénario: Une base perdue avant l'enregistrement se dit, et les réglages saisis restent à enregistrer
		Quand la fenêtre de l'audit des rotations s'ouvre
		Et je surveille « Rotation lourde » toutes les 2 h, à 30 min près
		Et la fenêtre perd la base
		Alors la fenêtre ne peut pas s'enregistrer
		Et la fenêtre annonce « Sans base : connexion refusée »
		Et le bouton « Enregistrer » de la fenêtre est disponible
		Et « Rotation lourde » n'a pas de rotation visée

	# ─── La fiche d'une banque ─────────────────────────────

	Scénario: La fiche d'une banque surveillée avertit d'une rotation hors de sa marge, sans rien refuser
		Étant donné les rotations visées :
			| banque           | intervalle | marge |
			| Rotation lourde  | 4          | 1     |
			| Rotation moyenne | 4          | 2     |
		Quand l'avertissement de « Rotation lourde » se lit
		Alors l'avertissement est « Rotation trop courte : un titre de « Rotation lourde » passe environ toutes les 2 h 00 dans « Fil musical », pour 4 h 00 ± 1 h 00 visées. »
		Quand l'avertissement de « Rotation moyenne » se lit
		Alors l'avertissement est « Rotation trop longue : un titre de « Rotation moyenne » passe environ toutes les 8 h 00 dans « Fil musical », pour 4 h 00 ± 2 h 00 visées. »

	Scénario: La fiche d'une banque non surveillée, ou hors de la liste de l'événement, n'avertit de rien
		Étant donné les rotations visées :
			| banque           | intervalle | marge |
			| Rotation moyenne | 8          | 2     |
			| Archives         | 1          | 1     |
		Quand l'avertissement de « Rotation lourde » se lit
		Alors il n'y a pas d'avertissement
		Quand l'avertissement de « Archives » se lit
		Alors il n'y a pas d'avertissement

	Scénario: Un événement choisi qui n'a plus de liste laisse la place au premier fil musical
		Étant donné les rotations visées :
			| banque          | intervalle | marge |
			| Rotation lourde | 4          | 1     |
		Et un événement choisi qui n'a plus de liste
		Quand l'avertissement de « Rotation lourde » se lit
		Alors l'avertissement est « Rotation trop courte : un titre de « Rotation lourde » passe environ toutes les 2 h 00 dans « Fil musical », pour 4 h 00 ± 1 h 00 visées. »

	Scénario: Sans événement qui ait une liste, la fiche n'avertit de rien
		Étant donné aucun événement en mémoire
		Et les rotations visées :
			| banque          | intervalle | marge |
			| Rotation lourde | 4          | 1     |
		Quand l'avertissement de « Rotation lourde » se lit
		Alors il n'y a pas d'avertissement
