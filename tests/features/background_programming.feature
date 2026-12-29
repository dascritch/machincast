# language: fr
Fonctionnalité: Un fil musical existe toujours
	En tant que technicien d'antenne,
	je veux que l'interface recrée un fil musical s'il n'en existe aucun,
	afin que l'antenne ne reste jamais sans programmation par défaut.

	https://github.com/dascritch/machincast/issues/39, spec § 8.10. L'interface vérifie qu'un événement de priorité
	fil musical existe : au lancement, après la suppression d'un événement, et après l'enregistrement d'un événement.
	Sinon, elle crée « Fil musical », permanent et sans élément, et la barre d'état le dit : sa liste se remplit dans
	sa fiche.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 20:30:00 »
		Et les sonores :
			| artist | title  | type | state  | duration | location         |
			|        | Jingle | file | active | 5        | /srv/jingle.flac |

	Scénario: Au lancement, sans fil musical, l'interface en crée un, permanent et sans élément
		Étant donné les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days   |
			| Matinale |             | show     | 2026-10-19 07:00 | 2026-10-19 09:00 | monday |
			| Panne    |             | fallback |                  |                  |        |
		Quand la fenêtre de l'interface s'ouvre
		Alors la barre d'état annonce « Aucun fil musical : « Fil musical » est créé, permanent et sans élément ; sa liste se remplit dans sa fiche. »
		Et le fil musical « Fil musical » est en base, permanent et sans élément
		Quand j'ouvre l'onglet « Événements »
		Alors la liste montre :
			| ⚠️ | Nom         | Nom public | Priorité    | Début            | Fin              | Récurrence | Prochaine diffusion | Anomalie       |
			| ⚠️ | Matinale    |            | émission    | 07:00            | 09:00            | lundi      | 2026-10-26 07:00 | événement vide |
			| ⚠️ | Fil musical |            | fil musical |                  |                  |            | à l'antenne | événement vide |
			| ⚠️ | Panne       |            | secours     |                  |                  |            |  | événement vide |

	Scénario: Au lancement, un fil musical existant suffit, même daté
		Étant donné les événements :
			| name | public_name | priority               | starts_at        | ends_at          | days   |
			| Nuit |             | background_programming | 2026-10-19 00:00 | 2026-10-19 06:00 | monday |
		Quand la fenêtre de l'interface s'ouvre
		Alors la barre d'état n'a rien annoncé
		Et les fils musicaux en base sont « Nuit »

	Plan du scénario: Le nom « Fil musical » déjà pris par un autre événement, le fil créé prend le premier libre
		Étant donné les événements :
			| name    | public_name | priority | starts_at        | ends_at          | days   |
			| <un>    |             | show     | 2026-10-19 07:00 | 2026-10-19 09:00 | monday |
			| <autre> |             | special  | 2026-10-20 07:00 | 2026-10-20 09:00 |        |
		Quand la fenêtre de l'interface s'ouvre
		Alors la barre d'état annonce « Aucun fil musical : « <cree> » est créé, permanent et sans élément ; sa liste se remplit dans sa fiche. »
		Et les fils musicaux en base sont « <cree> »

		Exemples:
			| un          | autre          | cree          |
			| Fil musical | Matinale       | Fil musical 2 |
			| Fil musical | Fil musical 2  | Fil musical 3 |
			| Fil musical | Fil musical 3  | Fil musical 2 |

	Scénario: Une base injoignable n'arrête pas l'interface, et le journal le dit
		https://github.com/dascritch/machincast/issues/1159
		Quand la fenêtre de l'interface s'ouvre
		Et la base devient injoignable pour l'interface
		Et l'interface vérifie de nouveau le fil musical
		Alors le journal dit « vérification du fil musical impossible : the connection is closed »

	Scénario: Supprimer le dernier fil musical en crée un autre
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Et l'événement « Continue » joue le sonore « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors l'événement « Continue » est marqué « supprimé » en base
		Et la barre d'état annonce « Aucun fil musical : « Fil musical » est créé, permanent et sans élément ; sa liste se remplit dans sa fiche. »
		Et le fil musical « Fil musical » est en base, permanent et sans élément

	Scénario: Supprimer un fil musical quand il en reste un autre ne crée rien
		Étant donné les événements :
			| name | public_name | priority               | starts_at        | ends_at          | days   |
			| Jour |             | background_programming | 2026-10-19 06:00 | 2026-10-20 00:00 | monday |
			| Nuit |             | background_programming | 2026-10-19 00:00 | 2026-10-19 06:00 | monday |
		Et l'événement « Nuit » joue le sonore « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Nuit »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors la barre d'état n'a rien annoncé
		Et les fils musicaux en base sont « Jour »

	Scénario: Supprimer un autre élément que le dernier fil musical ne crée rien
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Et la base perd son dernier fil musical
		Et j'ouvre la fiche du sonore « Jingle »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors la barre d'état n'a rien annoncé
		Et les fils musicaux en base sont aucun

	Scénario: Le dernier fil musical enregistré sous une autre priorité en crée un autre
		Étant donné les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Continue |             | background_programming |           |         |      |
		Et l'événement « Continue » joue le sonore « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Continue »
		Et je choisis la priorité « secours »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la fiche ne signale rien
		Et la barre d'état annonce « Aucun fil musical : « Fil musical » est créé, permanent et sans élément ; sa liste se remplit dans sa fiche. »
		Et les fils musicaux en base sont « Fil musical »
		Quand j'ouvre l'onglet « Événements »
		Alors la liste montre :
			| ⚠️ | Nom         | Nom public | Priorité    | Début | Fin | Récurrence | Prochaine diffusion | Anomalie       |
			| ⚠️ | Fil musical |            | fil musical |       |     |            | à l'antenne | événement vide |
			|    | Continue    |            | secours     |       |     |            |  |                |

	Scénario: Enregistrer un autre événement ne crée rien tant qu'un fil musical existe
		Étant donné les événements :
			| name     | public_name | priority               | starts_at        | ends_at          | days   |
			| Continue |             | background_programming |                  |                  |        |
			| Matinale |             | show                   | 2026-10-19 07:00 | 2026-10-19 09:00 | monday |
		Et l'événement « Matinale » joue le sonore « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de l'événement « Matinale »
		Et je saisis le nom public « Bonjour »
		Et j'enregistre la fiche, puis je la rouvre
		Alors la barre d'état n'a rien annoncé
		Et les fils musicaux en base sont « Continue »
