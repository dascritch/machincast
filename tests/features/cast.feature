# language: fr
Fonctionnalité: Machin cast suit l'antenne et la raconte aux plugins (https://github.com/dascritch/machincast/issues/1120)
	En tant que mainteneur,
	je veux un programme qui suit l'antenne sans en faire partie, et la raconte aux plugins,
	afin d'y déplacer les envois sans risque pour la diffusion.

	Contexte:
		Étant donné un plugin abonné à chaque point de Machin cast

	# ─── Ce que l'antenne devient ──────────────────────────────

	Scénario: Le début de l'antenne, l'événement et le sonore se disent dès le premier état
		Machin cast peut démarrer au milieu d'un sonore : il le raconte aussitôt.
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Alors le plugin a reçu, dans l'ordre :
			| point            | dit          |
			| cast.air_start   |              |
			| cast.event_start | Matinale     |
			| cast.sound_start | Radio Thune  |

	Scénario: Ce que Machin cast donne ne change plus, jusqu'aux feuilles
		https://github.com/dascritch/machincast/issues/1155 : chaque plugin reçoit la même photographie, et aucun ne change celle
		des autres.
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et Machin player relit la grille
		Et Machin player disparaît
		Et Machin player joue « Matin clair » de l'événement « Matinale », avec le texte public « Aube »
		Et Machin player s'arrête
		Et 30 secondes passent, sans lui
		Alors le plugin a reçu chaque point de Machin cast, sauf ceux du blanc, des ordres et du programme lui-même
		Et rien de ce qu'il a reçu ne peut être changé

	Plan du scénario: Un sonore et son événement se donnent en types du contrat
		Quand Machin player joue <sonore>, de l'événement « Matinale » <prêt>
		Alors le plugin a reçu l'événement « Matinale », <lender>
		Et le plugin a reçu le sonore « Café à minuit », de « Ada », publié « Radio Thune », et sa durée est <durée>

		Exemples:
			| sonore                  | prêt                           | lender                 | durée    |
			| un fichier de 200 s     | en son nom                     | sans prêt              | 0:03:20  |
			| un stream               | sous le nom de « Nuit blanche » | prêté par « Nuit blanche » | inconnue |

	Scénario: Le même sonore qui avance ne se redit pas
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et 10 secondes passent, le sonore continue
		Alors le plugin a reçu « cast.sound_start » 1 fois
		Et le plugin a reçu « cast.event_start » 1 fois

	Scénario: Le sonore suivant du même événement ne redit pas l'événement
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et 200 secondes passent
		Et Machin player joue « Matin clair » de l'événement « Matinale », avec le texte public « Aube »
		Alors le plugin a reçu « cast.sound_start » 2 fois
		Et le plugin a reçu « cast.event_start » 1 fois

	Scénario: Le même sonore joué deux fois de suite commence deux fois
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et 200 secondes passent
		Et Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Alors le plugin a reçu « cast.sound_start » 2 fois

	Scénario: Un événement qui prête son nom pendant un sonore est un changement d'événement
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et 10 secondes passent, l'événement « Nuit blanche » prête son nom
		Alors le plugin a reçu « cast.event_start » 2 fois
		Et le plugin a reçu « cast.sound_start » 1 fois

	Scénario: Un blanc n'est pas la fin de l'antenne
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et 200 secondes passent
		Et Machin player n'a rien à diffuser
		Alors le plugin a reçu « cast.air_stop » 0 fois

	Scénario: La grille relue par Machin player se dit une fois
		https://github.com/dascritch/machincast/issues/1124 : les publications de la grille en dépendent.
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et Machin player relit la grille
		Et 10 secondes passent, le sonore continue
		Alors le plugin a reçu « cast.grid_reread » 1 fois
		Quand Machin player relit la grille
		Alors le plugin a reçu « cast.grid_reread » 2 fois

	Scénario: Une relecture d'avant l'arrivée de Machin cast ne se dit pas
		Quand Machin player, qui a déjà relu la grille, joue « Café à minuit »
		Alors le plugin a reçu « cast.air_start » 1 fois
		Et le plugin a reçu « cast.grid_reread » 0 fois

	# ─── Machin player s'arrête, ou se relance ─────────────────

	Plan du scénario: Machin player relancé avant 30 secondes n'est pas une fin d'antenne
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et Machin player <fin>
		Et 29 secondes passent, sans lui
		Et Machin player joue « Matin clair » de l'événement « Matinale », avec le texte public « Aube »
		Alors le plugin a reçu « cast.air_stop » 0 fois
		Et le plugin a reçu « cast.air_start » 1 fois
		Et le plugin a reçu « cast.air_back » 1 fois, avant le deuxième « cast.sound_start »

		Exemples:
			| fin        |
			| s'arrête   |
			| disparaît  |

	Scénario: Après une coupure, le sonore qui jouait encore ne se redit pas
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et Machin player disparaît
		Et 29 secondes passent, sans lui
		Et Machin player revient, toujours dans ce sonore
		Alors le plugin a reçu, dans l'ordre :
			| point            | dit         |
			| cast.air_start   |             |
			| cast.event_start | Matinale    |
			| cast.sound_start | Radio Thune |
			| cast.air_back    |             |

	Plan du scénario: Après une coupure, seul le présent se dit, dans l'ordre : rien ne se rejoue
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et Machin player disparaît
		Et <absence> secondes passent, sans lui
		Et Machin player joue « Café à minuit » de l'événement « Nuit blanche », avec le texte public « Minuit »
		Alors depuis la coupure, le plugin a reçu, dans l'ordre : <points>

		Exemples:
			| absence | points                                                              |
			| 29      | cast.air_back, cast.event_start, cast.sound_start                   |
			| 30      | cast.air_stop, cast.air_start, cast.event_start, cast.sound_start   |

	Scénario: Absent plus longtemps, l'antenne est finie, et son retour la recommence
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Et Machin player s'arrête
		Et 30 secondes passent, sans lui
		Alors le plugin a reçu « cast.air_stop » 1 fois
		Quand 60 secondes passent, sans lui
		Alors le plugin a reçu « cast.air_stop » 1 fois
		Quand Machin player joue « Café à minuit » de l'événement « Matinale », avec le texte public « Radio Thune »
		Alors le plugin a reçu « cast.air_start » 2 fois
		Et le plugin a reçu « cast.air_back » 0 fois
		Et le plugin a reçu « cast.event_start » 2 fois

	# ─── Le programme ──────────────────────────────────────────

	Scénario: Lancé avant Machin player, Machin cast l'attend, puis suit l'antenne jusqu'à son propre arrêt
		Étant donné Machin cast est lancé
		Quand Machin player ouvre l'antenne, et joue « Café à minuit »
		Alors le plugin reçoit « cast.sound_start »
		Quand Machin cast est arrêté
		Alors le plugin a reçu « cast.air_stop » 1 fois
		Et Machin cast rend le code 0
		Et le plugin a reçu « cast.start » avant tout, et « cast.stop » en dernier

	Scénario: Machin player relancé, Machin cast le retrouve
		Étant donné Machin player ouvre l'antenne, et joue « Café à minuit »
		Et Machin cast est lancé
		Et le plugin reçoit « cast.sound_start »
		Quand Machin player ferme l'antenne
		Et Machin player ouvre l'antenne, et joue « Matin clair »
		Alors le plugin reçoit « cast.sound_start » une deuxième fois
		Et le plugin a reçu « cast.air_stop » 0 fois

	Plan du scénario: Au retour de Machin player, Machin cast se relance si un réglage qui le concerne a changé
		https://github.com/dascritch/machincast/issues/1122 : les paramètres du service valent au redémarrage de la diffusion, les plugins
		activés compris, et Machin cast ne les lit qu'à son lancement. Sa relance coupe les streams : une entrée audio, la
		pré-écoute ou un réglage de l'interface ne la demandent pas (https://github.com/dascritch/machincast/issues/1254).
		Étant donné Machin player ouvre l'antenne, et joue « Café à minuit »
		Et Machin cast est lancé
		Et le plugin reçoit « cast.sound_start »
		Quand Machin player ferme l'antenne
		Et <configuration>
		Et Machin player ouvre l'antenne, et joue « Matin clair »
		Alors <suite>

		Exemples:
			| configuration                                      | suite                                                   |
			| la configuration change la durée d'un blanc        | Machin cast rend le code 0, et demande à se relancer    |
			| la configuration change la carte de l'antenne      | Machin cast rend le code 0, et demande à se relancer    |
			| la configuration change les entrées audio          | le plugin reçoit « cast.sound_start » une deuxième fois |
			| la configuration change la pré-écoute              | le plugin reçoit « cast.sound_start » une deuxième fois |
			| la configuration change les lignes d'un tableau    | le plugin reçoit « cast.sound_start » une deuxième fois |
			| la configuration ne change rien                    | le plugin reçoit « cast.sound_start » une deuxième fois |

	Scénario: Un second Machin cast sur la même antenne refuse de démarrer
		Deux programmes enverraient chacun leur stream et leurs publications.
		Étant donné Machin cast est lancé
		Quand un second Machin cast est lancé sur la même antenne
		Alors le second rend le code 1
		Et le journal dit « un autre Machin cast suit déjà cette antenne »

	Scénario: Un état illisible se dit une fois au journal, et n'arrête pas Machin cast
		Étant donné une socket d'état qui n'envoie que des octets illisibles
		Et Machin cast est lancé
		Quand Machin cast s'y est connecté 2 fois
		Alors le journal dit 1 fois que l'état de Machin player ne se lit pas
