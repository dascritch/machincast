# language: fr
Fonctionnalité: L'application d'authentification d'un compte, dans l'onglet « API »
	https://github.com/dascritch/machincast/issues/601

	Contexte:
		Étant donné l'horloge de l'interface au « 2026-11-20 10:00:00 »
		Et les comptes de l'intranet :
			| nom   | mot de passe    | rôle      | état  |
			| regie | tisane-au-micro | consulter | actif |

	Scénario: La nouvelle clé n'est en base que chiffrée
		https://github.com/dascritch/machincast/issues/1156

		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet API » dans le menu « Affichage »
		Et je choisis le compte « regie » dans l'onglet API
		Et je règle son application d'authentification
		Alors l'onglet API dit que l'application de « regie » est réglée
		Et la clé montrée n'est en base que chiffrée par parameters.key

	Scénario: Sans clé des secrets, aucune application ne se règle, et l'onglet dit pourquoi
		https://github.com/dascritch/machincast/issues/1156

		Étant donné une interface sans clé des secrets
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Ouvrir l'onglet API » dans le menu « Affichage »
		Et je choisis le compte « regie » dans l'onglet API
		Et je règle son application d'authentification
		Alors la fenêtre « Application d'authentification de regie » dit « aucune clé pour chiffrer les secrets »
		Et aucune clé n'est montrée
