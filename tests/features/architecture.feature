# language: fr
Fonctionnalité: Règles d'architecture
	En tant que mainteneur,
	je veux que des tests disent où le code s'écarte de nos règles d'architecture,
	afin de savoir ce qui reste à refactoriser, et où.

	https://github.com/dascritch/machincast/issues/1160, règles : doc/fr/regles/architecture.md ; les cycles d'imports :
	https://github.com/dascritch/machincast/issues/1208. Ces scénarios ne font que lire le code
	(harness/architecture.py). La CI les joue à chaque PR. La liste entière des écarts :
	python -m harness.architecture. Les règles « indirect » et « boucle » suivent les imports de proche en proche
	(https://github.com/dascritch/machincast/issues/1199). La référence, harness/architecture_baseline.json :
	https://github.com/dascritch/machincast/issues/906.

	Plan du scénario: Une règle suivie partout refuse le premier écart
		Alors aucun code ne s'écarte de la règle « <règle> »

		Exemples:
			| règle                  |
			| port-incomplet         |
			| registre-du-lecteur    |
			| nom-de-plugin          |
			| qt                     |
			| regle-metier           |
			| regle-metier-indirecte |
			| shared                 |
			| shared-indirect        |
			| charge                 |
			| contrat-fige           |
			| etat-de-module         |
			| interne-du-lecteur     |
			| fil-de-plugin          |
			| question-figee         |
			| cycles                 |

	Plan du scénario: Une règle qui a encore des écarts avertit, et refuse un écart de plus que sa référence
		Alors la règle « <règle> » avertit de ses écarts
		Et elle n'en a pas plus que sa référence

		Exemples:
			| règle                 |
			| base                  |
			| connexion             |
			| connexion-optionnelle |
			| lignes-brutes         |
			| registre-global       |
			| qt-indirect           |
			| binaires              |
			| binaires-indirect     |
			| boucle                |
			| boucle-de-paquets     |

	Scénario: Chaque règle que lit le harnais est jouée ici
		Alors les règles de cette page sont celles du harnais
