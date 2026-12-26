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
	Les règles de la fenêtre et de l'avertissement sont dans rotation_rules.feature, et celles de la base dans
	tests/contrat.

	Contexte:
		Étant donné les banques de titres de 5 minutes :
			| banque           | titres |
			| Rotation lourde  | 12     |
			| Rotation moyenne | 24     |
		Et le sonore « Jingle » de 5 minutes
		Et la séquence « Enchaînement », avec « Rotation moyenne », « Rotation lourde »
		Et l'événement « Matinale », émission, avec la liste « Rotation moyenne »
		Et l'événement « Fil musical », fil musical, avec la liste « Rotation lourde », « Enchaînement », « Jingle »

	Scénario: Le plugin s'abonne aux points de Machin interface
		Quand le plugin de l'audit des rotations s'enregistre dans « Machin_interface »
		Alors il s'abonne seulement à « interface.bank_card », « interface.plugin_window »

	Scénario: La fenêtre estime la liste en base, ses séquences dépliées, et ses réglages servent à la fiche d'une banque
		Étant donné le plugin de l'audit des rotations, chargé dans « Machin_interface »
		Quand la fenêtre du plugin chargé s'ouvre
		Alors elle estime les rotations de « Fil musical »
		Et elle montre les rotations :
			| banque           | titres | par cycle | intervalle | par semaine | visé | marge | état |
			| Rotation lourde  | 12     | 2         | 2 h 00     | 84,0        |      |       |      |
			| Rotation moyenne | 24     | 1         | 8 h 00     | 21,0        |      |       |      |
		Quand je choisis l'événement « Matinale »
		Et je surveille « Rotation moyenne » toutes les 8 h, à 120 min près
		Et j'enregistre la fenêtre
		Et la fiche de la banque « Rotation moyenne » s'ouvre
		Alors la fiche avertit « Rotation trop courte : un titre de « Rotation moyenne » passe environ toutes les 2 h 00 dans « Matinale », pour 8 h 00 ± 2 h 00 visées. »
		Quand la fiche de la banque « Rotation lourde » s'ouvre
		Alors la fiche n'avertit de rien
