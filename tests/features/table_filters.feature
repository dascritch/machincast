# language: fr
Fonctionnalité: Les filtres d'un tableau
	En tant que programmateur,
	je veux ne montrer, ou cacher, que ce que je désigne dans un tableau,
	afin de m'y retrouver sans taper de texte.

	https://github.com/dascritch/machincast/issues/827. Le modèle des filtres est sans Qt ni base
	(machincast.interface.filters), et sert à l'affichage comme à l'export ; ses textes sont dans
	machincast.interface.filter_words. Les scénarios de chaque onglet sont avec les siens.

	Plan du scénario: Un filtre de plus remplace son contraire, et un « seulement » celui de la même colonne
		Étant donné les filtres <avant>
		Quand j'ajoute le filtre <ajout>
		Alors les filtres sont <après>

		Exemples:
			| avant                      | ajout             | après                      |
			| aucun                      | seul artiste A    | seul artiste A             |
			| seul artiste A             | seul artiste B    | seul artiste B             |
			| seul artiste A             | sauf artiste A    | sauf artiste A             |
			| sauf artiste A             | sauf artiste B    | sauf artiste A, sauf artiste B |
			| sauf artiste A             | sauf artiste A    | sauf artiste A             |
			| seul artiste A             | seul banque A     | seul artiste A, seul banque A |
			| sauf artiste A, seul titre T | seul artiste B  | sauf artiste A, seul titre T, seul artiste B |

	Plan du scénario: Un tableau garde les lignes qui répondent à tous ses filtres
		Étant donné les filtres <filtres>
		Alors la ligne d'artiste « A », de banque vide et d'emplacement « /sons/pubs/noel/a.flac » est <état>

		Exemples:
			| filtres                        | état    |
			| aucun                          | montrée |
			| seul artiste A                 | montrée |
			| sauf artiste A                 | cachée  |
			| seul artiste a                 | cachée  |
			| seul banque vide               | montrée |
			| sauf banque vide               | cachée  |
			| sauf banque Pubs               | montrée |
			| seul artiste A, seul banque P  | cachée  |
			| seul dossier /sons/pubs/       | montrée |
			| sauf dossier /sons/pubs/       | cachée  |
			| seul dossier /sons/pub/        | cachée  |

	Plan du scénario: Le dossier d'un sonore se filtre par son chemin, et se lit par son nom
		Alors l'emplacement « <emplacement> » se filtre par le dossier « <dossier> », qui se lit « <nom> »

		Exemples:
			| emplacement            | dossier     | nom  |
			| /sons/pubs/noel.flac   | /sons/pubs/ | pubs |
			| https://radio.test/a/b |             |      |
			| noel.flac              |             |      |
			|                        |             |      |

	Plan du scénario: Une entrée de menu garde l'esperluette d'un nom, et abrège une longue valeur
		Alors la première entrée pour l'artiste « <artiste> » est « <entrée> »

		Exemples:
			| artiste                                                  | entrée                                                                  |
			| Simon & Nina                                             | Seulement l'artiste « Simon && Nina »                                   |
			| Le très grand orchestre symphonique du Canal latéral réuni | Seulement l'artiste « Le très grand orchestre symphonique du Canal la… » |
