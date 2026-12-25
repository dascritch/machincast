# language: fr
Fonctionnalité: Journal de l'indexation, dans sa propre fenêtre
	En tant que technicien d'antenne,
	je veux suivre l'indexation ligne par ligne dans une fenêtre à part de l'interface,
	afin de voir chaque sonore indexé, et de pouvoir fermer l'interface sans attendre la fin d'un audit complet.

	https://github.com/dascritch/machincast/issues/120, spec § 6.3 et § 8.11. Machin indexer --window, que
	l'interface lance dans un processus à part (interface_indexing.feature), montre dans sa fenêtre ce qu'il écrirait
	dans le terminal ; à la fin, il conclut par le bilan et le nombre d'anomalies. Fermer la fenêtre pendant
	l'indexation demande s'il faut l'arrêter. Comme dans le terminal, le journal annonce le document d'audit du passage
	(indexing_audit.feature). Les scénarios ouvrent la fenêtre dans le processus des tests. Les
	fichiers de test sont ceux de tests/fichiers-sonores ; un chemin qui commence par « …/ » est dans le répertoire
	temporaire du scénario. « [horodatage] » est l'heure ISO 8601 de la ligne
	(https://github.com/dascritch/machincast/issues/253).

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et le fichier de test « tags.flac » copié en « …/pubs/cafe.flac »
		Et le fichier de test « sain.wav » copié en « …/pubs/jingle.wav »
		Et les sonores :
			| artist | title  | type | state  | duration | location    |
			|        | Ancien | file | active | 1        | …/vieux.wav |
		Et le fichier de test « sain.wav » copié en « …/vieux.wav »
		Et la banque « Publicité », aléatoire, sans nom public, avec « Ancien »
		Et les répertoires « …/pubs » de la banque « Publicité »

	Scénario: L'indexation rapide enregistre et vérifie les nouveaux fichiers des banques, et son journal le montre ligne par ligne
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le journal de l'indexation montre :
			| ligne                                                                                                                     |
			| [horodatage] …/pubs/cafe.flac : nouveau sonore, ajouté à la banque Publicité                                       |
			| [horodatage] …/pubs/jingle.wav : nouveau sonore, ajouté à la banque Publicité                                      |
			| [horodatage] …/pubs/cafe.flac : analyse…                                                                           |
			| [horodatage]   sain, Les Gaufres Électriques – Café à minuit ; sonore passé actif                                   |
			| [horodatage] …/pubs/jingle.wav : analyse…                                                                          |
			| [horodatage]   sain ; sonore passé actif                                                                           |
			| [horodatage] indexation rapide : 2 nouveaux sonores, 0 rattachement, 0 retrait ; 2 sonores vérifiés ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 2 sortis d'aperçu |
			| [horodatage] document d'audit : …/audit/machincast-audit-2026-10-15T08:15:00.csv, …/audit/machincast-audit-2026-10-15T08:15:00.html |
		Et le journal « Indexation rapide » de l'indexation conclut « Indexation rapide terminée : 2 nouveaux sonores, 0 rattachement, 0 retrait ; 2 sonores vérifiés ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 2 sortis d'aperçu. »
		Et le journal de l'indexation ne signale aucune anomalie
		Et les sonores de la banque « Publicité » en base sont :
			| location          | state  | title         |
			| …/vieux.wav       | active | Ancien        |
			| …/pubs/cafe.flac  | active | Café à minuit |
			| …/pubs/jingle.wav | active | None          |
		Et les fichiers déposés sont intacts
		Quand je ferme le journal de l'indexation
		Alors aucune question n'a été posée
		Et le journal de l'indexation est fermé

	Scénario: Le journal compte les anomalies, données fichier par fichier
		Étant donné le fichier « …/pubs/faux.mp3 », qui n'est pas un son
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le journal « Indexation rapide » de l'indexation conclut « Indexation rapide terminée : 3 nouveaux sonores, 0 rattachement, 0 retrait ; 3 sonores vérifiés ; 0 erroné, 1 non supporté, 0 supprimé, 0 rétabli, 3 sortis d'aperçu. 1 anomalie, dans le journal ci-dessus. »
		Et le journal de l'indexation signale 1 anomalie, sur « …/pubs/faux.mp3 »

	Scénario: Une banque supprimée n'est plus indexée
		https://github.com/dascritch/machincast/issues/267

		Étant donné la banque « Publicité » est supprimée depuis l'interface
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le journal « Indexation rapide » de l'indexation conclut « Indexation rapide terminée : 0 nouveau sonore, 0 rattachement, 0 retrait ; 0 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu. »

	Scénario: Une indexation lancée par l'interface élague le cache des formes d'onde
		https://github.com/dascritch/machincast/issues/945 : les entrées les moins récemment lues partent d'abord.

		Étant donné un cache des formes d'onde plafonné à 1 Mo, avec 4 entrées de 400 Ko
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors il ne reste que 2 entrées dans le cache des formes d'onde

	Scénario: Un sonore supprimé, dans un répertoire de banque, revient comme un nouveau sonore
		https://github.com/dascritch/machincast/issues/267 : le sonore supprimé reste en base, marqué, jusqu'à sa péremption.

		Étant donné les sonores :
			| artist | title | type | state  | duration | location         |
			|        | Café  | file | active | 1        | …/pubs/cafe.flac |
		Et le sonore « Café » est supprimé depuis l'interface
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le fichier « …/pubs/cafe.flac » a 2 sonores en base, dont 1 supprimé

	Scénario: Seul l'audit complet revérifie les sonores actifs
		Étant donné le fichier « …/vieux.wav », qui n'est pas un son
		Et le fichier « …/pubs/faux.mp3 », qui n'est pas un son
		Et l'indexeur a fait une indexation rapide
		Alors le sonore « Ancien » est à l'état « active »
		Quand le journal « Audit complet » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le journal « Audit complet » de l'indexation conclut « Audit complet terminé : 0 nouveau sonore, 0 rattachement, 0 retrait ; 4 sonores vérifiés ; 0 erroné, 1 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu. 2 anomalies, dans le journal ci-dessus. »
		Et le journal de l'indexation signale 2 anomalies, sur « …/vieux.wav », « …/pubs/faux.mp3 »
		Et le sonore « Ancien » est à l'état « unsupported »
		Et le journal de l'indexeur n'est plus écouté

	Scénario: Pendant l'indexation, le journal dit qu'elle est en cours
		Étant donné une indexation qui attend
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Alors le journal « Indexation rapide » de l'indexation est ouvert
		Et le journal « Indexation rapide » de l'indexation conclut « Indexation rapide en cours… »
		Quand l'indexation attendue reprend, et se termine
		Alors le journal « Indexation rapide » de l'indexation conclut « Indexation rapide terminée : 2 nouveaux sonores, 0 rattachement, 0 retrait ; 2 sonores vérifiés ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 2 sortis d'aperçu. »

	Scénario: Une indexation impossible le dit, et laisse vérifiés les sonores déjà vérifiés
		Étant donné un indexeur qui ne sait pas décoder les fichiers
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le journal « Indexation rapide » de l'indexation conclut « Indexation impossible : aucun décodeur pour ce format ; les sonores déjà vérifiés le restent. 1 anomalie, dans le journal ci-dessus. »
		Et le journal de l'indexation montre :
			| ligne                                                                                  |
			| [horodatage] …/pubs/cafe.flac : nouveau sonore, ajouté à la banque Publicité    |
			| [horodatage] …/pubs/jingle.wav : nouveau sonore, ajouté à la banque Publicité   |
			| [horodatage] …/pubs/cafe.flac : analyse…                                        |
			| [horodatage] indexation impossible : aucun décodeur pour ce format              |

	Scénario: Une seule indexation rapide à la fois sur la base
		Étant donné une autre indexation rapide en cours sur la base
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation se termine
		Alors le journal « Indexation rapide » de l'indexation conclut « Indexation impossible : une autre indexation rapide est en cours sur cette base ; les sonores déjà vérifiés le restent. 1 anomalie, dans le journal ci-dessus. »
		Et les sonores de la banque « Publicité » en base sont :
			| location    | state  | title  |
			| …/vieux.wav | active | Ancien |

	Scénario: Fermer le journal pendant l'indexation, en la laissant continuer, garde la fenêtre ouverte
		Étant donné une indexation qui attend
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation en est à son premier décodage
		Et je ferme le journal de l'indexation, en répondant « Continuer »
		Alors la question d'arrêt de l'indexation a nommé « Indexation rapide »
		Et le journal « Indexation rapide » de l'indexation est ouvert
		Quand l'indexation attendue reprend, et se termine
		Alors les sonores de la banque « Publicité » en base sont :
			| location          | state  | title         |
			| …/vieux.wav       | active | Ancien        |
			| …/pubs/cafe.flac  | active | Café à minuit |
			| …/pubs/jingle.wav | active | None          |

	Scénario: Fermer le journal pendant l'indexation, en l'arrêtant, abandonne le fichier en cours et garde le travail fait
		https://github.com/dascritch/machincast/issues/1013 : l'examen de « jingle.wav » ne finit pas.

		Étant donné une indexation bloquée sur « jingle.wav »
		Quand le journal « Indexation rapide » de l'indexation s'ouvre
		Et l'indexation est bloquée
		Et je ferme le journal de l'indexation, en répondant « Arrêter »
		Alors la question d'arrêt de l'indexation a nommé « Indexation rapide »
		Et le journal de l'indexation est fermé
		Et l'indexation est arrêtée
		Et les sonores de la banque « Publicité » en base sont :
			| location          | state   | title         |
			| …/vieux.wav       | active  | Ancien        |
			| …/pubs/cafe.flac  | active  | Café à minuit |
			| …/pubs/jingle.wav | preview | None          |
		Et le journal de l'indexation s'est fermé en moins de 3 secondes
		Et l'indexeur n'a laissé aucune transaction ouverte en base
		Et le journal de l'indexeur n'est plus écouté

	Scénario: Machin indexer --window demande un affichage graphique
		Quand je lance Machin indexer --window sans affichage graphique
		Alors la commande se termine avec le code 1
		Et la sortie d'erreur de la commande mentionne « --window demande un affichage graphique »
