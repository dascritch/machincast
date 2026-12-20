# language: fr
Fonctionnalité: L'audit des rotations
	En tant que programmateur musical,
	je veux être aidé dans les concepts de « rotation lourde », « rotation moyenne »…,
	afin de ne pas inverser les taux de présence des disques à l'antenne.

	https://github.com/dascritch/machincast/issues/433. Le plugin n'est qu'un indicateur : il ne force rien. Pour un
	événement, le fil musical par défaut, il estime le temps moyen entre deux passages d'un même titre de chaque banque
	de sa liste, et le nombre de passages par semaine d'un titre, pour une diffusion de la liste 24/24 et 7/7. Un cycle
	de la liste, ses séquences dépliées, dure la somme des durées de ses éléments : pour une banque, la durée moyenne de
	ses sonores jouables. Un titre d'une banque de n titres, appelée k fois par cycle, repasse tous les n cycles / k.
	Chaque banque surveillée a son intervalle visé et sa marge, en heures : des paramètres de la table parameters du
	cœur. La fiche d'une banque surveillée avertit, sans rien refuser, d'une rotation trop courte ou trop longue.

	Contexte:
		Étant donné les banques de titres de 5 minutes :
			| banque           | titres |
			| Rotation lourde  | 12     |
			| Rotation moyenne | 24     |
		Et le sonore « Jingle » de 5 minutes
		Et la séquence « Enchaînement », avec « Rotation moyenne », « Rotation lourde »
		Et l'événement « Matinale », émission, avec la liste « Rotation moyenne »
		Et l'événement « Fil musical », fil antenne, avec la liste « Rotation lourde », « Enchaînement », « Jingle »

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin de l'audit des rotations s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                              |
			| Machin_interface | « interface.bank_card », « interface.plugin_window » |
			| Machin_player    |                                                     |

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
		Et la fiche de la banque « Rotation moyenne » s'ouvre
		Alors la fiche avertit « Rotation trop courte : un titre de « Rotation moyenne » passe environ toutes les 2 h 00 dans « Matinale », pour 8 h 00 ± 2 h 00 visées. »

	Scénario: Surveiller une banque l'écrit en base, la retirer aussi ; l'état suit les valeurs saisies
		Quand la fenêtre de l'audit des rotations s'ouvre
		Et je surveille « Rotation lourde » toutes les 1 h, à 30 min près
		Alors l'état de « Rotation lourde » est « Trop longue »
		Quand je surveille « Rotation lourde » toutes les 2 h, à 30 min près
		Alors l'état de « Rotation lourde » est « Dans la marge »
		Quand j'enregistre la fenêtre
		Alors la rotation visée de « Rotation lourde » est en base : {"interval": 2.0, "margin": 0.5}
		Et la fenêtre annonce « Enregistré. »
		Quand je ne surveille plus « Rotation lourde »
		Et j'enregistre la fenêtre
		Alors « Rotation lourde » n'a plus de rotation visée en base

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
		Quand la fiche de la banque « Rotation lourde » s'ouvre
		Alors la fiche n'avertit de rien

	# ─── La fiche d'une banque ─────────────────────────────

	Scénario: La fiche d'une banque surveillée avertit d'une rotation hors de sa marge, sans rien refuser
		Étant donné les rotations visées :
			| banque           | intervalle | marge |
			| Rotation lourde  | 4          | 1     |
			| Rotation moyenne | 4          | 2     |
		Quand la fiche de la banque « Rotation lourde » s'ouvre
		Alors la fiche avertit « Rotation trop courte : un titre de « Rotation lourde » passe environ toutes les 2 h 00 dans « Fil musical », pour 4 h 00 ± 1 h 00 visées. »
		Quand la fiche de la banque « Rotation moyenne » s'ouvre
		Alors la fiche avertit « Rotation trop longue : un titre de « Rotation moyenne » passe environ toutes les 8 h 00 dans « Fil musical », pour 4 h 00 ± 2 h 00 visées. »

	Scénario: La fiche d'une banque non surveillée, ou hors de la liste de l'événement, n'avertit de rien
		Étant donné les rotations visées :
			| banque           | intervalle | marge |
			| Rotation moyenne | 8          | 2     |
		Et la banque « Archives » de 3 titres de 5 minutes
		Et la rotation visée de « Archives » : toutes les 1 h, à 1 h près
		Quand la fiche de la banque « Rotation lourde » s'ouvre
		Alors la fiche n'avertit de rien
		Quand la fiche de la banque « Archives » s'ouvre
		Alors la fiche n'avertit de rien
