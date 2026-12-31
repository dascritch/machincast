# language: fr
Fonctionnalité: Le rappel des sauvegardes, dans Machin interface
	En tant que technicien radio,
	je veux voir le rappel au-dessus des onglets,
	afin de ne pas oublier mes sauvegardes.

	https://github.com/dascritch/machincast/issues/828 : le plugin dans Machin interface, sur la base de test.

	Plan du Scénario: Le plugin ne s'accroche qu'à Machin interface
		Étant donné le plugin du rappel, sur des points d'essai, dans « <binaire> »
		Alors il est abonné à <points>

		Exemples:
			| binaire          | points                                            |
			| Machin_interface | « interface.banners », « interface.plugin_window » |
			| Machin_player    | rien                                              |

	Scénario: Remettre le rappel à plus tard tient d'une session à l'autre
		Étant donné le plugin du rappel, chargé dans Machin interface
		Et aucun export dans la liste des fichiers créés
		Quand le bandeau de l'interface se relit
		Alors le bandeau de l'interface propose « Me le rappeler plus tard »
		Quand je clique sur « Me le rappeler plus tard » dans le bandeau de l'interface
		Alors le bandeau de l'interface est caché
		Quand Machin interface redémarre avec le plugin du rappel
		Et le bandeau de l'interface se relit
		Alors le bandeau de l'interface est caché

	Scénario: Les exports de MachinCast font disparaître le bandeau
		Étant donné le plugin du rappel, chargé dans Machin interface
		Et aucun export dans la liste des fichiers créés
		Quand le bandeau de l'interface se relit
		Alors le bandeau de l'interface propose « Me le rappeler plus tard »
		Quand MachinCast exporte la base de test et ses paramètres
		Et le bandeau de l'interface se relit
		Alors le bandeau de l'interface est caché
